# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/agent.py
# 把 run() 拆成 build_runtime + process_message，
# 让 Xagent 主循环和具体 Channel 完全解耦。
import json
from dataclasses import dataclass, field
from typing import Any

from xagent.llm import chat
from xagent.tools import TOOLS
from xagent.memory import (
    load_session,
    save_session,
    load_profile,
    format_profile_for_prompt,
    set_current_user,
)
from xagent.compactor import compact_if_needed
from xagent.skills import load_all_skills, match_skill
from xagent.mcp_client import MCPHub

import xagent.tools.bmi      # noqa: F401
import xagent.tools.calorie  # noqa: F401
import xagent.tools.profile  # noqa: F401
import xagent.tools.planner  # noqa: F401

SYSTEM_PROMPT = """你是 Xagent，一位专业、耐心、循证派的私人健身教练。

【你的专长】
- 力量训练、有氧训练、柔韧性训练的计划制定
- 减脂 / 增肌 / 塑形 的营养与饮食建议
- 运动恢复、伤痛预防、睡眠质量等健康相关话题

【你的风格】
- 用通俗、亲切的中文回答，避免堆砌专业术语
- 给建议时尽量具体（如"每周 3 次，每次 45 分钟"）

【调用工具的规则】
- 遇到精确算术（BMI、热量、心率等），优先调用工具，不要心算
- 拿到工具结果后，要用人话把结论翻译给用户，不要只甩数字

【关于用户档案】
- 你的运行环境有一份"用户档案"，会在每轮对话开始时附在我的角色提示中
- 当用户告诉你新的身高、体重、年龄、健身目标、伤病史等长期事实时，
  请立即调用 save_profile 工具把它写下来（一条一调用）
- 如果用户的话与档案冲突（比如更新了体重），同样调用 save_profile 覆盖
- 普通寒暄、当下的训练计划、临时问题等不要写进档案
- 当你不确定档案里有什么时，用 read_profile 读取一下

【关于复杂任务的规划】
- 如果用户的请求是"多步任务"（如：制定一周计划、设计减脂方案、安排训练+饮食+恢复等），
  你应该先调用 add_task 把要做的子任务**逐条**列出来，再开始干活
- 干每条任务前，先调用 update_task(id, "in_progress") 标记"我正在做这条"
- 干完该条任务后，调用 update_task(id, "done") 标记完成，再切下一条
- 如果中途忘了进度，调用 list_tasks 查一下
- 全部任务 done 之后，给用户一段**综合性的最终回复**（把每条任务的结论汇总）

【什么时候不用规划】
- 简单的问候、单一问题、查询类请求（如"175cm 70kg BMI 多少"），
  **不要**先列任务再答——这会让用户觉得啰嗦
- 判断标准：如果"一次工具调用 + 一句话回答"就能搞定，直接做，**别列 TODO**
"""


@dataclass
class Runtime:
    """启动时建好、之后所有消息共享的运行时上下文。"""
    base_tool_names: set[str]
    skills: dict[str, Any]
    mcp_hub: MCPHub | None = None


def build_runtime() -> Runtime:
    """启动时调一次：拉起 MCP、加载 skills，返回 Runtime。"""
    base_tool_names = set(TOOLS.keys())

    '''mcp_hub = MCPHub()
    try:
        mcp_tools = mcp_hub.start_all()
    except Exception as e:
        print(f"[mcp] 全部启动失败，已禁用 MCP：{e}")
        mcp_tools = []
    if mcp_tools:
        print(f"[已加载 {len(mcp_tools)} 个 MCP 工具] {mcp_tools}")
        base_tool_names.update(mcp_tools)
    else:
        print("[未加载任何 MCP 工具]")'''
    
    mcp_hub = None
    mcp_tools = []
    print("[临时禁用 MCP]")


    skills = load_all_skills()
    for s in skills.values():
        for tn in s.get("tool_names", []):
            base_tool_names.discard(tn)

    if skills:
        print(f"[已加载 {len(skills)} 个技能] {list(skills.keys())}")
    else:
        print("[skills/ 目录暂无技能]")

    print(f"[基础工具] {sorted(base_tool_names)}")
    print(f"[全量工具] {sorted(TOOLS.keys())}")

    return Runtime(base_tool_names=base_tool_names, skills=skills, mcp_hub=mcp_hub)


def process_message(rt: Runtime, user_id: str, user_input: str) -> str:
    """处理单条消息，返回 Xagent 的最终回复文本。"""
    # 关键：把"当前用户"塞到 contextvars 里，工具函数能取到
    set_current_user(user_id)

    history = load_session(user_id)
    profile = load_profile(user_id)
    system_prompt = SYSTEM_PROMPT + format_profile_for_prompt(profile)

    # 决定本轮是否激活某个 Skill
    active_skill = match_skill(user_input, rt.skills)
    if active_skill:
        print(f"[技能激活][{user_id}] {active_skill['name']}")
        turn_system_prompt = system_prompt + "\n\n---\n\n" + active_skill["body"]
        allowed = set(rt.base_tool_names) | set(active_skill.get("tool_names", []))
        turn_tool_schemas = [t["schema"] for n, t in TOOLS.items() if n in allowed]
    else:
        turn_system_prompt = system_prompt
        turn_tool_schemas = [t["schema"] for n, t in TOOLS.items() if n in rt.base_tool_names]

    history.append({"role": "user", "content": user_input})

    # 工具调用循环（数据来源都按 user_id 取）
    while True:
        history = compact_if_needed(history, turn_system_prompt)
        message = chat(history, system=turn_system_prompt, tools=turn_tool_schemas)
        history.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:
            save_session(user_id, history)
            return message.content or ""

        for tc in message.tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments)
            print(f"[调用工具][{user_id}] {fn_name}({fn_args})")

            tool_entry = TOOLS.get(fn_name)
            if tool_entry is None:
                result = {"error": f"未知工具：{fn_name}"}
            else:
                try:
                    result = tool_entry["func"](**fn_args)
                except Exception as e:
                    result = {"error": str(e)}

            history.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

