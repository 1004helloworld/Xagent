# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/llm.py
# chat 增加 tools 参数 + 返回完整 message 对象

from openai import OpenAI

client = OpenAI()


def chat(messages: list, system: str | None = None, tools: list | None = None):
    """
    给定 messages 数组，调用 GPT。
    - system: 可选，人设/规则
    - tools : 可选，工具 schema 列表。传了之后 LLM 才有可能"调用工具"

    返回完整的 message 对象（不再只是 content 字符串），
    调用方需要自己判断：
        - message.tool_calls 是不是 None：是 → LLM 说人话；不是 → LLM 想调工具
    """
    full_messages = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    # 拼请求参数。tools 为空时不传，免得污染请求
    kwargs: dict = {
        "model": "gpt-5.5",
        "messages": full_messages,
    }
    if tools:
        kwargs["tools"] = tools

    response = client.chat.completions.create(**kwargs)

   

    return response.choices[0].message
