# Skills 和 MCP 深度解析

## 一、Skills - 高级能力模块

### 什么是Skills？

Skills是Agent的高级能力模块，与基础工具有本质区别：

```
┌────────────────────────────────────────────────────┐
│              Tools vs Skills                       │
├────────────────────────────────────────────────────┤
│                                                    │
│  Tools (工具)                                      │
│  ══════════                                       │
│  • 单一、原子操作                                  │
│  • 输入→输出直接映射                               │
│  • 例：get_weather(city) → "晴天，15°C"           │
│                                                    │
│  Skills (技能)                                     │
│  ════════════                                     │
│  • 复杂、多步骤能力                                │
│  • 包含提示词模板                                  │
│  • 可以调用多个工具                                │
│  • 有Few-shot示例                                 │
│  • 例：code_review(code) → 完整审查报告           │
│                                                    │
└────────────────────────────────────────────────────┘
```

### Skills的核心要素

```python
class Skill:
    name: str                    # 技能名称
    description: str             # 技能描述
    prompt_template: str         # 提示词模板
    input_schema: Dict           # 输入参数Schema
    output_schema: Dict          # 输出参数Schema
    examples: List[SkillExample] # Few-shot示例
    required_tools: List[str]    # 需要的工具
```

### Skills vs Tools 对比例子

#### Tool例子：获取天气

```python
# Tool: 简单直接
def get_weather(city: str) -> str:
    return f"{city}天气：晴天，15°C"

# 调用
result = get_weather("北京")
# 输出: "北京天气：晴天，15°C"
```

#### Skill例子：代码审查

```python
# Skill: 复杂、上下文丰富
CODE_REVIEW_SKILL = Skill(
    name="code_review",
    description="专业代码审查，分析问题并提供改进建议",
    prompt_template="""你是代码审查专家，请审查以下代码：

代码: {code}
语言: {language}

请从以下维度审查：
1. 代码质量
2. 潜在Bug
3. 性能问题
4. 安全性
5. 最佳实践

''',  # 提示词模板很详细
    examples=[
        SkillExample(
            input='{"code": "def add(a,b): return a+b"}',
            output='{"quality_score": 7, "issues": [...], "suggestions": [...]}'
        )
    ]
)

# 调用Skill
result = execute_skill("code_review", {
    "code": "def add(a,b): return a+b",
    "language": "python"
})
# 输出: 完整的审查报告，包含评分、问题列表、改进建议等
```

### Skills的执行流程

```
用户：帮我审查这段代码

Agent决策：使用 code_review Skill
        ↓
┌───────────────────────────────────┐
│ Skill执行流程                      │
├───────────────────────────────────┤
│                                   │
│  1. 准备提示词                     │
│     ┌─────────────────────────┐   │
│     │ 填充提示词模板           │   │
│     │ 添加Few-shot示例         │   │
│     └─────────────────────────┘   │
│              ↓                    │
│  2. 发送给LLM                     │
│     ┌─────────────────────────┐   │
│     │ LLM分析代码              │   │
│     │ 可能调用辅助工具         │   │
│     └─────────────────────────┘   │
│              ↓                    │
│  3. 获取结果                      │
│     ┌─────────────────────────┐   │
│     │ 结构化的审查报告         │   │
│     │ 评分 + 问题 + 建议       │   │
│     └─────────────────────────┘   │
│                                   │
└───────────────────────────────────┘
        ↓
返回完整审查报告
```

### 为什么要用Skills？

1. **复用性**：一次定义，到处使用
2. **专业性**：包含专业知识和最佳实践
3. **一致性**：确保输出格式一致
4. **可扩展**：轻松添加新能力
5. **可维护**：集中管理复杂能力

### 内置Skills列表

| Skill名称 | 描述 | 使用场景 |
|----------|------|---------|
| `code_review` | 专业代码审查 | 审查代码质量、发现Bug |
| `technical_writer` | 技术文档生成 | 编写教程、API文档 |
| `data_analysis` | 数据分析 | 分析数据、提供洞察 |
| `bug_diagnosis` | Bug诊断 | 定位问题、提供修复方案 |

---

## 二、MCP (Model Context Protocol)

### 什么是MCP？

MCP是Anthropic推出的开放协议，用于标准化LLM应用与外部数据源/工具的连接：

```
┌────────────────────────────────────────────────────┐
│            MCP核心概念                              │
├────────────────────────────────────────────────────┤
│                                                    │
│  MCP = Model Context Protocol                     │
│                                                    │
│  解决的问题：                                       │
│  • 每个AI应用都要自己实现工具集成                   │
│  • 不同数据源有不同的接入方式                       │
│  • 工具和资源无法跨应用复用                         │
│                                                    │
│  MCP的方案：                                        │
│  • 标准化协议（类似USB接口）                        │
│  • 一次编写，到处使用                               │
│  • 生态系统共享                                     │
│                                                    │
└────────────────────────────────────────────────────┘
```

### MCP架构图

```
┌───────────────────────────────────────────────────────┐
│                   MCP Architecture                     │
├───────────────────────────────────────────────────────┤
│                                                       │
│  ┌─────────────┐                 ┌─────────────┐     │
│  │ MCP Client  │ ◄──Protocol──► │ MCP Server  │     │
│  │ (AI应用)    │                 │ (能力提供者) │     │
│  └──────┬──────┘                 └──────┬──────┘     │
│         │                               │            │
│         │                               │            │
│  ┌──────▼──────────────────────────────▼──────┐     │
│  │              Transport                      │     │
│  │  • stdio (进程通信)                         │     │
│  │  • HTTP/WebSocket (网络通信)               │     │
│  └────────────────────────────────────────────┘     │
│                                                       │
└───────────────────────────────────────────────────────┘
```

### MCP Server提供的三种能力

```
┌────────────────────────────────────────────────────┐
│           MCP Server三大能力                        │
├────────────────────────────────────────────────────┤
│                                                    │
│  1️⃣ Resources (资源)                               │
│     ┌────────────────────────────────────────┐     │
│     │ 可读取的数据源                          │     │
│     │ • 文件内容                              │     │
│     │ • 数据库记录                            │     │
│     │ • API响应                               │     │
│     │                                         │     │
│     │ URI格式: file:///path/to/file          │     │
│     └────────────────────────────────────────┘     │
│                                                    │
│  2️⃣ Tools (工具)                                  │
│     ┌────────────────────────────────────────┐     │
│     │ 可调用的函数                            │     │
│     │ • execute_command                      │     │
│     │ • database_query                       │     │
│     │ • send_email                           │     │
│     │                                         │     │
│     │ 有明确的输入Schema                      │     │
│     └────────────────────────────────────────┘     │
│                                                    │
│  3️⃣ Prompts (提示词模板)                          │
│     ┌────────────────────────────────────────┐     │
│     │ 预定义的提示词                          │     │
│     │ • code_review_template                 │     │
│     │ • documentation_generator              │     │
│     │                                         │     │
│     │ 可带参数                                │     │
│     └────────────────────────────────────────┘     │
│                                                    │
└────────────────────────────────────────────────────┘
```

### MCP协议通信示例

```json
// 1. 初始化连接
Client → Server:
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "clientInfo": {"name": "my-agent", "version": "1.0.0"}
  }
}

Server → Client:
{
  "jsonrpc": "2.0",
  "id": "1",
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {
      "tools": {},
      "resources": {}
    },
    "serverInfo": {"name": "filesystem-server", "version": "1.0.0"}
  }
}

// 2. 列出可用工具
Client → Server:
{
  "jsonrpc": "2.0",
  "id": "2",
  "method": "tools/list"
}

Server → Client:
{
  "jsonrpc": "2.0",
  "id": "2",
  "result": {
    "tools": [
      {
        "name": "read_file",
        "description": "读取文件内容",
        "inputSchema": {
          "type": "object",
          "properties": {
            "path": {"type": "string"}
          }
        }
      }
    ]
  }
}

// 3. 调用工具
Client → Server:
{
  "jsonrpc": "2.0",
  "id": "3",
  "method": "tools/call",
  "params": {
    "name": "read_file",
    "arguments": {"path": "README.md"}
  }
}

Server → Client:
{
  "jsonrpc": "2.0",
  "id": "3",
  "result": {
    "content": [
      {"type": "text", "text": "# My Project\n..."}
    ]
  }
}
```

### MCP vs 传统插件系统

| 特性 | 传统插件 | MCP |
|-----|---------|-----|
| 标准化 | 各自定义 | 统一协议 |
| 跨应用 | 不能 | 可以 |
| 语言绑定 | 特定语言 | 语言无关 |
| 发现机制 | 手动配置 | 自动发现 |
| 生态共享 | 无 | 有 |

### 本项目的MCP实现

```
simple_agent/
├── mcp/
│   ├── protocol.py    # MCP协议定义
│   │   ├── MCPRequest   # 请求格式
│   │   ├── MCPResponse  # 响应格式
│   │   ├── MCPTool      # 工具定义
│   │   ├── MCPPrompt    # 提示词定义
│   │   └── MCPServer    # Server基类
│   │
│   └── client.py      # MCP客户端
│       ├── MCPClient     # 真实客户端（连接Server进程）
│       └── MockMCPClient # 模拟客户端（本地测试）
│
└── enhanced_agent.py  # 集成MCP的Agent
```

---

## 三、Agent三层能力架构

### 架构总览

```
┌──────────────────────────────────────────────────────┐
│                  Agent能力架构                        │
├──────────────────────────────────────────────────────┤
│                                                      │
│           ┌─────────────────────┐                    │
│           │   用户交互层         │                    │
│           │   (User Interface)  │                    │
│           └──────────┬──────────┘                    │
│                      ↓                               │
│           ┌─────────────────────┐                    │
│           │   Agent核心         │                    │
│           │   • 感知            │                    │
│           │   • 决策            │                    │
│           │   • 行动            │                    │
│           │   • 反思            │                    │
│           └──────────┬──────────┘                    │
│                      ↓                               │
│    ┌─────────────────┼─────────────────┐            │
│    │                 │                 │            │
│    ↓                 ↓                 ↓            │
│ ┌──────┐        ┌────────┐        ┌──────┐        │
│ │Tools │        │Skills  │        │ MCP  │        │
│ │基础层│        │高级层  │        │扩展层│        │
│ └───┬──┘        └───┬────┘        └───┬──┘        │
│     │               │                 │            │
│     ↓               ↓                 ↓            │
│ ┌─────────────────────────────────────────────┐   │
│ │              执行层                          │   │
│ │  • 函数调用                                  │   │
│ │  • LLM交互                                  │   │
│ │  • 外部服务                                  │   │
│ └─────────────────────────────────────────────┘   │
│                                                      │
└──────────────────────────────────────────────────────┘
```

### 能力路由决策

```python
def route_capability(name: str, args: Dict) -> str:
    """
    根据工具名称路由到不同的能力层
    """
    # 名称前缀判断能力类型

    # 1. Skills（高级技能）
    if name.startswith("use_skill_"):
        skill_name = name.replace("use_skill_", "")
        return execute_skill(skill_name, args)

    # 2. MCP（外部扩展）
    elif name.startswith("mcp_"):
        mcp_tool = name.replace("mcp_", "")
        return mcp_client.call_tool(mcp_tool, args)

    # 3. Tools（基础工具）
    else:
        return execute_tool(name, args)
```

### 典型使用场景对比

```
场景1: 简单查询
用户: "北京天气怎么样？"
→ 使用Tool: get_weather
→ 结果: "北京晴天，15°C"

场景2: 复杂任务
用户: "审查这段代码并给改进建议"
→ 使用Skill: code_review
→ 过程: 准备提示词 → LLM分析 → 结构化输出
→ 结果: 完整审查报告

场景3: 外部资源
用户: "列出当前目录的文件"
→ 使用MCP: mcp_list_files
→ 结果: 文件列表

场景4: 混合使用
用户: "分析README.md的内容，写成API文档"
→ 使用MCP: mcp_read_file (读取文件)
→ 使用Skill: technical_writer (生成文档)
→ 结果: 完整的API文档
```

---

## 四、实践指南

### 添加新Skill

```python
# 1. 定义Skill
TRANSLATION_SKILL = Skill(
    name="translate",
    description="专业翻译，支持多语言",
    prompt_template="""你是专业翻译，请翻译以下文本：

源语言: {source_lang}
目标语言: {target_lang}
文本: {text}

请提供准确、地道的翻译。''',
    input_schema={
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "source_lang": {"type": "string", "default": "auto"},
            "target_lang": {"type": "string", "default": "中文"}
        },
        "required": ["text"]
    },
    examples=[
        SkillExample(
            input='{"text": "Hello World", "target_lang": "中文"}',
            output='{"translation": "你好世界", "notes": "标准译法"}'
        )
    ],
    required_tools=[]
)

# 2. 注册Skill
skill_manager.register_skill(TRANSLATION_SKILL)

# 3. 使用
agent._execute_skill("translate", {
    "text": "Hello World",
    "target_lang": "中文"
})
```

### 添加MCP工具

```python
# 1. 创建MCP Server
from mcp import MCPServer, MCPTool

server = MCPServer("my-server", "1.0.0")

def my_custom_tool(param: str) -> str:
    return f"处理结果: {param}"

# 2. 添加工具
server.add_tool(
    MCPTool(
        name="my_custom",
        description="自定义工具",
        input_schema={
            "type": "object",
            "properties": {
                "param": {"type": "string"}
            }
        }
    ),
    my_custom_tool
)

# 3. 或者使用MockMCPClient快速测试
from mcp import MockMCPClient, MCPTool

client = MockMCPClient()
client.register_tool(
    MCPTool(
        name="my_tool",
        description="我的工具",
        input_schema={"type": "object", "properties": {}}
    ),
    lambda: "工具执行结果"
)
```

---

## 五、最佳实践

### 何时使用Tool vs Skill vs MCP

```
决策流程：
                    用户请求
                       │
                       ↓
              ┌────────────────┐
              │ 是简单操作？    │
              └────┬─────┬─────┘
                  是│    │否
                    ↓    ↓
                Tool   ┌────────────────┐
                       │ 是外部资源/服务？│
                       └────┬─────┬─────┘
                          是│    │否
                            ↓    ↓
                           MCP  ┌────────────────┐
                                │ 需要专业知识？  │
                                └────┬─────┬─────┘
                                  是│    │否
                                    ↓    ↓
                                  Skill  Tool
```

### Skills设计原则

1. **职责单一**：一个Skill做一件事
2. **输入明确**：清晰定义参数Schema
3. **示例丰富**：提供Few-shot示例
4. **提示词专业**：包含领域专家知识
5. **输出结构化**：便于程序处理

### MCP使用建议

1. **安全第一**：限制访问权限
2. **沙盒执行**：隔离运行环境
3. **超时控制**：防止工具卡死
4. **错误处理**：优雅的失败机制
5. **日志记录**：便于调试追踪

---

## 六、总结

### 核心要点回顾

```
┌────────────────────────────────────────────────────┐
│                  三层能力总结                       │
├────────────────────────────────────────────────────┤
│                                                    │
│  🔧 Tools                                          │
│     • 基础原子操作                                  │
│     • 简单输入输出                                  │
│     • 适合：查询、计算、搜索                        │
│                                                    │
│  📚 Skills                                         │
│     • 高级能力组合                                  │
│     • 包含提示词模板                                │
│     • 适合：专业任务、复杂处理                      │
│                                                    │
│  🔌 MCP                                            │
│     • 外部能力接入                                  │
│     • 标准化协议                                    │
│     • 适合：文件系统、数据库、API                   │
│                                                    │
│  组合使用：                                         │
│  Tool + Skill + MCP = 强大而灵活的Agent            │
│                                                    │
└────────────────────────────────────────────────────┘
```

### 学习路径

1. **理解概念**：阅读本文档
2. **运行示例**：执行 `enhanced_agent.py`
3. **添加能力**：尝试添加新的Skill或MCP工具
4. **实战应用**：构建自己的Agent应用
5. **深入MCP**：研究官方MCP规范和实现

### 相关资源

- [MCP官方文档](https://modelcontextprotocol.io/)
- [Anthropic MCP介绍](https://www.anthropic.com/news/model-context-protocol)
- [MCP Server仓库](https://github.com/modelcontextprotocol/servers)

---

💡 **小贴士**：Skills和MCP让Agent从"会对话"进化到"能劳动"，是构建实用Agent的关键技术。