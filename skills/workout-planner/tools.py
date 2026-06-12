# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/skills/workout-planner/tools.py
# workout-planner 技能的专属工具：估算一次训练能消耗多少千卡。
# 注意：用同一个 @tool 装饰器登记到全局 TOOLS 注册表——
# 但我们会让加载器只在"技能被激活"时才把它放进当轮 tool_schemas。

from xagent.tools import tool

# 各类训练每分钟大致消耗千卡（按 60kg 体重粗估，仅供参考）
# 真实场景请接 MET 表 + 体重换算
_BURN_PER_MIN_60KG = {
    "快走": 4,
    "慢跑": 8,
    "HIIT": 12,
    "动感单车": 9,
    "椭圆机": 7,
    "力量训练": 6,
    "瑜伽": 3,
    "普拉提": 4,
    "游泳": 9,
}


@tool(
    name="estimate_calorie_burn",
    description=(
        "估算一次训练能消耗的总千卡。仅在制定训练计划时使用。"
        "支持的训练类型：快走、慢跑、HIIT、动感单车、椭圆机、力量训练、瑜伽、普拉提、游泳。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "exercise": {
                "type": "string",
                "description": "训练类型，中文名（如：慢跑、HIIT、力量训练）",
            },
            "minutes": {
                "type": "number",
                "description": "训练时长（分钟）",
            },
            "weight_kg": {
                "type": "number",
                "description": "用户体重（千克），用来按比例修正消耗。默认 60",
            },
        },
        "required": ["exercise", "minutes"],
    },
)
def estimate_calorie_burn(exercise: str, minutes: float, weight_kg: float = 60) -> dict:
    """按体重比例估算 kcal = 每分钟基准消耗 × 时长 × (体重/60)。"""
    base = _BURN_PER_MIN_60KG.get(exercise)
    if base is None:
        return {
            "found": False,
            "message": f"未收录训练类型：{exercise}",
        }
    kcal = base * minutes * (weight_kg / 60)
    return {
        "found": True,
        "exercise": exercise,
        "minutes": minutes,
        "weight_kg": weight_kg,
        "kcal": round(kcal, 1),
    }