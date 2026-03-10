# 简单Agent项目 - 学习Agent架构与原理

这是一个专为学习Agent架构和技术原理设计的项目，从最简单的对话agent到具备规划反思能力的进阶agent，再到集成Skills和MCP的增强型agent，循序渐进地展示了agent的核心概念。

## 🎯 项目目标

- 理解Agent的核心概念和工作原理
- 掌握ReAct（Reasoning + Acting）模式
- 学习Plan-Execute-Reflect模式
- 了解工具调用机制
- 理解Skills高级能力模块
- 学习MCP（Model Context Protocol）协议
- 实践记忆系统的设计

## 📁 项目结构

```
simple_agent/
├── agent.py              # 基础Agent：对话+工具调用
├── planner_agent.py      # 规划型Agent：规划+执行+反思
├── enhanced_agent.py     # 增强型Agent：集成Skills和MCP ⭐NEW
├── tools.py              # 基础工具定义
├── llm_client.py         # LLM API客户端
├── skills/               # Skills模块 ⭐NEW
│   ├── __init__.py
│   └── manager.py        # Skill管理器
├── mcp/                  # MCP模块 ⭐NEW
│   ├── __init__.py
│   ├── protocol.py       # MCP协议实现
│   └── client.py         # MCP客户端
├── requirements.txt      # 依赖列表
├── .env.example          # 环境变量示例
├── README.md             # 本文档
├── ARCHITECTURE.md       # 架构详解
└── SKILLS_MCP.md         # Skills和MCP深度解析 ⭐NEW
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd simple_agent
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
cp .env.example .env
# 编辑.env文件，填入你的OpenAI API密钥
```

### 3. 运行不同版本的Agent

```bash
# 基础Agent
python agent.py

# 规划型Agent
python planner_agent.py

# 增强型Agent（集成Skills和MCP）
python enhanced_agent.py
```

## 🏗️ Agent架构详解

### 能力架构总览

```
┌────────────────────────────────────────────────────────┐
│                  Agent能力架构                          │
├────────────────────────────────────────────────────────┤
│                                                        │
│    ┌──────────────────────────────────────────┐       │
│    │            用户交互层                     │       │
│    └────────────────┬─────────────────────────┘       │
│                     ↓                                  │
│    ┌──────────────────────────────────────────┐       │
│    │            Agent核心                      │       │
│    │   感知 → 思考 → 行动 → 观察              │       │
│    └────────────────┬─────────────────────────┘       │
│                     ↓                                  │
│    ┌────────────────┼────────────────┐                │
│    │                │                │                │
│    ↓                ↓                ↓                │
│ ┌──────┐       ┌────────┐       ┌──────┐            │
│ │Tools │       │Skills  │       │ MCP  │            │
│ │基础层│       │高级层  │       │扩展层│            │
│ └──┬───┘       └───┬────┘       └───┬──┘            │
│    │               │                │                 │
│    └───────────────┴────────────────┘                 │
│                     ↓                                  │
│    ┌──────────────────────────────────────────┐       │
│    │              执行层                       │       │
│    │   函数调用 | LLM交互 | 外部服务           │       │
│    └──────────────────────────────────────────┘       │
│                                                        │
└────────────────────────────────────────────────────────┘
```

### 一、基础Agent (agent.py)

基础Agent实现了**ReAct模式**，核心循环如下：

```
┌─────────────────────────────────────┐
│          Agent主循环                │
├─────────────────────────────────────┤
│                                     │
│    ┌──────────┐                    │
│    │  感知    │ ← 接收用户输入      │
│    └────┬─────┘                    │
│         ↓                          │
│    ┌──────────┐                    │
│    │  思考    │ → 调用LLM决策       │
│    └────┬─────┘                    │
│         ↓                          │
│    ┌──────────┐                    │
│    │  行动    │ → 调用工具/回复     │
│    └────┬─────┘                    │
│         ↓                          │
│    ┌──────────┐                    │
│    │  观察    │ → 记录结果          │
│    └────┬─────┘                    │
│         │                          │
│    是否需要继续？                   │
│         │                          │
│    是→ 循环回思考                   │
│    否→ 返回结果                     │
└─────────────────────────────────────┘
```

### 二、规划型Agent (planner_agent.py)

规划型Agent实现了**Plan-Execute-Reflect模式**：

```
用户输入 → 规划 → [执行1, 执行2, ...] → 反思 → 最终回复
```

详细架构见 [ARCHITECTURE.md](ARCHITECTURE.md)

### 三、增强型Agent (enhanced_agent.py) ⭐

增强型Agent集成了三层能力体系：

#### 1. Tools（基础工具层）
- `get_weather`: 获取城市天气
- `calculate`: 数学计算
- `search_web`: 网络搜索

#### 2. Skills（高级技能层）⭐NEW

Skills是复杂、多步骤的能力组合：

| Skill | 描述 | 使用场景 |
|-------|------|---------|
| `code_review` | 专业代码审查 | 分析代码质量、发现Bug |
| `technical_writer` | 技术文档生成 | 编写教程、API文档 |
| `data_analysis` | 数据分析 | 分析数据、提供洞察 |
| `bug_diagnosis` | Bug诊断 | 定位问题、提供修复方案 |

Skills vs Tools 的区别：
- **Tools**: 单一原子操作，如获取天气
- **Skills**: 复杂能力组合，包含提示词模板、Few-shot示例

详细说明见 [SKILLS_MCP.md](SKILLS_MCP.md)

#### 3. MCP（外部扩展层）⭐NEW

MCP (Model Context Protocol) 是Anthropic推出的开放协议：

```
┌──────────────┐                ┌──────────────┐
│  MCP Client  │ ◄──Protocol──► │  MCP Server  │
│  (AI应用)    │                │  (能力提供者) │
└──────────────┘                └──────────────┘
```

本项目预装的MCP工具：
- `mcp_list_files`: 列出目录文件
- `mcp_get_current_time`: 获取当前时间
- `mcp_http_get`: 发送HTTP请求

MCP提供三种能力：
1. **Resources**: 可读取的资源（文件、数据库等）
2. **Tools**: 可调用的工具
3. **Prompts**: 预定义的提示词模板

详细说明见 [SKILLS_MCP.md](SKILLS_MCP.md)

## 🔑 核心概念解析

### 1. 记忆系统

Agent需要"记住"之前的对话才能进行多轮交互。

**短期记忆**：
- 当前对话的上下文
- 执行中间结果
- 会话结束后清空

**长期记忆**（本项目未实现）：
- 用户的偏好
- 历史重要信息
- 跨会话持久化

### 2. 工具调用机制

```
LLM决策 → tool_calls → 执行工具 → 返回结果 → 添加到历史
```

### 3. Skills执行机制 ⭐

```
调用Skill → 填充提示词模板 → 发送给LLM → 可能调用工具 → 返回结构化结果
```

### 4. MCP通信机制 ⭐

```
初始化 → 发现能力 → 调用工具/读取资源 → 返回结果
```

### 5. 能力路由

增强型Agent根据名称前缀自动路由：
- 无前缀 → Tool
- `use_skill_` → Skill
- `mcp_` → MCP工具

## 💡 学习建议

### 阶段一：理解基础Agent

1. 运行 `agent.py`
2. 让它调用不同工具（天气、计算、搜索）
3. 观察控制台输出的"思考"过程

### 阶段二：理解规划型Agent

1. 运行 `planner_agent.py`
2. 提出需要多步骤的任务
3. 观察三个阶段的执行

### 阶段三：理解Skills和MCP ⭐NEW

1. 运行 `enhanced_agent.py`
2. 测试Skills：
   - "帮我审查这段代码: def add(a,b): return a+b"
   - "写一篇关于Python装饰器的教程"
3. 测试MCP：
   - "列出当前目录的文件"
   - "现在几点了？"
4. 阅读 [SKILLS_MCP.md](SKILLS_MCP.md) 深入理解

### 阶段四：实践扩展

1. **添加新Tool**
   - 在 `tools.py` 中添加新函数和Schema

2. **添加新Skill** ⭐
   - 在 `skills/manager.py` 中定义新Skill
   - 注册到skill_manager

3. **添加MCP工具** ⭐
   - 使用 `MockMCPClient` 快速添加本地工具
   - 或实现完整的MCP Server

## 📚 文档导航

- [README.md](README.md) - 项目概览（本文档）
- [ARCHITECTURE.md](ARCHITECTURE.md) - 架构详解和流程图
- [SKILLS_MCP.md](SKILLS_MCP.md) - Skills和MCP深度解析 ⭐

## 🔧 常见问题

### Q: Tool、Skill、MCP如何选择？

A: 遵循以下原则：
- **简单操作** → Tool（如：获取天气、计算）
- **复杂专业任务** → Skill（如：代码审查、文档生成）
- **外部资源/服务** → MCP（如：文件系统、数据库）

### Q: 如何添加新Skill？

```python
# 1. 定义Skill
MY_SKILL = Skill(
    name="my_skill",
    description="技能描述",
    prompt_template="提示词模板 {param}",
    input_schema={},
    examples=[],
    required_tools=[]
)

# 2. 注册
skill_manager.register_skill(MY_SKILL)
```

### Q: 如何添加MCP工具？

```python
# 使用MockMCPClient
client = MockMCPClient()
client.register_tool(
    MCPTool(name="my_tool", ...),
    my_handler_function
)
```

## 📖 进阶学习资源

### Agent相关
- [OpenAI Function Calling文档](https://platform.openai.com/docs/guides/function-calling)
- [ReAct论文](https://arxiv.org/abs/2210.03629)
- [LangChain文档](https://python.langchain.com/docs/)

### MCP相关 ⭐
- [MCP官方文档](https://modelcontextprotocol.io/)
- [Anthropic MCP介绍](https://www.anthropic.com/news/model-context-protocol)
- [MCP Server仓库](https://github.com/modelcontextprotocol/servers)

## 📝 代码注释说明

项目中的代码包含详细注释，重点理解这些标记：
- `核心概念`：Agent的基础理论
- `ReAct模式`：推理+行动的循环
- `Plan-Execute-Reflect`：三阶段模式
- `Skills`：高级能力模块 ⭐
- `MCP`：模型上下文协议 ⭐

## 🤝 贡献

这是一个学习项目，欢迎：
- 提出改进建议
- 分享学习心得
- 添加更多Skills和MCP工具

## 📄 许可证

MIT License - 自由学习和使用