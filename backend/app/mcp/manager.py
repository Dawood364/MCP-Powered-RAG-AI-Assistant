from typing import Any

from app.mcp.registry import registry


class MCPManager:
    """
    Executes MCP tools.
    """

    async def execute(
        self,
        tool_name: str,
        **kwargs: Any,
    ) -> Any:
        """
        Execute a registered tool.
        """

        tool = registry.get(tool_name)

        if tool is None:
            raise ValueError(
                f"MCP Tool '{tool_name}' is not registered."
            )

        return await tool.execute(**kwargs)


mcp_manager = MCPManager()