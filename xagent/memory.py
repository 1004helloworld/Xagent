# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/memory.py
# 所有读写按 user_id 分文件，为多 Channel 多用户做准备。

import json
from pathlib import Path

# ── 路径常量 ──────────────────────────────────────────────
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SESSIONS_DIR = DATA_DIR / "sessions"   # 🆕 改成"目录"，按 user_id 分文件
PROFILES_DIR = DATA_DIR / "profiles"   # 🆕 同上


def _ensure_dirs():
    """sessions/ 和 profiles/ 目录不存在就建，每次写文件前都调一下。"""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def _safe_user_id(user_id: str) -> str:
    """
    把 user_id 中可能影响文件路径的字符替换掉。
    微信昵称、群名什么都有可能出现 / \\ : * ? " < > |。
    """
    bad = '/\\:*?"<>|'
    cleaned = "".join("_" if c in bad else c for c in user_id)
    return cleaned.strip() or "anonymous"


# ── session：会话历史 ───────────────────────────
def load_session(user_id: str) -> list:
    """从磁盘加载 user_id 的历史，文件不存在则返回空列表。"""
    path = SESSIONS_DIR / f"{_safe_user_id(user_id)}.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"[memory] {path.name} 损坏，已忽略：{e}")
        return []


def save_session(user_id: str, history: list) -> None:
    """把 user_id 的 history 写到 sessions/{user_id}.json。"""
    _ensure_dirs()
    path = SESSIONS_DIR / f"{_safe_user_id(user_id)}.json"
    path.write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ── profile：用户长期档案 ─────────────────────────────────
def load_profile(user_id: str) -> dict:
    """从磁盘加载 user_id 的档案，文件不存在则返回空字典。"""
    path = PROFILES_DIR / f"{_safe_user_id(user_id)}.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"[memory] {path.name} 损坏，已忽略：{e}")
        return {}


def save_profile_field(user_id: str, field: str, value) -> dict:
    """把单个字段写入 user_id 的 profile，返回更新后的 profile。"""
    profile = load_profile(user_id)
    profile[field] = value
    _ensure_dirs()
    path = PROFILES_DIR / f"{_safe_user_id(user_id)}.json"
    path.write_text(
        json.dumps(profile, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return profile


def format_profile_for_prompt(profile: dict) -> str:
    """把 profile 渲染成 system prompt 末尾的一段可读文本。（保持不变）"""
    if not profile:
        return ""

    lines = ["", "【你正在服务的用户】"]
    for key, value in profile.items():
        lines.append(f"- {key}：{value}")
    return "\n".join(lines)

# ── 当前用户 ID 的运行时上下文 ────────────────────────────
# 工具函数（如 save_profile / read_profile）没有 user_id 参数——
# 因为它们的参数 schema 是给 LLM 看的，LLM 不该被打扰这种"基础设施细节"。
# 但工具又必须知道"现在是在给谁服务"，否则会写错档案。
# 解法：在主循环每次处理消息前，set_current_user(user_id)，
# 工具内部 get_current_user() 拿到。这是"线程局部变量"的现代写法。
import contextvars

_current_user: contextvars.ContextVar[str] = contextvars.ContextVar(
    "_current_user", default="anonymous"
)


def set_current_user(user_id: str) -> None:
    _current_user.set(user_id)


def get_current_user() -> str:
    return _current_user.get()
