# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/tools/__init__.py
# Xagent 工具注册表 + @tool 装饰器
#
# 用法：在任何工具文件里
#     from xagent.tools import tool
#
#     @tool(
#         name="xxx",
#         description="...",
#         parameters={...},
#     )
#     def my_func(...): ...
#
# 装饰器会自动把 my_func 登记到 TOOLS 字典里。

# 全局注册表：name -> {"schema": OpenAI 工具描述, "func": Python 函数}
TOOLS: dict = {}


def tool(name: str, description: str, parameters: dict):
    """
    工具装饰器。被它修饰的函数会自动登记到 TOOLS 注册表中。
    """
    def decorator(func):
        TOOLS[name] = {
            "schema": {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                },
            },
            "func": func,
        }
        return func   # 装饰器要把原函数返回去，否则 import 拿到的是 None
    return decorator