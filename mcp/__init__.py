"""
MCP (Model Context Protocol) 模块

MCP是一个开放协议，用于标准化LLM应用与外部数据源和工具的连接

主要组件：
- protocol: MCP协议实现
- client: MCP客户端
"""
from .protocol import (
    MCPRequest,
    MCPResponse,
    MCPMethod,
    MCPCapabilities,
    MCPResource,
    MCPTool,
    MCPPrompt,
    MCPServer,
    create_filesystem_server
)
from .client import (
    MCPClient,
    MockMCPClient,
    create_mock_mcp_client
)

__all__ = [
    # Protocol
    'MCPRequest',
    'MCPResponse',
    'MCPMethod',
    'MCPCapabilities',
    'MCPResource',
    'MCPTool',
    'MCPPrompt',
    'MCPServer',
    'create_filesystem_server',
    # Client
    'MCPClient',
    'MockMCPClient',
    'create_mock_mcp_client'
]