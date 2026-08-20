import re

from app.mcp.base import BaseMCPTool


class CalculatorTool(BaseMCPTool):
    """
    Calculator MCP Tool.
    """

    name = "calculator"

    description = "Perform mathematical calculations."

    async def execute(self, **kwargs):

        expression = kwargs.get("expression", "")

        expression = re.sub(
            r"[^0-9+\-*/(). ]",
            "",
            expression,
        )

        try:
            result = eval(expression)

            return {
                "success": True,
                "result": result,
            }

        except Exception:

            return {
                "success": False,
                "error": "Invalid expression.",
            }