"""
工具模块
定义agent可以使用的工具（函数）
"""
import json
from typing import Dict, Any, List


# ==================== 工具函数定义 ====================

def get_weather(city: str) -> str:
    """
    获取指定城市的天气信息（模拟数据）

    Args:
        city: 城市名称

    Returns:
        天气信息字符串
    """
    # 这是一个模拟的天气API
    weather_data = {
        "北京": "晴天，温度15°C，空气质量良好",
        "上海": "多云，温度18°C，有轻微雾霾",
        "深圳": "小雨，温度22°C，湿度较高",
        "成都": "阴天，温度12°C，空气质量优"
    }
    return weather_data.get(city, f"未找到{city}的天气信息")


def calculate(expression: str) -> str:
    """
    计算数学表达式

    Args:
        expression: 数学表达式字符串，如 "2 + 3 * 4"

    Returns:
        计算结果字符串
    """
    try:
        # 安全起见，只允许基本数学运算
        allowed_chars = set("0123456789+-*/.() ")
        if not all(c in allowed_chars for c in expression):
            return "错误：表达式包含不允许的字符"

        result = eval(expression)
        return f"计算结果: {result}"
    except Exception as e:
        return f"计算错误: {str(e)}"


def search_web(query: str) -> str:
    """
    模拟网络搜索功能

    Args:
        query: 搜索关键词

    Returns:
        模拟的搜索结果
    """
    # 这是一个模拟的搜索结果
    mock_results = {
        "Python": "Python是一种广泛使用的高级编程语言，由Guido van Rossum于1991年创建。",
        "机器学习": "机器学习是人工智能的一个分支，它使计算机能够从数据中学习和改进。",
        "Agent": "智能代理(Agent)是一个能够感知环境并采取行动以实现目标的系统。"
    }

    for keyword, result in mock_results.items():
        if keyword.lower() in query.lower():
            return f"搜索'{query}'的结果: {result}"

    return f"搜索'{query}'的结果: 未找到相关信息（这是模拟数据）"


# ==================== 工具注册表 ====================

# 工具函数映射表：工具名 -> 函数
TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "calculate": calculate,
    "search_web": search_web
}

# 工具的JSON Schema描述，用于告诉LLM如何使用这些工具
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如：北京、上海、深圳"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式，支持加减乘除和括号",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如：(2 + 3) * 4"
                    }
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "在网络上搜索信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词或问题"
                    }
                },
                "required": ["query"]
            }
        }
    }
]


def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> str:
    """
    执行工具函数

    Args:
        tool_name: 工具名称
        arguments: 工具参数字典

    Returns:
        工具执行结果字符串
    """
    if tool_name not in TOOL_FUNCTIONS:
        return f"错误：未知的工具 '{tool_name}'"

    try:
        func = TOOL_FUNCTIONS[tool_name]
        result = func(**arguments)
        return str(result)
    except Exception as e:
        return f"工具执行错误: {str(e)}"