# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/xagent/skills.py

# 设计目标：从 Xagent/skills/ 目录扫描所有技能，解析 SKILL.md 的 YAML 头 + 正文。

import re
from pathlib import Path

import yaml

# ── 路径常量 ──────────────────────────────────────────────
# 当前文件：xagent/skills.py
# 上两级：Xagent/  → 进入 skills/
SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"

# 用来切 YAML frontmatter 的正则：
# 第一行 ---、中间任意内容（group 1）、然后一行 ---、可选换行
_FRONTMATTER_RE = re.compile(
    r"^---\s*\n(.*?)\n---\s*\n?",
    re.DOTALL,
)


def _parse_skill_file(skill_md_path: Path) -> dict | None:
    """
    把一份 SKILL.md 解析成 dict：
      {
        "name": "workout-planner",
        "description": "...",
        "triggers": ["训练计划", ...],
        "body": "# 训练计划专家模式 \n ..."（去掉 frontmatter 后的正文）,
        "dir": Path(".../skills/workout-planner"),
      }
    解析失败返回 None。
    """
    text = skill_md_path.read_text(encoding="utf-8")

    # ① 必须以 --- 开头，否则视为没写 frontmatter，跳过
    match = _FRONTMATTER_RE.match(text)
    if not match:
        print(f"[skills] 跳过：{skill_md_path}（缺少 YAML frontmatter）")
        return None

    # ② 解析 YAML 头
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as e:
        print(f"[skills] YAML 解析失败 {skill_md_path}：{e}")
        return None

    # ③ 切掉 frontmatter，剩下都是给 LLM 看的正文
    body = text[match.end():].strip()

    # ④ 兜底字段
    name = meta.get("name") or skill_md_path.parent.name
    return {
        "name": name,
        "description": meta.get("description", ""),
        "triggers": meta.get("triggers", []) or [],
        "body": body,
        "dir": skill_md_path.parent,
    }


def load_all_skills() -> dict:
    """
    扫描 SKILLS_DIR 下所有子目录，找到 SKILL.md 就解析。
    返回 {skill_name: skill_dict}。
    """
    if not SKILLS_DIR.exists():
        return {}

    skills: dict = {}
    for sub in sorted(SKILLS_DIR.iterdir()):
        if not sub.is_dir():
            continue
        skill_md = sub / "SKILL.md"
        if not skill_md.exists():
            continue
        parsed = _parse_skill_file(skill_md)

        if not parsed:
            continue

        # 🆕 ④：如果该 Skill 目录下有 tools.py，导入它
        # 导入即触发 @tool 装饰器，工具自动登记到全局 TOOLS。
        # 我们把"该技能贡献了哪些工具名"记下来，后面激活时按名过滤。
        parsed["tool_names"] = _import_skill_tools(sub, parsed["name"])

        skills[parsed["name"]] = parsed


    return skills


def match_skill(user_input: str, skills: dict) -> dict | None:
    """
    根据用户这一轮输入，决定要不要激活某个技能。
    策略（按优先级）：
      1) 用户显式输入 "/skill-name" → 直接命中
      2) 用户输入里包含任一 trigger 关键词 → 激活那个技能
      3) 都没命中 → 返回 None
    """
    text = user_input.strip()

    # ① 显式 /skill-name 触发
    if text.startswith("/"):
        wanted = text[1:].split()[0]   # /workout-planner extra → workout-planner
        return skills.get(wanted)

    # ② 关键词触发（命中谁先算谁）
    for skill in skills.values():
        for kw in skill["triggers"]:
            if kw and kw in text:
                return skill

    return None

def _import_skill_tools(skill_dir: Path, skill_name: str) -> list[str]:
    """
    如果 skill_dir/tools.py 存在，就 import 它，并返回该技能注册的工具名列表。

    实现要点：
    - 用 importlib.util.spec_from_file_location 按路径加载，
      避免要求 skills/ 目录本身是 Python package。
    - import 前后比一下 TOOLS 字典的差集，就知道该技能贡献了哪些工具。
    """
    tools_py = skill_dir / "tools.py"
    if not tools_py.exists():
        return []

    # 延迟 import，避免循环依赖
    import importlib.util
    from xagent.tools import TOOLS

    before = set(TOOLS.keys())

    spec = importlib.util.spec_from_file_location(
        f"xagent_skill_{skill_name}_tools",
        tools_py,
    )
    if spec is None or spec.loader is None:
        print(f"[skills] 无法加载 {tools_py}")
        return []
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        print(f"[skills] 导入 {tools_py} 失败：{e}")
        return []

    after = set(TOOLS.keys())
    new_names = sorted(after - before)
    if new_names:
        print(f"[skills] {skill_name} 贡献工具：{new_names}")
    return new_names