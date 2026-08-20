import httpx


class WeatherService:
    """
    Handles communication with the Open-Meteo API.
    """

    async def get_weather(self, city: str) -> dict:
        """
        Get current weather for a city.
        """

        # Step 1: Get latitude & longitude
        async with httpx.AsyncClient(timeout=30) as client:

            geo_response = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={
                    "name": city,
                    "count": 1,
                },
            )

            geo_response.raise_for_status()

            geo_data = geo_response.json()

            if "results" not in geo_data:
                return {
                    "success": False,
                    "error": "City not found.",
                }

            location = geo_data["results"][0]

            latitude = location["latitude"]
            longitude = location["longitude"]

            weather_response = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,wind_speed_10m",
                },
            )

            weather_response.raise_for_status()

            weather_data = weather_response.json()

            current = weather_data["current"]

            return {
                "success": True,
                "city": city,
                "temperature": current["temperature_2m"],
                "wind_speed": current["wind_speed_10m"],
            }


weather_service = WeatherService()