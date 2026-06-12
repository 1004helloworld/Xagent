# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/tools/planner.py
# 把 planner.py 里的 add/update/list_all 包装成 3 个 LLM 工具。

from xagent.tools import tool
from xagent.planner import add as _add
from xagent.planner import update as _update
from xagent.planner import list_all as _list_all

@tool(
    name="add_task",
    description=(
        "把一条新任务追加到 TODO 清单，状态默认 pending。"
        "用在你接到复杂请求、需要先列计划再逐条执行的场景。"
        "一次只加一条；如果有多条计划，请分别调用多次。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "任务说明，用一句话讲清楚要干什么（中文）",
            },
        },
        "required": ["content"],
    },
)
def add_task(content: str) -> dict:
    """把一条任务加进 TODO，返回新任务的 dict。"""
    return _add(content)


@tool(
    name="update_task",
    description=(
        "更新某条任务的状态。"
        "开干前调用 update_task(task_id, 'in_progress') 标记开始；"
        "干完后调用 update_task(task_id, 'done') 标记完成。"
        "状态只能是 pending / in_progress / done 三选一。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "task_id": {
                "type": "integer",
                "description": "任务 id（add_task 返回的那个数字）",
            },
            "status": {
                "type": "string",
                "enum": ["pending", "in_progress", "done"],
                "description": "新状态",
            },
        },
        "required": ["task_id", "status"],
    },
)
def update_task(task_id: int, status: str) -> dict:
    """把某条任务的状态改成 pending/in_progress/done。"""
    return _update(task_id, status)


@tool(
    name="list_tasks",
    description=(
        "列出当前所有任务及其状态。"
        "用在你忘了进度、需要回顾还有哪几条没干、或者完成所有任务想做最后核对时。"
        "无参数。"
    ),
    parameters={
        "type": "object",
        "properties": {},   # 无参数
    },
)
def list_tasks() -> list:
    """返回完整 TODO 列表。"""
    return _list_all()