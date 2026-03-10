"""
MCP Client - 连接和使用MCP Server

MCP Client的职责：
1. 连接到MCP Server
2. 初始化连接并协商能力
3. 发现和使用Server提供的资源、工具、提示词
4. 将MCP能力转换为Agent可用的工具

Transport支持：
- stdio: 标准输入输出（本地进程通信）
- HTTP: HTTP/WebSocket（远程通信）
"""
import json
import subprocess
import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from .protocol import (
    MCPRequest, MCPResponse, MCPMethod,
    MCPCapabilities, MCPTool, MCPPrompt
)


@dataclass
class MCPServerInfo:
    """MCP Server信息"""
    name: str
    version: str
    capabilities: MCPCapabilities


class MCPClient:
    """
    MCP Client

    负责与MCP Server通信，提供统一的接口
    """

    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.server_info: Optional[MCPServerInfo] = None
        self.tools: Dict[str, MCPTool] = {}
        self.prompts: Dict[str, MCPPrompt] = {}
        self.request_id = 0

    def connect_stdio(self, command: List[str]) -> bool:
        """
        通过stdio连接到MCP Server

        Args:
            command: 启动Server的命令，如 ["python", "server.py"]

        Returns:
            是否连接成功
        """
        try:
            self.process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            return True
        except Exception as e:
            print(f"[MCP] 连接失败: {e}")
            return False

    def disconnect(self):
        """断开连接"""
        if self.process:
            self.process.terminate()
            self.process = None

    def _send_request(self, request: MCPRequest) -> MCPResponse:
        """发送请求并接收响应"""
        if not self.process:
            raise RuntimeError("未连接到MCP Server")

        # 发送请求（带长度前缀）
        request_json = request.to_json()
        message = f"Content-Length: {len(request_json)}\r\n\r\n{request_json}"

        self.process.stdin.write(message)
        self.process.stdin.flush()

        # 读取响应
        # 读取Content-Length
        headers = {}
        while True:
            line = self.process.stdout.readline()
            if line == "\r\n" or line == "":
                break
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip()] = value.strip()

        # 读取响应体
        content_length = int(headers.get("Content-Length", 0))
        response_json = self.process.stdout.read(content_length)

        return MCPResponse.from_json(response_json)

    def initialize(self) -> bool:
        """
        初始化MCP连接

        Returns:
            是否初始化成功
        """
        request = MCPRequest(
            method=MCPMethod.INITIALIZE.value,
            params={
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "simple-agent",
                    "version": "1.0.0"
                }
            }
        )

        response = self._send_request(request)

        if response.is_error():
            print(f"[MCP] 初始化失败: {response.error}")
            return False

        result = response.result
        self.server_info = MCPServerInfo(
            name=result.get("serverInfo", {}).get("name", "unknown"),
            version=result.get("serverInfo", {}).get("version", "0.0.0"),
            capabilities=MCPCapabilities(
                resources="resources" in result.get("capabilities", {}),
                tools="tools" in result.get("capabilities", {}),
                prompts="prompts" in result.get("capabilities", {})
            )
        )

        print(f"[MCP] 已连接到 {self.server_info.name} v{self.server_info.version}")
        return True

    def list_tools(self) -> List[MCPTool]:
        """获取Server提供的所有工具"""
        request = MCPRequest(method=MCPMethod.LIST_TOOLS.value)
        response = self._send_request(request)

        if response.is_error():
            return []

        tools = []
        for tool_data in response.result.get("tools", []):
            tool = MCPTool(
                name=tool_data["name"],
                description=tool_data["description"],
                input_schema=tool_data["inputSchema"]
            )
            tools.append(tool)
            self.tools[tool.name] = tool

        return tools

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """
        调用MCP工具

        Args:
            name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        request = MCPRequest(
            method=MCPMethod.CALL_TOOL.value,
            params={
                "name": name,
                "arguments": arguments
            }
        )

        response = self._send_request(request)

        if response.is_error():
            return f"错误: {response.error}"

        # 提取结果文本
        content = response.result.get("content", [])
        texts = []
        for item in content:
            if item.get("type") == "text":
                texts.append(item.get("text", ""))

        return "\n".join(texts)

    def list_prompts(self) -> List[MCPPrompt]:
        """获取Server提供的所有提示词"""
        request = MCPRequest(method=MCPMethod.LIST_PROMPTS.value)
        response = self._send_request(request)

        if response.is_error():
            return []

        prompts = []
        for prompt_data in response.result.get("prompts", []):
            prompt = MCPPrompt(
                name=prompt_data["name"],
                description=prompt_data["description"],
                arguments=prompt_data.get("arguments", [])
            )
            prompts.append(prompt)
            self.prompts[prompt.name] = prompt

        return prompts

    def get_prompt(self, name: str, arguments: Dict[str, str] = None) -> List[Dict]:
        """
        获取提示词消息

        Args:
            name: 提示词名称
            arguments: 提示词参数

        Returns:
            消息列表
        """
        request = MCPRequest(
            method=MCPMethod.GET_PROMPT.value,
            params={
                "name": name,
                "arguments": arguments or {}
            }
        )

        response = self._send_request(request)

        if response.is_error():
            return [{"role": "system", "content": f"获取提示词失败: {response.error}"}]

        return response.result.get("messages", [])

    def get_tool_schemas_for_llm(self) -> List[Dict]:
        """
        获取用于LLM的工具Schema

        将MCP工具转换为OpenAI工具格式
        """
        schemas = []
        for tool in self.tools.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": f"mcp_{tool.name}",
                    "description": f"[MCP] {tool.description}",
                    "parameters": tool.input_schema
                }
            })
        return schemas


class MockMCPClient:
    """
    模拟MCP Client（用于测试）

    不需要实际的Server进程，直接使用本地函数
    """

    def __init__(self):
        self.tools: Dict[str, MCPTool] = {}
        self.prompts: Dict[str, MCPPrompt] = {}
        self._tool_handlers: Dict[str, callable] = {}

    def register_tool(self, tool: MCPTool, handler: callable):
        """注册工具"""
        self.tools[tool.name] = tool
        self._tool_handlers[tool.name] = handler

    def register_prompt(self, prompt: MCPPrompt):
        """注册提示词模板"""
        self.prompts[prompt.name] = prompt

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """调用工具"""
        if name not in self._tool_handlers:
            return f"错误: 工具 {name} 不存在"
        return self._tool_handlers[name](**arguments)

    def get_tool_schemas_for_llm(self) -> List[Dict]:
        """获取工具Schema"""
        schemas = []
        for tool in self.tools.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": f"mcp_{tool.name}",
                    "description": f"[MCP] {tool.description}",
                    "parameters": tool.input_schema
                }
            })
        return schemas


# ==================== 工具函数 ====================

def create_mock_mcp_client() -> MockMCPClient:
    """
    创建一个模拟的MCP Client

    预装了一些有用的MCP工具，方便测试
    """
    client = MockMCPClient()

    # 注册文件系统工具
    def list_files(directory: str = ".") -> str:
        import os
        try:
            items = os.listdir(directory)
            return "\n".join(f"{'📁' if os.path.isdir(os.path.join(directory, i)) else '📄'} {i}" for i in items)
        except Exception as e:
            return f"错误: {e}"

    client.register_tool(
        MCPTool(
            name="list_files",
            description="列出目录中的文件和子目录",
            input_schema={
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "目录路径，默认当前目录"
                    }
                },
                "required": []
            }
        ),
        list_files
    )

    # 注册时间工具
    def get_current_time(timezone: str = "local") -> str:
        from datetime import datetime
        now = datetime.now()
        return f"当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}"

    client.register_tool(
        MCPTool(
            name="get_current_time",
            description="获取当前时间",
            input_schema={
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "时区，默认本地时区"
                    }
                },
                "required": []
            }
        ),
        get_current_time
    )

    # 注册HTTP请求工具
    def http_get(url: str) -> str:
        import urllib.request
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                return response.read().decode('utf-8')[:1000]  # 限制输出长度
        except Exception as e:
            return f"请求失败: {e}"

    client.register_tool(
        MCPTool(
            name="http_get",
            description="发送HTTP GET请求",
            input_schema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "请求URL"
                    }
                },
                "required": ["url"]
            }
        ),
        http_get
    )

    return client