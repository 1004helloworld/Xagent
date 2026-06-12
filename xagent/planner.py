# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/planner.py
# Xagent 的任务规划状态：一个内存里的 TODO 清单 + 三个纯函数。
# 不感知 LLM、不感知工具系统，可独立测试。

# ── 全局 TODO 状态 ─────────────────────────────────────────
# 设计成模块级变量：进程内共享，进程退出即销毁。
_todo_list: list = []
_next_id: int = 1   # 自增 id，从 1 开始


def add(content: str) -> dict:
    """
    新增一条任务，状态默认 pending。

    参数：
        content: 任务说明，比如"评估用户当前训练基础"
    返回：
        新任务的 dict，结构 {"id": int, "content": str, "status": "pending"}
    """
    global _next_id
    task = {
        "id": _next_id,
        "content": content,
        "status": "pending",
    }
    _todo_list.append(task)
    _next_id += 1
    return task

def update(task_id: int, status: str) -> dict:
    """
    更新某条任务的状态。

    参数：
        task_id: 任务 id（add 时返回的那个）
        status: 'pending' / 'in_progress' / 'done' 三选一
    返回：
        更新后的任务 dict；
        如果 task_id 不存在或 status 非法，返回 {"error": "..."}
    """
    # ① 状态合法性检查
    valid_status = {"pending", "in_progress", "done"}
    if status not in valid_status:
        return {"error": f"非法 status：{status}，必须是 {sorted(valid_status)} 之一"}

    # ② 找到对应任务
    for task in _todo_list:
        if task["id"] == task_id:
            task["status"] = status
            return task

    # ③ 没找到
    return {"error": f"找不到 id={task_id} 的任务"}

def list_all() -> list:
    """返回整个 TODO 列表（一个副本，避免外部误改内部状态）。"""
    return list(_todo_list)