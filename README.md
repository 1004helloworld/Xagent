# Xagent

Xagent 是一个面向个人健身教练场景的本地 Agent 示例项目。它通过 OpenAI Chat Completions 调用大模型，并提供本地工具、长期用户档案、会话记忆、技能触发、历史压缩和多消息通道等能力。

当前默认人设是一位中文私人健身教练，适合处理 BMI 计算、食物热量查询、用户档案记录、训练计划制定等任务。

## 功能特性

- **CLI / Mock WeChat 通道**：支持命令行单用户对话，也支持在终端里模拟多个微信用户。
- **本地工具调用**：内置 BMI、热量查询、用户档案、任务规划等工具。
- **长期记忆**：按 `user_id` 分别保存会话历史和用户档案。
- **Skill 机制**：从 `skills/` 目录自动加载技能，根据关键词或 `/skill-name` 激活。
- **历史压缩**：当会话历史过长时，自动摘要旧消息并保留近期上下文。
- **MCP 预留接入**：仓库包含 MCP 客户端和天气示例 server，不过当前运行时暂时禁用了 MCP 启动。

## 项目结构

```text
.
├── data/                    # 会话历史和用户档案
│   ├── sessions/
│   └── profiles/
├── mcp_servers/             # MCP server 示例
│   └── weather_server.py
├── skills/                  # 可自动加载的技能目录
│   └── workout-planner/
│       ├── SKILL.md
│       └── tools.py
└── xagent/
    ├── __main__.py          # 命令行入口：python -m xagent
    ├── agent.py             # Runtime 构建和单轮消息处理
    ├── llm.py               # OpenAI 客户端封装
    ├── memory.py            # 会话和用户档案存储
    ├── compactor.py         # 历史压缩
    ├── skills.py            # Skill 加载和匹配
    ├── mcp_client.py        # MCP 客户端封装
    ├── channels/            # 消息输入输出通道
    └── tools/               # 本地工具注册表和工具实现
```

## 快速开始

### 1. 准备环境

建议使用 Python 3.11 或更新版本。

```bash
python -m venv .venv
source .venv/bin/activate
pip install openai pyyaml mcp
```

### 2. 配置 OpenAI Key

`xagent/llm.py` 使用 `OpenAI()` 默认客户端，因此需要在环境变量中配置 API Key。

```bash
export OPENAI_API_KEY="你的 API Key"
```

如需调整模型，请修改 `xagent/llm.py` 中的 `model` 参数。

### 3. 启动 CLI

```bash
python -m xagent
```

也可以显式指定通道：

```bash
python -m xagent --channel cli
```

启动后直接输入消息即可，输入 `quit` 退出。

示例：

```text
你 > 我身高 175cm，体重 70kg，帮我算一下 BMI
Xagent > ...
```

### 4. 启动 Mock WeChat

```bash
python -m xagent --channel wechat
```

输入格式：

```text
[小红] 我想做一个减脂方案
[老王] 我身高 180cm，体重 82kg
```

Mock WeChat 会把方括号中的名字当作 `user_id`，因此不同用户会拥有独立的会话历史和档案。

## 内置工具

工具通过 `xagent.tools.tool` 装饰器注册到全局 `TOOLS` 表中，Agent 会把可用工具 schema 传给模型。

当前内置工具包括：

- `calculate_bmi`：根据身高和体重计算 BMI，并返回健康分类。
- `query_calorie`：查询常见食物每 100g 热量，也可按克数计算总热量。
- `save_profile`：保存用户长期档案字段，例如身高、体重、目标、伤病史。
- `read_profile`：读取当前用户档案。
- `add_task`：为复杂任务添加 TODO。
- `update_task`：更新 TODO 状态。
- `list_tasks`：查看当前 TODO 列表。

新增工具时，在 `xagent/tools/` 下创建或修改模块，并用 `@tool(...)` 装饰函数。注意：工具模块需要在 `xagent/agent.py` 中被 import，装饰器才会执行注册。

## Skill 机制

Xagent 会扫描 `skills/*/SKILL.md`。每个技能文件需要包含 YAML frontmatter：

```markdown
---
name: workout-planner
description: 制定个性化训练计划
triggers:
  - 训练计划
  - 减脂方案
---

# 技能正文

这里写给模型看的专业指令。
```

技能激活方式：

- 用户输入中包含 `triggers` 里的关键词。
- 用户显式输入 `/skill-name`。

如果技能目录下存在 `tools.py`，Xagent 会自动导入它，并记录该技能贡献的工具。技能未激活时，这些专属工具不会进入本轮可用工具列表。

## 记忆与数据

所有数据默认保存在项目根目录的 `data/` 下：

- `data/sessions/{user_id}.json`：用户会话历史。
- `data/profiles/{user_id}.json`：用户长期档案。

`user_id` 会经过简单清洗，避免昵称中的特殊字符影响文件路径。

## 历史压缩

`xagent/compactor.py` 会估算会话 token 数。当历史超过阈值时，Xagent 会：

1. 保留最近若干条原始消息。
2. 调用模型总结更早的对话。
3. 用一条摘要消息替代旧历史。

可在 `xagent/compactor.py` 中调整：

- `MAX_TOKENS_BEFORE_COMPACT`
- `KEEP_RECENT_MESSAGES`
- `CHARS_PER_TOKEN`

## MCP 说明

仓库包含一套 MCP 接入示例：

- `xagent/mcp_client.py`：启动 MCP server、握手、列工具并包装成本地工具。
- `mcp_servers/weather_server.py`：天气查询和户外跑步判断示例工具。

当前 `xagent/agent.py` 的 `build_runtime()` 中 MCP 启动逻辑被临时注释，并固定输出 `[临时禁用 MCP]`。如果要恢复 MCP，需要重新启用 `MCPHub().start_all()` 相关代码，并确保安装 `mcp` 依赖。

## 常见开发任务

### 新增一个普通工具

1. 在 `xagent/tools/` 下新增工具文件。
2. 使用 `@tool(name=..., description=..., parameters=...)` 注册函数。
3. 在 `xagent/agent.py` 顶部 import 该模块，触发注册。

### 新增一个 Skill

1. 在 `skills/` 下创建子目录。
2. 添加 `SKILL.md`，写好 `name`、`description` 和 `triggers`。
3. 如需技能专属工具，在该目录下添加 `tools.py`。

### 新增消息通道

1. 继承 `xagent.channels.base.Channel`。
2. 实现 `run(agent_loop)`。
3. 在 `xagent/__main__.py` 的 `CHANNELS` 中注册。

## 注意事项

- 项目目前没有 `requirements.txt` 或 `pyproject.toml`，依赖需要手动安装。
- `data/` 中可能包含本地对话和用户档案，提交代码前请注意隐私。
- `planner.py` 中 TODO 状态是进程内内存数据，程序退出后不会保留。
- `llm.py` 中的模型名来自当前代码配置，实际可用模型请按你的 OpenAI 账号和 API 配置调整。
