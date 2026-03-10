"""
基础Agent模块
实现Agent的核心循环：感知 -> 思考 -> 行动 -> 观察
"""
import json
from typing import List, Dict
from llm_client import LLMClient
from tools import TOOL_SCHEMAS, execute_tool


class SimpleAgent:
    """
    简单的Agent实现

    核心概念：
    1. 记忆(Memory)：存储对话历史和上下文
    2. 思考(Think)：使用LLM分析当前情况，决定下一步行动
    3. 行动(Act)：调用工具或生成回复
    4. 观察(Observe)：观察行动结果，更新记忆

    这个agent使用ReAct模式：
    - ReAct = Reasoning + Acting
    - 让LLM在行动前先进行推理，行动后观察结果
    """

    def __init__(self, name: str = "小助手"):
        """
        初始化Agent

        Args:
            name: Agent的名字
        """
        self.name = name
        self.llm = LLMClient()
        self.messages: List[Dict] = []  # 记忆系统：对话历史

        # 系统提示词，定义Agent的角色和行为规范
        self.system_prompt = f"""你是一个名叫{self.name}的AI助手。
你可以使用工具来帮助用户完成任务。
当需要使用工具时，请直接调用，不要犹豫。
回答要简洁清晰，用中文回复。"""

        # 初始化记忆
        self.messages.append({
            "role": "system",
            "content": self.system_prompt
        })

    def think(self) -> Dict:
        """
        思考阶段：调用LLM分析当前情况，决定下一步行动

        Returns:
            LLM的决策结果，可能包含tool_calls
        """
        print(f"\n[{self.name}] 思考中...")
        response = self.llm.chat(self.messages, tools=TOOL_SCHEMAS)
        print(f"[{self.name}] 思考结果: {response}")
        return response

    def act(self, response: Dict) -> str:
        """
        行动阶段：执行LLM决定的行动

        Args:
            response: LLM的响应

        Returns:
            行动结果描述
        """
        # 情况1：LLM决定调用工具
        if response.get("tool_calls"):
            results = []
            for tool_call in response["tool_calls"]:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                print(f"[{self.name}] 调用工具: {tool_name}")
                print(f"[{self.name}] 参数: {arguments}")

                # 执行工具
                result = execute_tool(tool_name, arguments)
                print(f"[{self.name}] 工具返回: {result}")

                # 将工具调用结果添加到对话历史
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
                results.append(result)

            return "工具调用完成，结果已添加到对话历史"

        # 情况2：LLM直接回复
        elif response.get("content"):
            return response["content"]

        return "无有效响应"

    def chat(self, user_input: str) -> str:
        """
        与用户进行一次对话交互

        这是Agent主循环的简化版本：
        1. 感知：接收用户输入
        2. 思考：LLM分析并决定行动
        3. 行动：执行工具或生成回复
        4. （如果调用了工具）再次思考并生成最终回复

        Args:
            user_input: 用户的输入

        Returns:
            Agent的回复
        """
        # 1. 感知：将用户输入添加到记忆
        self.messages.append({
            "role": "user",
            "content": user_input
        })

        # 2. 思考 & 3. 行动 的循环
        # Agent可能需要多次思考和行动（比如调用多个工具）
        max_iterations = 5  # 防止无限循环
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # 思考
            response = self.think()

            # 行动
            result = self.act(response)

            # 判断是否继续循环
            # 如果LLM调用了工具，需要再次让LLM思考工具返回的结果
            if response.get("tool_calls"):
                # 将assistant的tool_calls消息已经添加到messages了，继续循环
                continue
            else:
                # LLM给出了最终回复，将回复添加到历史并返回
                self.messages.append({
                    "role": "assistant",
                    "content": result
                })
                return result

        # 超过最大迭代次数
        return "抱歉，我在处理您的请求时遇到了困难。"

    def show_memory(self, limit: int = 10):
        """
        显示Agent的记忆（最近的对话历史）

        Args:
            limit: 显示最近几条消息
        """
        print(f"\n=== {self.name}的记忆 ===")
        recent_messages = self.messages[-limit:]
        for i, msg in enumerate(recent_messages, 1):
            role = msg.get("role", "unknown")
            content = msg.get("content", "[工具调用或结果]")
            print(f"{i}. [{role}]: {content[:100]}...")
        print("=== 记忆结束 ===\n")


# ==================== 运行示例 ====================

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    print("=" * 60)
    print("简单Agent演示")
    print("=" * 60)
    print("\n这是一个基础的Agent，具备以下能力：")
    print("1. 📝 对话：与用户进行自然对话")
    print("2. 🔧 工具调用：根据需要调用工具（天气查询、计算、搜索）")
    print("3. 🧠 记忆：记住对话历史")
    print("\n试试问它：")
    print("- '北京今天天气怎么样？'")
    print("- '帮我算一下 (123 + 456) * 2'")
    print("- '搜索一下什么是Agent'")
    print("- '北京的天气和上海的天气哪个更好？' (多工具调用)")
    print("\n输入 'quit' 退出，输入 'memory' 查看Agent的记忆")
    print("=" * 60 + "\n")

    agent = SimpleAgent(name="小助手")

    while True:
        user_input = input("你: ").strip()

        if user_input.lower() == 'quit':
            print("再见！")
            break
        elif user_input.lower() == 'memory':
            agent.show_memory()
            continue

        if not user_input:
            continue

        response = agent.chat(user_input)
        print(f"\n{agent.name}: {response}\n")