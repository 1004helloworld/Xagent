# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/channels/cli.py
# 命令行循环搬进 Channel 抽象。
from xagent.channels.base import Channel, AgentLoop


CLI_USER_ID = "cli-user"   # CLI 模式下默认的"用户身份"——只有你一个人


class CLIChannel(Channel):
    """命令行 Channel：从 stdin 读消息，把回复 print 到 stdout。"""

    name = "cli"

    def run(self, agent_loop: AgentLoop) -> None:
        print("Xagent CLI 已上线，输入 quit 退出 🏋️")
        while True:
            try:
                user_input = input("你 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()  # 换行
                break

            if not user_input:
                continue
            if user_input == "quit":
                print("Bye! 训练加油 💪")
                break

            reply = agent_loop(CLI_USER_ID, user_input)
            print(f"Xagent > {reply}")