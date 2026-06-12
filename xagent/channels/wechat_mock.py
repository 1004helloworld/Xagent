# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/channels/wechat_mock.py
# 在终端里模拟"多个微信好友同时找 Xagent 聊天"。
#
# 输入格式（每行一条消息）：
#     [发件人] 消息内容
# 例：
#     [小红] 你好
#     [老王] 给我做个减脂计划
#
# 没有 [xxx] 前缀的消息会被发送给上一次出现过的发件人；
# 第一次没有前缀直接报错。
import re
from xagent.channels.base import Channel, AgentLoop


# 匹配形如 "[名字] 消息" 的行
_PATTERN = re.compile(r"^\s*\[([^\]]+)\]\s*(.*)$")


class MockWeChatChannel(Channel):
    """终端模拟版微信——多发件人共享一个 stdin。"""

    name = "wechat_mock"

    def run(self, agent_loop: AgentLoop) -> None:
        print("📱 MockWeChat 已上线，输入格式：[发件人] 消息内容")
        print("    示例：[小红] 你好呀")
        print("    输入 quit 退出。\n")

        last_sender: str | None = None

        while True:
            try:
                line = input().rstrip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if not line:
                continue
            if line.strip() == "quit":
                print("📱 MockWeChat 已下线。")
                break

            match = _PATTERN.match(line)
            if match:
                sender = match.group(1).strip()
                content = match.group(2).strip()
                last_sender = sender
            elif last_sender is not None:
                # 没写前缀，沿用上一个发件人——模拟"同一个好友连发几条"
                sender = last_sender
                content = line.strip()
            else:
                print("⚠️ 第一条消息必须带 [发件人] 前缀，例如：[小红] 你好")
                continue

            if not content:
                # 空内容（只有 [xxx]）跳过
                continue

            reply = agent_loop(sender, content)
            print(f"📱 → [{sender}] Xagent: {reply}\n")