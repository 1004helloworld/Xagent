# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/compactor.py
# Xagent 的历史压缩模块：估算 token、判断阈值、调 LLM 做摘要。

from xagent.llm import chat

# ── 可调参数 ──────────────────────────────────────────────
# 这两个阈值是"经验值"，你完全可以根据自己的对话长度改
MAX_TOKENS_BEFORE_COMPACT = 4000   # 估算 token 超过这个数就压
KEEP_RECENT_MESSAGES = 6           # 压缩时保留最近这么多条原文
CHARS_PER_TOKEN = 2                # 估算系数：每 2 字符算 1 token


def estimate_tokens(messages: list) -> int:
    """
    给一段 messages 估算 token 数（不精确，仅用于判断阈值）。

    方法：把所有 message 里的文本内容连起来，按"每 N 个字符算 1 token"算。
    """
    total_chars = 0
    for msg in messages:
        content = msg.get("content")
        # content 可能是 None（比如纯 tool_call 消息）或 str
        if isinstance(content, str):
            total_chars += len(content)
        # 工具调用结果是字符串，已经被 json.dumps 过；继续算 content
        # 工具调用本身的 tool_calls 字段我们这里忽略——它很短，影响不大
    return total_chars // CHARS_PER_TOKEN


def should_compact(messages: list) -> bool:
    """估算 token 是否超阈值。是 → 需要压缩。"""
    return estimate_tokens(messages) > MAX_TOKENS_BEFORE_COMPACT


def summarize_old_messages(old_messages: list, system: str) -> str:
    """
    把若干条旧消息丢给 LLM，要它写一段精简摘要。

    返回的摘要文本将作为一条 user 消息塞到新 history 的开头。
    """
    # ① 把旧消息们拼成一段可读对话
    transcript_lines = []
    for msg in old_messages:
        role = msg.get("role", "?")
        content = msg.get("content")
        if not isinstance(content, str) or not content.strip():
            # 跳过 tool_call 消息（content 为 None）和空消息
            continue
        # 简化角色名，让 LLM 看着顺眼
        role_label = {
            "user": "用户",
            "assistant": "Xagent",
            "tool": "工具结果",
            "system": "系统",
        }.get(role, role)
        transcript_lines.append(f"[{role_label}] {content}")
    transcript = "\n".join(transcript_lines)

    # ② 给一段"专门用来写摘要"的 system prompt
    summarizer_system = (
        "你是一个对话摘要器。你的任务是把下面这段健身教练 Xagent 和用户的历史对话，"
        "浓缩成一段 200 字以内的中文摘要。"
        "重点保留：用户的身高/体重/目标/伤病/已确认的训练偏好、"
        "Xagent 已经给过的建议要点、双方达成的共识。"
        "不要复述寒暄，不要原文照抄，写成'之前我们聊过……'的第三人称综述。"
    )

    # ③ 发一次普通的 chat 请求
    summary_message = chat(
        messages=[{"role": "user", "content": transcript}],
        system=summarizer_system,
        tools=None,   # 摘要任务不需要任何工具
    )

    return (summary_message.content or "").strip()


def compact_if_needed(history: list, system: str) -> list:
    """
    对外门面：判断是否需要压缩，需要就压缩并返回新 history。

    输入：
        history: 当前完整对话历史（不含 system）
        system:  当前 system prompt（仅在不需要时透传给摘要器；本函数自己不传出）

    返回：
        list：新的 history。可能和入参相同（不需要压缩），也可能是瘦身后的版本。
    """
    # ① 不需要压缩，直接还回去
    if not should_compact(history):
        return history

    # ② 切两段：旧的（要压）/ 新的（保留原文）
    if len(history) <= KEEP_RECENT_MESSAGES:
        # 极端情况：消息条数本身就少，但单条很长。
        # 这种情况压了也没意义（连"旧的"都没有），直接放过。
        return history

    old_part = history[:-KEEP_RECENT_MESSAGES]
    recent_part = history[-KEEP_RECENT_MESSAGES:]


    # ③ 让 LLM 生成摘要
    before_tokens = estimate_tokens(history)
    print(f"[compactor] 历史已到 ~{before_tokens} token，开始压缩…")
    summary = summarize_old_messages(old_part, system)

    # ④ 构造新 history：摘要塞到最前，原文保留近 N 条
    summary_message = {
        "role": "user",
        "content": f"【以下是更早之前对话的摘要，供你参考】\n{summary}",
    }
    new_history = [summary_message] + recent_part

    after_tokens = estimate_tokens(new_history)
    print(f"[compactor] 压缩完成：{before_tokens} → {after_tokens} token "
          f"（{len(history)} 条 → {len(new_history)} 条）")

    return new_history