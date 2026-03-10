"""
规划型Agent模块
实现 Plan-Execute-Reflect 模式，具备规划、执行、反思能力
"""
import json
from typing import List, Dict, Optional
from llm_client import LLMClient
from tools import TOOL_SCHEMAS, execute_tool


class PlannerAgent:
    """
    规划型Agent

    核心能力：
    1. 规划(Plan)：将复杂任务分解为有序的子任务
    2. 执行(Execute)：按计划依次执行子任务
    3. 反思(Reflect)：评估执行结果，必要时调整计划

    与基础Agent的区别：
    - 基础Agent：每次只作一步决策
    - 规划Agent：先制定完整计划，再逐步执行
    """

    def __init__(self, name: str = "规划助手"):
        """
        初始化规划型Agent

        Args:
            name: Agent的名字
        """
        self.name = name
        self.llm = LLMClient()

        # 记忆系统
        self.conversation_history: List[Dict] = []  # 对话历史（长期记忆）
        self.current_plan: List[str] = []  # 当前计划
        self.execution_log: List[Dict] = []  # 执行日志（短期记忆）

        # 系统提示词
        self.system_prompt = f"""你是一个名叫{name}的AI助手，具备规划和反思能力。

思考过程遵循以下步骤：
1. **分析任务**：理解用户需求，判断是否需要制定计划
2. **制定计划**：将复杂任务分解为具体的执行步骤
3. **执行计划**：调用工具或生成内容来完成任务
4. **反思调整**：检查执行结果，必要时调整计划

回答要简洁清晰，用中文回复。"""

        self.conversation_history.append({
            "role": "system",
            "content": self.system_prompt
        })

    def plan(self, task: str) -> List[str]:
        """
        规划阶段：为任务制定执行步骤

        Args:
            task: 用户任务描述

        Returns:
            执行步骤列表
        """
        print(f"\n[{self.name}] 正在制定计划...")

        planning_prompt = f"""请为以下任务制定一个清晰的执行计划。

任务：{task}

要求：
1. 将任务分解为具体的、可执行的步骤
2. 每个步骤应该明确、具体
3. 步骤之间要有逻辑顺序
4. 如果任务很简单，可以只有1-2个步骤

请以JSON格式输出，格式如下：
{{"steps": ["步骤1", "步骤2", "步骤3"]}}

只输出JSON，不要其他内容。"""

        messages = self.conversation_history + [{
            "role": "user",
            "content": planning_prompt
        }]

        response = self.llm.chat(messages)

        try:
            # 解析计划
            content = response["content"]
            # 提取JSON部分
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            plan_data = json.loads(content.strip())
            steps = plan_data.get("steps", [])

            print(f"[{self.name}] 计划制定完成，共{len(steps)}个步骤：")
            for i, step in enumerate(steps, 1):
                print(f"  {i}. {step}")

            return steps

        except Exception as e:
            print(f"[{self.name}] 计划解析失败: {e}")
            return [f"执行任务：{task}"]

    def execute_step(self, step: str, context: str = "") -> str:
        """
        执行单个步骤

        Args:
            step: 当前步骤描述
            context: 上下文信息（前面步骤的结果）

        Returns:
            执行结果
        """
        print(f"\n[{self.name}] 执行步骤: {step}")

        # 构建执行提示
        execution_prompt = f"""当前执行步骤：{step}

上下文信息：
{context if context else "无"}

可用工具：
- get_weather: 获取城市天气
- calculate: 计算数学表达式
- search_web: 搜索网络信息

请执行当前步骤。如果需要使用工具，直接调用即可。"""

        messages = self.conversation_history + [{
            "role": "user",
            "content": execution_prompt
        }]

        # 可能需要多轮交互来执行一个步骤
        max_tool_calls = 3
        tool_call_count = 0

        while tool_call_count < max_tool_calls:
            response = self.llm.chat(messages, tools=TOOL_SCHEMAS)

            # 如果调用了工具
            if response.get("tool_calls"):
                tool_call_count += 1

                for tool_call in response["tool_calls"]:
                    tool_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)

                    print(f"[{self.name}] 调用工具: {tool_name}, 参数: {arguments}")

                    result = execute_tool(tool_name, arguments)
                    print(f"[{self.name}] 工具返回: {result}")

                    # 更新messages
                    messages.append({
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
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })

                # 继续循环，让LLM处理工具结果
                continue

            # 没有工具调用，返回结果
            elif response.get("content"):
                return response["content"]

        return "步骤执行完成，但可能未完全达到预期。"

    def reflect(self, original_task: str, execution_log: List[Dict]) -> Optional[str]:
        """
        反思阶段：评估执行结果，判断是否需要调整

        Args:
            original_task: 原始任务
            execution_log: 执行日志

        Returns:
            如果需要调整，返回调整后的新计划；否则返回None
        """
        print(f"\n[{self.name}] 正在反思执行结果...")

        # 构建执行历史摘要
        history = "\n".join([
            f"步骤{i+1}: {log['step']}\n结果: {log['result'][:200]}"
            for i, log in enumerate(execution_log)
        ])

        reflection_prompt = f"""原始任务：{original_task}

执行历史：
{history}

请评估：
1. 任务是否已经完成？
2. 执行结果是否满意？
3. 是否需要补充或调整？

请以JSON格式回答：
{{
    "completed": true/false,
    "satisfaction": "满意/部分满意/不满意",
    "needs_adjustment": true/false,
    "adjustment_reason": "原因说明",
    "additional_steps": ["补充步骤1", "补充步骤2"] // 如果需要调整
}}

只输出JSON，不要其他内容。"""

        messages = self.conversation_history + [{
            "role": "user",
            "content": reflection_prompt
        }]

        response = self.llm.chat(messages)

        try:
            content = response["content"]
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            reflection = json.loads(content.strip())

            print(f"[{self.name}] 反思结果：任务{'已完成' if reflection.get('completed') else '未完成'}")
            print(f"[{self.name}] 满意度: {reflection.get('satisfaction', '未知')}")

            if reflection.get("needs_adjustment"):
                print(f"[{self.name}] 需要调整: {reflection.get('adjustment_reason')}")
                return reflection.get("additional_steps", [])

            return None

        except Exception as e:
            print(f"[{self.name}] 反思解析失败: {e}")
            return None

    def chat(self, user_input: str) -> str:
        """
        主交互循环：规划 -> 执行 -> 反思

        Args:
            user_input: 用户输入

        Returns:
            最终回复
        """
        # 记录用户输入
        self.conversation_history.append({
            "role": "user",
            "content": user_input
        })

        # 1. 规划阶段
        print(f"\n{'='*60}")
        print(f"【规划阶段】")
        self.current_plan = self.plan(user_input)

        # 2. 执行阶段
        print(f"\n{'='*60}")
        print(f"【执行阶段】")
        self.execution_log = []
        context = ""

        for i, step in enumerate(self.current_plan):
            result = self.execute_step(step, context)
            self.execution_log.append({
                "step": step,
                "result": result
            })
            context += f"\n步骤{i+1}结果: {result}"

        # 3. 反思阶段
        print(f"\n{'='*60}")
        print(f"【反思阶段】")
        additional_steps = self.reflect(user_input, self.execution_log)

        # 如果需要补充执行
        if additional_steps:
            print(f"\n[{self.name}] 执行补充步骤...")
            for step in additional_steps:
                result = self.execute_step(step, context)
                self.execution_log.append({
                    "step": step,
                    "result": result
                })
                context += f"\n补充步骤结果: {result}"

        # 4. 生成最终回复
        print(f"\n[{self.name}] 生成最终回复...")

        final_prompt = f"""基于以下执行结果，给用户一个完整的回复：

原始问题：{user_input}

执行结果：
{context}

请用自然语言总结结果，回复用户。"""

        messages = self.conversation_history + [{
            "role": "user",
            "content": final_prompt
        }]

        response = self.llm.chat(messages)
        final_reply = response.get("content", "抱歉，处理时出现问题。")

        # 记录最终回复
        self.conversation_history.append({
            "role": "assistant",
            "content": final_reply
        })

        print(f"\n{'='*60}\n")
        return final_reply


# ==================== 运行示例 ====================

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    print("=" * 60)
    print("规划型Agent演示")
    print("=" * 60)
    print("\n这个高级Agent具备以下能力：")
    print("1. 📋 规划：将复杂任务分解为多个步骤")
    print("2. ⚙️  执行：逐步执行每个步骤")
    print("3. 🤔 反思：评估结果，必要时调整计划")
    print("\n试试让它处理复杂任务：")
    print("- '比较北京和上海的天气，告诉我哪个更适合出门'")
    print("- '帮我计算123*456，然后搜索这个结果在数学上有什么意义'")
    print("- '查询天气，告诉我适合穿什么衣服'")
    print("\n输入 'quit' 退出")
    print("=" * 60 + "\n")

    agent = PlannerAgent(name="规划助手")

    while True:
        user_input = input("你: ").strip()

        if user_input.lower() == 'quit':
            print("再见！")
            break

        if not user_input:
            continue

        response = agent.chat(user_input)
        print(f"{'='*60}")
        print(f"{agent.name}: {response}")
        print(f"{'='*60}\n")