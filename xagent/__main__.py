# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/__main__.py

#
# 用法：
#   python -m xagent                     # 默认 CLI
#   python -m xagent --channel cli       # 同上
#   python -m xagent --channel wechat    # MockWeChat 模式
import argparse

from xagent.agent import build_runtime, process_message
from xagent.channels.cli import CLIChannel
from xagent.channels.wechat_mock import MockWeChatChannel


CHANNELS = {
    "cli": CLIChannel,
    "wechat": MockWeChatChannel,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="xagent")
    parser.add_argument(
        "--channel",
        choices=list(CHANNELS.keys()),
        default="cli",
        help="选择消息进出口：cli（默认）或 wechat（MockWeChat）",
    )
    args = parser.parse_args()

    print(f"[启动] channel = {args.channel}")
    runtime = build_runtime()

    # 把 runtime 闭包进一个轻量回调，再传给 Channel
    def agent_loop(user_id: str, text: str) -> str:
        return process_message(runtime, user_id, text)

    channel = CHANNELS[args.channel]()
    try:
        channel.run(agent_loop)
    finally:
        # 不管正常退出还是异常退出，都要清理 MCP 子进程
        if runtime.mcp_hub is not None:
            runtime.mcp_hub.shutdown()


if __name__ == "__main__":
    main()