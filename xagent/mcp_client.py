# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/mcp_client.py
# MCP 客户端
#
# 设计目标：
#   1) 启动指定的 MCP server（stdio 方式拉起子进程）
#   2) 握手、列出 server 暴露的工具
#   3) 把每个 MCP 工具包装成"普通工具"塞进 xagent.tools.TOOLS
#      —— 这样 agent 主循环不用任何修改，就能调 MCP 工具
#
# 关键设计：
#   - MCP 官方 SDK 是 async 的，但我们的 agent.py 是同步代码
#   - 用 asyncio.run() 在同步代码里执行 async 调用——简单粗暴够用
#   - 一个 server 对应一个 client 实例；可以挂多个 server

import asyncio
from contextlib import AsyncExitStack
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from xagent.tools import TOOLS


# ① 默认要启动的 MCP server 列表
#    路径相对项目根目录：Xagent/mcp_servers/*.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SERVERS = {
    "weather": {
        "command": "python",
        "args": [str(PROJECT_ROOT / "mcp_servers" / "weather_server.py")],
    },
}


class MCPHub:
    """
    多 MCP server 管理器。

    用法：
        hub = MCPHub()
        hub.start_all()         # 同步入口：启动全部 server、注册工具
        # ... agent 跑起来 ...
        hub.shutdown()          # 程序退出前清理
    """

    def __init__(self, servers: dict | None = None):
        self.servers_config = servers or DEFAULT_SERVERS
        # 每个 server name → ClientSession 实例
        self.sessions: dict[str, ClientSession] = {}
        # 记录每个 server 贡献了哪些工具名（便于关闭时反注册）
        self.tool_names_by_server: dict[str, list[str]] = {}
        # AsyncExitStack 用来管理多个 async context manager 的生命周期
        self._exit_stack: AsyncExitStack | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    # ── 公开 API：同步 ────────────────────────────────────────
    def start_all(self) -> list[str]:
        """同步入口：启动所有 server、把工具注册进全局 TOOLS。
        返回新注册的工具名列表。"""
        self._loop = asyncio.new_event_loop()
        return self._loop.run_until_complete(self._start_all_async())

    def call(self, server_name: str, tool_name: str, arguments: dict) -> str:
        """同步入口：通过指定 server 调用一个工具，返回文本结果。"""
        if self._loop is None:
            raise RuntimeError("MCPHub 未启动")
        return self._loop.run_until_complete(
            self._call_async(server_name, tool_name, arguments)
        )

    def shutdown(self):
        """同步入口：关闭所有 server 子进程。"""
        if self._loop and self._exit_stack:
            self._loop.run_until_complete(self._exit_stack.aclose())
        if self._loop:
            self._loop.close()
            self._loop = None


    # ── 内部 async 实现 ───────────────────────────────────────
    async def _start_all_async(self) -> list[str]:
        """启动所有 server 并注册工具。"""
        self._exit_stack = AsyncExitStack()
        registered: list[str] = []

        for server_name, cfg in self.servers_config.items():
            try:
                tool_names = await self._start_one(server_name, cfg)
                self.tool_names_by_server[server_name] = tool_names
                registered.extend(tool_names)
            except Exception as e:
                print(f"[mcp] 启动 server {server_name} 失败：{e}")
                # 一个 server 挂了不影响其他 server
                continue
        return registered

    async def _start_one(self, server_name: str, cfg: dict) -> list[str]:
        """启动单个 server：拉起子进程 → 握手 → 列工具 → 把每个工具包装进 TOOLS。"""
        params = StdioServerParameters(
            command=cfg["command"],
            args=cfg.get("args", []),
            env=cfg.get("env"),
        )

        # AsyncExitStack 帮我们管理多个 async with —— 关闭时统一回收
        read, write = await self._exit_stack.enter_async_context(stdio_client(params))
        session = await self._exit_stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        self.sessions[server_name] = session

        # 列工具
        resp = await session.list_tools()
        names: list[str] = []
        for t in resp.tools:
            full_name = f"{server_name}__{t.name}"   # 避免命名冲突
            self._wrap_as_local_tool(server_name, t, full_name)
            names.append(full_name)
        return names

    async def _call_async(self, server_name: str, tool_name: str, arguments: dict) -> str:
        """实际通过 MCP session 调一次工具，把结果转成字符串。"""
        session = self.sessions.get(server_name)
        if session is None:
            return f"[mcp] 未知 server：{server_name}"

        result = await session.call_tool(tool_name, arguments)

        # MCP 返回的 content 是一个数组（text / image / resource ...）
        # 我们只取 text 部分拼起来，给 LLM 用就够了
        parts = []
        for c in result.content:
            text = getattr(c, "text", None)
            if text:
                parts.append(text)
        return "\n".join(parts) if parts else "(empty)"

    # ── 把 MCP 工具伪装成"本地工具"塞进 TOOLS ─────────────────
    def _wrap_as_local_tool(self, server_name: str, mcp_tool, full_name: str):
        """把一个 MCP 工具描述（mcp_tool）包装成 TOOLS 字典里的标准条目。

        关键：func 是一个**普通的同步函数**——它内部调 self.call()，
        这样 agent.py 完全感知不到"这是一个 MCP 工具"。
        """
        # 注意从 mcp_tool 提取 schema —— 字段名是 inputSchema（驼峰）
        input_schema = mcp_tool.inputSchema or {"type": "object", "properties": {}}

        # 闭包：把 server_name 和原始工具名捕获进去
        original_name = mcp_tool.name

        def _proxy(**kwargs):
            return self.call(server_name, original_name, kwargs)

        TOOLS[full_name] = {
            "schema": {
                "type": "function",
                "function": {
                    "name": full_name,
                    "description": mcp_tool.description or "",
                    "parameters": input_schema,
                },
            },
            "func": _proxy,
        }