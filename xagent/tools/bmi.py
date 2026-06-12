# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/tools/bmi.py
# Xagent 的 BMI 计算工具

from xagent.tools import tool


@tool(
    name="calculate_bmi",
    description=(
        "根据身高（厘米）和体重（千克）计算 BMI 值，"
        "并返回健康分类（偏瘦/正常/超重/肥胖）。"
        "当用户提到身高体重并询问 BMI、胖瘦判断、健康范围时调用。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "height_cm": {
                "type": "number",
                "description": "身高，单位为厘米（cm）",
            },
            "weight_kg": {
                "type": "number",
                "description": "体重，单位为千克（kg）",
            },
        },
        "required": ["height_cm", "weight_kg"],
    },
)
def calculate_bmi(height_cm: float, weight_kg: float) -> dict:
    """计算 BMI = 体重(kg) / 身高(m)²，并按中国标准分类。"""
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)

    # 中国成人 BMI 分类标准
    if bmi < 18.5:
        category = "偏瘦"
    elif bmi < 24:
        category = "正常"
    elif bmi < 28:
        category = "超重"
    else:
        category = "肥胖"

    return {
        "bmi": round(bmi, 2),
        "category": category,
    }