from app.mcp.base import BaseMCPTool

from app.mcp.tools.calculator import CalculatorTool
from app.mcp.tools.weather import WeatherTool
from app.mcp.tools.github import GitHubTool
from app.mcp.tools.gmail import GmailTool
from app.mcp.tools.spotify import SpotifyTool


class MCPRegistry:
    """
    Registry for all available MCP tools.
    """

    def __init__(self):
        self._tools: dict[str, BaseMCPTool] = {}

    def register(self, tool: BaseMCPTool) -> None:
        """
        Register a tool.
        """

        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseMCPTool | None:
        """
        Get a tool by its name.
        """

        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        """
        Return all registered tool names.
        """

        return list(self._tools.keys())


registry = MCPRegistry()


# Register MCP tools
registry.register(CalculatorTool())
registry.register(WeatherTool())
registry.register(GitHubTool())
registry.register(GmailTool())
registry.register(SpotifyTool())