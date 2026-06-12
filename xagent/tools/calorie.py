# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/tools/calorie.py
# Xagent 的食物热量查询工具（内置常见食物的每 100g 热量）

from xagent.tools import tool


# 简易"食物热量表"：每 100g 的千卡数（kcal）
# 真实项目里会接 API 或更完整的数据库；先用 dict 跑通流程
_CALORIE_TABLE = {
    "鸡胸肉": 165,
    "鸡蛋": 144,
    "牛肉": 250,
    "三文鱼": 208,
    "燕麦": 389,
    "白米饭": 116,
    "馒头": 223,
    "全麦面包": 246,
    "牛奶": 54,
    "酸奶": 72,
    "西兰花": 34,
    "番茄": 18,
    "苹果": 52,
    "香蕉": 89,
    "巧克力": 546,
}


@tool(
    name="query_calorie",
    description=(
        "查询常见食物每 100 克的热量（千卡）。"
        "当用户询问某种食物的热量、卡路里、能量时调用。"
        "支持中文食物名（如：鸡胸肉、牛肉、燕麦、苹果等）。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "food": {
                "type": "string",
                "description": "中文食物名，例如：鸡胸肉、燕麦、苹果",
            },
            "grams": {
                "type": "number",
                "description": "食物的克数（g）。若用户没说，默认 100",
            },
        },
        "required": ["food"],
    },
)
def query_calorie(food: str, grams: float = 100) -> dict:
    """根据食物名和克数返回总热量（千卡）。查不到时返回 not_found 标记。"""
    kcal_per_100g = _CALORIE_TABLE.get(food)
    if kcal_per_100g is None:
        return {
            "food": food,
            "found": False,
            "message": f"未收录 {food}，请换个常见食物或告诉用户暂不支持",
        }

    total = kcal_per_100g * grams / 100
    return {
        "food": food,
        "grams": grams,
        "kcal_per_100g": kcal_per_100g,
        "total_kcal": round(total, 1),
        "found": True,
    }