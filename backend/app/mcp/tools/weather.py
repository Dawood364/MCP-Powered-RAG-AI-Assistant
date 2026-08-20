from app.mcp.base import BaseMCPTool
from app.services.weather_service import weather_service


class WeatherTool(BaseMCPTool):
    """
    Weather MCP Tool.
    """

    name = "weather"

    description = "Get current weather information."

    async def execute(self, **kwargs):
        """
        Execute the weather tool.
        """

        city = kwargs.get("city", "")

        result = await weather_service.get_weather(city)

        if not result["success"]:
            return result

        return {
            "success": True,
            "result": (
                f"Weather in {result['city']}\n"
                f"Temperature: {result['temperature']}°C\n"
                f"Wind Speed: {result['wind_speed']} km/h"
            ),
        }