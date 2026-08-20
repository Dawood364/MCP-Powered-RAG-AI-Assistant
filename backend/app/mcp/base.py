from abc import ABC, abstractmethod
from typing import Any


class BaseMCPTool(ABC):
    """
    Base class for every MCP tool.

    Every tool (Calculator, Weather, GitHub, Gmail, Notes, etc.)
    must inherit from this class.
    """

    # Unique tool name
    name: str

    # Tool description (used later for LLM tool selection)
    description: str

    @abstractmethod
    async def execute(self, **kwargs: Any) -> Any:
        """
        Execute the tool.

        Every MCP tool must implement this method.

        Example:
            await calculator.execute(expression="5 * 10")
            await weather.execute(city="Lahore")
        """
        pass