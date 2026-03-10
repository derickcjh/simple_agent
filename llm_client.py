"""
LLM客户端模块
负责与大语言模型API进行通信
"""
import os
import json
import logging
from datetime import datetime
from openai import OpenAI
from typing import List, Dict


# 配置日志
def setup_logger():
    """设置 LLM 日志记录器"""
    logger = logging.getLogger("LLMLogger")

    if not logger.handlers:
        logger.setLevel(logging.DEBUG)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 文件处理器 - 保存到 logs 目录
        log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, f"llm_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)

        # 简单日志格式
        formatter = logging.Formatter('%(asctime)s\n%(message)s\n', datefmt='%Y-%m-%d %H:%M:%S')
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger


logger = setup_logger()


class LLMClient:
    """LLM客户端类，封装API调用逻辑"""

    def __init__(self):
        """初始化客户端，从环境变量读取配置"""
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        )
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.call_count = 0  # 调用计数器

    def chat(self, messages: List[Dict], tools: List[Dict] = None) -> Dict:
        """
        调用LLM进行对话

        Args:
            messages: 对话历史列表，格式为 [{"role": "user/assistant/system", "content": "..."}]
            tools: 可用工具列表（可选）

        Returns:
            LLM的响应字典，包含role和content（或tool_calls）
        """
        self.call_count += 1

        # 构建请求参数
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        # 记录请求
        log_lines = [
            f"{'='*60} [LLM 请求 #{self.call_count}] {'='*60}",
            f"Model: {self.model}",
            f"Messages:",
            json.dumps(messages, ensure_ascii=False, indent=2),
        ]
        if tools:
            log_lines.append(f"Tools: {json.dumps(tools, ensure_ascii=False, indent=2)}")
        # logger.info('\n'.join(log_lines))

        # 调用API
        response = self.client.chat.completions.create(**kwargs)

        # 提取响应
        message = response.choices[0].message
        result = {
            "role": message.role,
            "content": message.content,
            "tool_calls": message.tool_calls if hasattr(message, 'tool_calls') else None
        }

        # 记录响应
        response_log = [
            f"{'='*60} [LLM 响应 #{self.call_count}] {'='*60}",
            f"Content: {result['content']}",
        ]
        if result['tool_calls']:
            # 将 tool_calls 转换为可序列化格式
            tc_list = []
            for tc in result['tool_calls']:
                tc_list.append({
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })
            response_log.append(f"Tool Calls: {json.dumps(tc_list, ensure_ascii=False, indent=2)}")

        # 记录 usage
        if hasattr(response, 'usage'):
            response_log.append(f"Usage: {json.dumps({'prompt_tokens': response.usage.prompt_tokens, 'completion_tokens': response.usage.completion_tokens, 'total_tokens': response.usage.total_tokens}, ensure_ascii=False)}")

        # logger.info('\n'.join(response_log))

        return result

    def chat_raw(self, messages: List[Dict], tools: List[Dict] = None):
        """
        调用LLM并返回原始响应对象（包含usage等信息）
        """
        self.call_count += 1

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        # 记录请求
        log_lines = [
            f"{'='*60} [LLM 请求 #{self.call_count}] {'='*60}",
            f"Model: {self.model}",
            f"Messages:",
            json.dumps(messages, ensure_ascii=False, indent=2),
        ]
        if tools:
            log_lines.append(f"Tools: {json.dumps(tools, ensure_ascii=False, indent=2)}")
        logger.info('\n'.join(log_lines))

        response = self.client.chat.completions.create(**kwargs)

        # 记录响应
        message = response.choices[0].message
        result = {
            "role": message.role,
            "content": message.content,
            "tool_calls": message.tool_calls if hasattr(message, 'tool_calls') else None
        }

        response_log = [
            f"{'='*60} [LLM 响应 #{self.call_count}] {'='*60}",
            f"Content: {result['content']}",
        ]
        if result['tool_calls']:
            tc_list = []
            for tc in result['tool_calls']:
                tc_list.append({
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })
            response_log.append(f"Tool Calls: {json.dumps(tc_list, ensure_ascii=False, indent=2)}")

        if hasattr(response, 'usage'):
            response_log.append(f"Usage: {json.dumps({'prompt_tokens': response.usage.prompt_tokens, 'completion_tokens': response.usage.completion_tokens, 'total_tokens': response.usage.total_tokens}, ensure_ascii=False)}")

        logger.info('\n'.join(response_log))

        return response