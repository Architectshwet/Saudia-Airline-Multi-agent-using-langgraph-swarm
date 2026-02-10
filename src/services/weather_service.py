"""
Weather Service
Handles weather information retrieval for cities using AccuWeather API.
"""

import json
import traceback

import httpx

from src.config.settings import ACCUWEATHER_API_KEY, ACCUWEATHER_BASE_URL
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WeatherService:
    """Service for retrieving weather information"""

    async def get_weather_info(self, thread_id: str, session_data: dict, city_name: str, date_to_check: str) -> dict:
        """Get weather information for a specific city and date.

        This follows a two-step process:
        1. Get location key from city name
        2. Get weather forecast using location key

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            city_name: Name of the city to get weather for
            date_to_check: Date to check weather for

        Returns:
            dict: JSON response with weather_information and next_action
        """
        try:
            logger.info(f"[get_weather_info] Called with city_name: {city_name}, date_to_check: {date_to_check}")

            async with httpx.AsyncClient(timeout=30.0) as client:
                # ============================================================
                # STEP 1: Get location key from city name
                # ============================================================
                logger.info(f"[get_weather_info] Step 1: Getting location key for {city_name}")

                location_url = f"{ACCUWEATHER_BASE_URL}/locations/v1/search"
                location_params = {"q": city_name, "apikey": ACCUWEATHER_API_KEY}

                location_response = await client.get(location_url, params=location_params)

                if location_response.status_code != 200:
                    logger.error(f"[get_weather_info] Location API failed: {location_response.status_code}")
                    return {
                        "weather_information": "{}",
                        "next_action": f"Sorry, we couldn't find location information for {city_name}. Please check the city name and try again.",
                    }

                location_data = location_response.json()

                # Extract location key
                if not location_data or len(location_data) == 0:
                    logger.error(f"[get_weather_info] No location found for {city_name}")
                    return {
                        "weather_information": "{}",
                        "next_action": f"Sorry, no location found for {city_name}. Please check the city name.",
                    }

                location_key = str(location_data[0]["Key"])
                logger.info(f"[get_weather_info] ✅ Location key retrieved: {location_key}")

                # ============================================================
                # STEP 2: Get weather forecast using location key
                # ============================================================
                logger.info(f"[get_weather_info] Step 2: Getting weather forecast for location key {location_key}")

                forecast_url = f"{ACCUWEATHER_BASE_URL}/forecasts/v1/daily/1day/{location_key}"
                forecast_params = {"apikey": ACCUWEATHER_API_KEY}

                forecast_response = await client.get(forecast_url, params=forecast_params)

                if forecast_response.status_code != 200:
                    logger.error(f"[get_weather_info] Forecast API failed: {forecast_response.status_code}")
                    return {
                        "weather_information": "{}",
                        "next_action": f"Sorry, we couldn't retrieve weather information for {city_name} at the moment. Please try again later.",
                    }

                forecast_data = forecast_response.json()
                logger.info("[get_weather_info] ✅ Weather forecast retrieved successfully")

                # Add effective date to the data
                forecast_data["EffectiveDate"] = date_to_check

                # Build next_action message
                next_action = f"Always say the weather details you found was for the date {date_to_check}. Just keep in mind, in dubai if its hot, the weather is considered as bad. In Europe if its rainy and cludy, the weathere is considered as bad"

                return {"weather_information": json.dumps(forecast_data), "next_action": next_action}

        except httpx.HTTPError as e:
            logger.error(f"[get_weather_info] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {
                "weather_information": "{}",
                "next_action": "A network error occurred while retrieving weather information. Please try again.",
            }

        except Exception as e:
            logger.error(f"[get_weather_info] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "weather_information": "{}",
                "next_action": "An error occurred while retrieving weather information. Please try again.",
            }


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
weather_service = WeatherService()
