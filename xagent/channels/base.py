# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/channels/base.py
# Channel 抽象基类——CLI / 微信 / 飞书 / Slack 都按这个形状实现
from abc import ABC, abstractmethod
from typing import Callable

# AgentLoop 是 Xagent 给 Channel 的回调签名：
#     输入：(user_id, 用户文本)  →  输出：Xagent 的回复字符串
AgentLoop = Callable[[str, str], str]


class Channel(ABC):
    """所有消息入口的统一接口。一个子类 = 一种平台。"""

    name: str = "base"

    @abstractmethod
    def run(self, agent_loop: AgentLoop) -> None:
        """
        启动 Channel 进入主循环。

        约定：
        - 收到一条用户消息时，调用 `agent_loop(user_id, text)` 获取 Xagent 的回复
        - 把回复发给对应用户
        - 直到 Channel 自己决定退出（比如用户输入 quit）
        """