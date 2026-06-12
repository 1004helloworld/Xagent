# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/tools/profile.py
# 从 contextvars 拿当前 user_id，不再写死全局档案

from xagent.tools import tool
from xagent.memory import (
    load_profile,
    save_profile_field,
    get_current_user,   # 🆕
)


@tool(
    name="save_profile",
    description=(
        "把用户的一个关键档案信息写入长期记忆。"
        "当用户提到身高、体重、年龄、健身目标、伤病史、训练偏好等"
        "应当被长期记住的事实时调用。一次只写一个字段；不同字段请分别调用。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "field": {"type": "string",
                      "description": "字段名，建议使用中文，如：身高、体重、目标、伤病史"},
            "value": {"type": "string",
                      "description": "字段值，可带单位，如：175cm、70kg、减脂到 65kg"},
        },
        "required": ["field", "value"],
    },
)
def save_profile(field: str, value: str) -> dict:
    user_id = get_current_user()                       # 🆕
    profile = save_profile_field(user_id, field, value)  # 🆕 多传一个 user_id
    return {
        "ok": True,
        "saved": {field: value},
        "current_profile": profile,
    }


@tool(
    name="read_profile",
    description=(
        "读取当前已知的用户档案。"
        "在你需要回顾用户的身高、体重、目标、伤病史等长期信息时调用。"
        "尤其当上下文里看不到这些信息时。"
    ),
    parameters={"type": "object", "properties": {}},
)
def read_profile() -> dict:
    user_id = get_current_user()      # 🆕
    return load_profile(user_id)      # 🆕