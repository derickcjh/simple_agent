"""
MCP (Model Context Protocol) 核心协议实现

MCP是一个开放协议，用于标准化LLM应用与外部数据源/工具的连接

核心概念：
1. Protocol: 基于JSON-RPC 2.0
2. Transport: 通信方式（stdio, HTTP, WebSocket等）
3. Server: 提供资源、工具、提示词
4. Client: 连接并使用Server提供的能力

参考: https://modelcontextprotocol.io/
"""
import json
import uuid
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import asyncio


class MCPMethod(str, Enum):
    """MCP协议方法"""
    # 生命周期
    INITIALIZE = "initialize"
    INITIALIZED = "notifications/initialized"
    PING = "ping"

    # 资源
    LIST_RESOURCES = "resources/list"
    READ_RESOURCE = "resources/read"

    # 工具
    LIST_TOOLS = "tools/list"
    CALL_TOOL = "tools/call"

    # 提示词
    LIST_PROMPTS = "prompts/list"
    GET_PROMPT = "prompts/get"


@dataclass
class MCPRequest:
    """MCP请求"""
    jsonrpc: str = "2.0"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    method: str = ""
    params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "jsonrpc": self.jsonrpc,
            "id": self.id,
            "method": self.method,
            "params": self.params
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict())


@dataclass
class MCPResponse:
    """MCP响应"""
    jsonrpc: str = "2.0"
    id: str = ""
    result: Any = None
    error: Optional[Dict] = None

    @classmethod
    def from_dict(cls, data: Dict) -> 'MCPResponse':
        return cls(
            jsonrpc=data.get("jsonrpc", "2.0"),
            id=data.get("id", ""),
            result=data.get("result"),
            error=data.get("error")
        )

    @classmethod
    def from_json(cls, json_str: str) -> 'MCPResponse':
        return cls.from_dict(json.loads(json_str))

    def to_dict(self) -> Dict:
        d = {"jsonrpc": self.jsonrpc, "id": self.id}
        if self.error:
            d["error"] = self.error
        else:
            d["result"] = self.result
        return d

    def is_error(self) -> bool:
        return self.error is not None


# ==================== MCP核心类型 ====================

@dataclass
class MCPCapabilities:
    """MCP能力声明"""
    resources: bool = False
    tools: bool = False
    prompts: bool = False

    def to_dict(self) -> Dict:
        caps = {}
        if self.resources:
            caps["resources"] = {}
        if self.tools:
            caps["tools"] = {}
        if self.prompts:
            caps["prompts"] = {}
        return caps


@dataclass
class MCPResource:
    """MCP资源定义"""
    uri: str                    # 资源URI，如 "file:///path/to/file"
    name: str                   # 资源名称
    description: str = ""       # 描述
    mime_type: str = "text/plain"

    def to_dict(self) -> Dict:
        return {
            "uri": self.uri,
            "name": self.name,
            "description": self.description,
            "mimeType": self.mime_type
        }


@dataclass
class MCPTool:
    """MCP工具定义"""
    name: str                   # 工具名称
    description: str            # 工具描述
    input_schema: Dict          # 输入参数JSON Schema

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema
        }


@dataclass
class MCPPrompt:
    """MCP提示词模板"""
    name: str                   # 提示词名称
    description: str            # 描述
    arguments: List[Dict] = field(default_factory=list)  # 参数定义

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "arguments": self.arguments
        }


# ==================== MCP Server ====================

class MCPServer:
    """
    MCP Server基类

    Server提供三种能力：
    1. Resources: 可读取的资源（文件、数据库记录等）
    2. Tools: 可调用的工具（函数）
    3. Prompts: 预定义的提示词模板
    """

    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.capabilities = MCPCapabilities()
        self.resources: Dict[str, MCPResource] = {}
        self.tools: Dict[str, MCPTool] = {}
        self.prompts: Dict[str, MCPPrompt] = {}
        self._tool_handlers: Dict[str, Callable] = {}
        self._resource_handlers: Dict[str, Callable] = {}
        self._prompt_handlers: Dict[str, Callable] = {}

    def add_resource(self, resource: MCPResource, handler: Callable):
        """添加资源及其处理器"""
        self.resources[resource.uri] = resource
        self._resource_handlers[resource.uri] = handler
        self.capabilities.resources = True

    def add_tool(self, tool: MCPTool, handler: Callable):
        """添加工具及其处理器"""
        self.tools[tool.name] = tool
        self._tool_handlers[tool.name] = handler
        self.capabilities.tools = True

    def add_prompt(self, prompt: MCPPrompt, handler: Callable):
        """添加提示词及其处理器"""
        self.prompts[prompt.name] = prompt
        self._prompt_handlers[prompt.name] = handler
        self.capabilities.prompts = True

    def handle_request(self, request: MCPRequest) -> MCPResponse:
        """处理MCP请求"""
        method = request.method
        params = request.params

        try:
            if method == MCPMethod.INITIALIZE.value:
                return self._handle_initialize(params)
            elif method == MCPMethod.LIST_RESOURCES.value:
                return self._handle_list_resources()
            elif method == MCPMethod.READ_RESOURCE.value:
                return self._handle_read_resource(params)
            elif method == MCPMethod.LIST_TOOLS.value:
                return self._handle_list_tools()
            elif method == MCPMethod.CALL_TOOL.value:
                return self._handle_call_tool(params)
            elif method == MCPMethod.LIST_PROMPTS.value:
                return self._handle_list_prompts()
            elif method == MCPMethod.GET_PROMPT.value:
                return self._handle_get_prompt(params)
            else:
                return MCPResponse(
                    id=request.id,
                    error={"code": -32601, "message": f"方法不存在: {method}"}
                )
        except Exception as e:
            return MCPResponse(
                id=request.id,
                error={"code": -32603, "message": str(e)}
            )

    def _handle_initialize(self, params: Dict) -> MCPResponse:
        """处理初始化请求"""
        return MCPResponse(
            result={
                "protocolVersion": "2024-11-05",
                "capabilities": self.capabilities.to_dict(),
                "serverInfo": {
                    "name": self.name,
                    "version": self.version
                }
            }
        )

    def _handle_list_resources(self) -> MCPResponse:
        """列出所有资源"""
        return MCPResponse(
            result={
                "resources": [r.to_dict() for r in self.resources.values()]
            }
        )

    def _handle_read_resource(self, params: Dict) -> MCPResponse:
        """读取资源"""
        uri = params.get("uri")
        if not uri:
            return MCPResponse(error={"code": -32602, "message": "缺少uri参数"})

        handler = self._resource_handlers.get(uri)
        if not handler:
            return MCPResponse(error={"code": -32602, "message": f"资源不存在: {uri}"})

        content = handler()
        resource = self.resources.get(uri)

        return MCPResponse(
            result={
                "contents": [{
                    "uri": uri,
                    "mimeType": resource.mime_type if resource else "text/plain",
                    "text": content
                }]
            }
        )

    def _handle_list_tools(self) -> MCPResponse:
        """列出所有工具"""
        return MCPResponse(
            result={
                "tools": [t.to_dict() for t in self.tools.values()]
            }
        )

    def _handle_call_tool(self, params: Dict) -> MCPResponse:
        """调用工具"""
        name = params.get("name")
        arguments = params.get("arguments", {})

        handler = self._tool_handlers.get(name)
        if not handler:
            return MCPResponse(error={"code": -32602, "message": f"工具不存在: {name}"})

        result = handler(**arguments)

        return MCPResponse(
            result={
                "content": [{
                    "type": "text",
                    "text": str(result)
                }]
            }
        )

    def _handle_list_prompts(self) -> MCPResponse:
        """列出所有提示词"""
        return MCPResponse(
            result={
                "prompts": [p.to_dict() for p in self.prompts.values()]
            }
        )

    def _handle_get_prompt(self, params: Dict) -> MCPResponse:
        """获取提示词"""
        name = params.get("name")
        arguments = params.get("arguments", {})

        handler = self._prompt_handlers.get(name)
        if not handler:
            return MCPResponse(error={"code": -32602, "message": f"提示词不存在: {name}"})

        messages = handler(**arguments)

        return MCPResponse(
            result={
                "messages": messages
            }
        )


# ==================== 示例MCP Server ====================

def create_filesystem_server(base_path: str = ".") -> MCPServer:
    """
    创建一个文件系统MCP Server

    提供能力：
    - 读取文件资源
    - 列出目录工具
    - 搜索文件工具
    """
    import os

    server = MCPServer("filesystem-server", "1.0.0")

    # 添加工具：列出目录
    def list_directory(path: str = ".") -> str:
        """列出目录内容"""
        full_path = os.path.join(base_path, path)
        try:
            items = os.listdir(full_path)
            return "\n".join(items)
        except Exception as e:
            return f"错误: {e}"

    server.add_tool(
        MCPTool(
            name="list_directory",
            description="列出指定目录的文件和子目录",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "目录路径，默认为当前目录"
                    }
                },
                "required": []
            }
        ),
        list_directory
    )

    # 添加工具：读取文件
    def read_file(path: str) -> str:
        """读取文件内容"""
        full_path = os.path.join(base_path, path)
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"错误: {e}"

    server.add_tool(
        MCPTool(
            name="read_file",
            description="读取文件内容",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件路径"
                    }
                },
                "required": ["path"]
            }
        ),
        read_file
    )

    # 添加提示词：代码审查
    def code_review_prompt(code: str = "") -> List[Dict]:
        """生成代码审查提示词"""
        return [
            {
                "role": "user",
                "content": f"请审查以下代码：\n\n```\n{code}\n```"
            }
        ]

    server.add_prompt(
        MCPPrompt(
            name="code_review",
            description="代码审查提示词模板",
            arguments=[
                {
                    "name": "code",
                    "description": "待审查的代码",
                    "required": True
                }
            ]
        ),
        code_review_prompt
    )

    return server