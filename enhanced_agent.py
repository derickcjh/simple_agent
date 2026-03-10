"""
增强型Agent - 集成Skills和MCP

这个Agent展示了如何将Skills和MCP集成到Agent架构中：
1. Tools: 原子级工具（获取天气、计算等）
2. Skills: 复杂能力组合（代码审查、技术写作等）
3. MCP: 外部能力和资源（文件系统、HTTP请求等）
"""
import json
from typing import List, Dict, Optional
from llm_client import LLMClient
from tools import TOOL_SCHEMAS, execute_tool
from mcp import create_mock_mcp_client
from skills import skill_manager


class EnhancedAgent:
    """
    增强型Agent

    集成了三层能力：
    ┌────────────────────────────────────────┐
    │            Agent核心                    │
    ├────────────────────────────────────────┤
    │   📚 Skills  │  🔧 Tools  │  🔌 MCP    │
    │   高级能力   │  基础工具  │  外部能力   │
    └────────────────────────────────────────┘

    工作流程：
    用户输入 → 能力路由 → 执行 → 结果整合 → 回复
    """

    def __init__(self, name: str = "增强助手"):
        self.name = name
        self.llm = LLMClient()
        self.messages: List[Dict] = []

        # 初始化MCP客户端
        self.mcp_client = create_mock_mcp_client()

        # 系统提示词
        self.system_prompt = f"""你是一个名叫{name}的AI助手，具备多层次能力。

## 能力体系

### 基础工具 (Tools)
- get_weather: 获取城市天气
- calculate: 数学计算
- search_web: 网络搜索

### 高级技能 (Skills)
- code_review: 专业代码审查

### MCP扩展能力
- mcp_list_files: 列出文件和目录
- mcp_get_current_time: 获取当前时间
- mcp_http_get: HTTP请求

## 工作原则
1. 选择最合适的工具/技能来完成任务
2. 复杂任务优先考虑使用Skills
3. 需要外部资源时使用MCP能力
4. 回答要清晰、专业、有帮助"""

        self.messages.append({
            "role": "system",
            "content": self.system_prompt
        })

        # 获取所有可用工具的Schema
        self.all_tool_schemas = self._build_tool_schemas()

    def _build_tool_schemas(self) -> List[Dict]:
        """构建所有工具的Schema"""
        schemas = []

        # 1. 基础工具
        schemas.extend(TOOL_SCHEMAS)

        # 2. Skills
        schemas.extend(skill_manager.get_all_skill_schemas())

        # 3. MCP工具
        schemas.extend(self.mcp_client.get_tool_schemas_for_llm())

        return schemas

    def chat(self, user_input: str) -> str:
        """
        主对话循环

        支持多层能力的智能路由
        """
        # 添加用户消息
        self.messages.append({
            "role": "user",
            "content": user_input
        })

        # Agent循环
        max_iterations = 5
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # 思考：调用LLM
            print(f"\n[{self.name}] 思考中...")
            response = self.llm.chat(self.messages, tools=self.all_tool_schemas)

            # 处理响应
            if response.get("tool_calls"):
                # 处理工具调用
                for tool_call in response["tool_calls"]:
                    tool_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)

                    print(f"[{self.name}] 调用: {tool_name}")
                    print(f"[{self.name}] 参数: {arguments}")

                    # 执行工具
                    result = self._execute_capability(tool_name, arguments)
                    print(f"[{self.name}] 结果: {result[:200]}...")

                    # 添加到对话历史
                    self.messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": tool_call.function.arguments
                            }
                        }]
                    })
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })

                # 继续循环让LLM处理工具结果
                continue

            elif response.get("content"):
                # LLM直接回复
                reply = response["content"]
                self.messages.append({
                    "role": "assistant",
                    "content": reply
                })
                return reply

        return "抱歉，处理过程中遇到了问题。"

    def _execute_capability(self, name: str, arguments: Dict) -> str:
        """
        执行能力（工具/技能/MCP）

        根据名称前缀判断能力类型：
        - 无前缀: 基础工具
        - use_skill_: Skill技能
        - mcp_: MCP工具
        """
        # Skills
        if name.startswith("use_skill_"):
            skill_name = name.replace("use_skill_", "")
            return self._execute_skill(skill_name, arguments)

        # MCP工具
        elif name.startswith("mcp_"):
            mcp_tool_name = name.replace("mcp_", "")
            return self.mcp_client.call_tool(mcp_tool_name, arguments)

        # 基础工具
        else:
            return execute_tool(name, arguments)

    def _execute_skill(self, skill_name: str, inputs: Dict) -> str:
        """
        执行Skill

        Skill执行流程：
        1. 准备提示词（填写模板）
        2. 发送给LLM
        3. 返回结果
        """
        # 准备Skill提示词
        skill_prompt = skill_manager.prepare_skill_prompt(skill_name, inputs)

        if skill_prompt.startswith("错误："):
            return skill_prompt

        # 创建临时消息列表
        skill_messages = [
            {"role": "user", "content": skill_prompt}
        ]

        # 调用LLM执行Skill
        # 注意：Skill可能需要调用工具
        skill_tools = []
        skill = skill_manager.get_skill(skill_name)
        if skill and skill.required_tools:
            # 将需要的工具加入Schema
            for tool_name in skill.required_tools:
                for schema in TOOL_SCHEMAS:
                    if schema["function"]["name"] == tool_name:
                        skill_tools.append(schema)

        # 执行Skill
        max_iterations = 3
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            response = self.llm.chat(skill_messages, tools=skill_tools if skill_tools else None)

            if response.get("tool_calls"):
                for tool_call in response["tool_calls"]:
                    tool_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)
                    result = execute_tool(tool_name, arguments)

                    skill_messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": tool_call.function.arguments
                            }
                        }]
                    })
                    skill_messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
                continue

            elif response.get("content"):
                return response["content"]

        return "Skill执行完成，但可能未完全达到预期。"

    def show_capabilities(self):
        """显示所有可用能力"""
        print(f"\n{'='*60}")
        print(f"{self.name} 可用能力清单")
        print(f"{'='*60}")

        print("\n【基础工具 Tools】")
        print("- get_weather: 获取城市天气")

        print("\n【高级技能 Skills】")
        for skill_name in skill_manager.list_skills():
            skill = skill_manager.get_skill(skill_name)
            print(f"- {skill_name}: {skill.description}")

        print("\n【MCP扩展能力】")
        for tool_name, tool in self.mcp_client.tools.items():
            print(f"- mcp_{tool_name}: {tool.description}")

        print(f"{'='*60}\n")


# ==================== 运行示例 ====================

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    print("=" * 60)
    print("增强型Agent演示 - 集成Skills和MCP")
    print("=" * 60)
    print("\n这个Agent具备三层能力体系：")
    print("1. 🔧 Tools - 基础工具（天气、计算、搜索）")
    print("2. 📚 Skills - 高级技能（代码审查）")
    print("3. 🔌 MCP - 外部能力（文件系统、HTTP请求）")
    print("\n试试这些命令：")
    print("- '帮我审查这段代码: def add(a,b): return a+b'")
    print("- '列出当前目录的文件'")
    print("- '现在几点了？'")
    print("- '北京天气怎么样？'")
    print("\n输入 'quit' 退出，输入 'capabilities' 查看所有能力")
    print("=" * 60 + "\n")

    agent = EnhancedAgent(name="增强助手")
    agent.show_capabilities()

    while True:
        user_input = input("你: ").strip()

        if user_input.lower() == 'quit':
            print("再见！")
            break
        elif user_input.lower() == 'capabilities':
            agent.show_capabilities()
            continue

        if not user_input:
            continue

        response = agent.chat(user_input)
        print(f"\n{'='*60}")
        print(f"{agent.name}: {response}")
        print(f"{'='*60}\n")