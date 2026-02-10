"""
Itinerary Planner Service

Handles travel itinerary planning operations for users.
"""

import asyncio
import json
import os
import random
import traceback
from datetime import datetime
from typing import List

import httpx
from openai import OpenAI
from pydantic import BaseModel

from src.config.settings import OPENAI_API_KEY, SERPAPI_KEY
from src.utils.logger import get_logger

logger = get_logger(__name__)


# Pydantic models for structured output
class Plan(BaseModel):
    title: str
    subTitle: str
    description: str


class Day(BaseModel):
    date: str
    plans: List[Plan]


class Trip(BaseModel):
    days: List[Day]


class ItineraryPlannerService:
    """Service for planning travel itineraries."""

    def __init__(self):
        self.logger = logger
        self.openai_client = OpenAI(api_key=OPENAI_API_KEY)

    async def plan_itinerary(
        self, thread_id: str, session_data: dict, place: str, start_date: str, end_date: str, lang: str = "English"
    ) -> dict:
        """
        Plan an itinerary for the user.

        Args:
            thread_id: Thread ID
            session_data: Session data
            place: Name of the place (city or country)
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with card_widget, itinerary_plan, and next_action
        """
        self.logger.info("[plan_itinerary] Starting itinerary planning process")
        self.logger.info(
            f"[plan_itinerary] place: {place}, start_date: {start_date}, end_date: {end_date}, lang: {lang}"
        )

        try:
            # Normalize language
            if lang and lang.lower().startswith("e"):
                lang = "english"
            else:
                lang = "arabic"

            # Build say message
            say_messages = {
                "english": "Please wait while I make the perfect itinerary for you",
                "arabic": "يرجى الانتظار بينما أقوم بإعداد البرنامج المثالي لك",
            }

            # Step 1: Generate itinerary using OpenAI structured outputs
            self.logger.info("[plan_itinerary] Step 1: Generating itinerary with OpenAI...")
            days = await self._generate_itinerary_with_openai(place, start_date, end_date, lang)

            # Log days structure
            self.logger.info(f"[plan_itinerary] Days structure: {json.dumps(days, indent=2, ensure_ascii=False)}")

            if not days or len(days) == 0:
                return {
                    "card_widget": {},
                    "itinerary_plan": [],
                    "next_action": "Failed to generate itinerary. Please try again.",
                }

            self.logger.info(f"[plan_itinerary] Generated {len(days)} days of itinerary")

            # Step 2: Build place query parameters
            place_params = {
                "english": {"place_query": f"Place - {place}", "hl": "en"},
                "arabic": {"place_query": f"المكان - {place}", "hl": "ar"},
            }

            place_query = place_params[lang.lower()]["place_query"]
            hl = place_params[lang.lower()]["hl"]

            # Step 3: Build search queries for each plan
            search_queries = []
            for day in days:
                for plan in day.get("plans", []):
                    search_queries.append(f"{plan['title']}, {place}")

            self.logger.info(f"[plan_itinerary] Step 2: Generated {len(search_queries)} search queries")

            # Step 4: Iteration - Get images for each plan (parallel)
            self.logger.info("[plan_itinerary] Step 3: Fetching images for activities...")
            search_results = await self._fetch_activity_images(search_queries, hl)

            self.logger.info(f"[plan_itinerary] Fetched {len(search_results)} image results")

            # Step 5: Get place photo
            self.logger.info("[plan_itinerary] Step 4: Fetching place photo...")
            self.logger.info(f"[plan_itinerary] Place photo params - q: {place_query}, hl: {hl}")
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                place_photo_response = await client.get(
                    "https://serpapi.com/search.json",
                    params={
                        "engine": "google_images",
                        "q": place_query,
                        "api_key": SERPAPI_KEY,
                        "hl": hl,
                    },
                )

                self.logger.info(f"[plan_itinerary] Place photo API status: {place_photo_response.status_code}")
                
                if place_photo_response.status_code != 200:
                    self.logger.error(
                        f"[plan_itinerary] Place photo API failed: {place_photo_response.status_code}, response: {place_photo_response.text}"
                    )
                    return {
                        "card_widget": {},
                        "itinerary_plan": [],
                        "next_action": "Failed to fetch place images. Please try again.",
                    }

                place_photo_data = place_photo_response.json()
                self.logger.info(
                    f"[plan_itinerary] Place photo data fetched, images count: {len(place_photo_data.get('images_results', []))}"
                )

            # Step 6: Get place description using LLM
            self.logger.info("[plan_itinerary] Step 5: Getting place description...")
            place_description = await self._get_place_description(place, lang)

            # Step 7: Build card widget
            self.logger.info("[plan_itinerary] Step 6: Building card widget...")
            result = self._build_card_widget(
                search_results=search_results,
                days=days,
                place_photo_data=place_photo_data,
                place=place,
                start_date=start_date,
                end_date=end_date,
                lang=lang,
                place_description=place_description,
            )

            self.logger.info("[plan_itinerary] ✅ Card widget created successfully")

            return result

        except Exception as e:
            self.logger.error(f"[plan_itinerary] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "card_widget": {},
                "itinerary_plan": [],
                "next_action": "An unexpected error occurred while planning itinerary. Please try again.",
            }

    async def _generate_itinerary_with_openai(self, place: str, start_date: str, end_date: str, lang: str) -> list:
        """Generate itinerary using OpenAI with structured outputs (gpt-5.1)."""
        try:
            system_prompt = f"""
You are a travel itinerary assistant. Your task is to generate detailed, structured travel plans in JSON format based on user preferences and in {lang} language wherever possible.
Each itinerary consists of multiple days, with details such as the date, and planned activities. Ensure:
- The date follows the format YYYY-MM-DD.
- Each day includes an array of activities, with each activity containing a title, sub-title, and description in {lang} language. Include more than one activity per day.

Ensure that the generated response is valid according to the schema, logically structured, and relevant to the provided input.
"""

            query = f"Plan an itinerary from {start_date} to {end_date}. I am travelling to {place}"

            self.logger.info(f"[_generate_itinerary_with_openai] Calling OpenAI with query: {query}")

            # Call OpenAI with structured outputs (no beta needed, no async wrapper needed)
            completion = self.openai_client.chat.completions.parse(
                model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
                response_format=Trip,
                temperature=0.1,
                max_completion_tokens=5000,
            )

            event = completion.choices[0].message.parsed

            # Convert Pydantic model to dict
            trip_data = event.model_dump()
            days = trip_data.get("days", [])

            self.logger.info(f"[_generate_itinerary_with_openai] Generated {len(days)} days")

            return days

        except Exception as e:
            self.logger.error(f"[_generate_itinerary_with_openai] Error: {e}")
            self.logger.error(traceback.format_exc())
            return []

    async def _fetch_activity_images(self, search_queries: list, hl: str) -> list:
        """Fetch images for each activity using SerpAPI (parallel execution)."""
        try:
            async def fetch_single_image(query: str, hl_param: str, client: httpx.AsyncClient) -> dict:
                """Helper to fetch a single image search result."""
                try:
                    self.logger.info(f"[fetch_activity_images] Fetching image for query: {query}, hl: {hl_param}")
                    
                    response = await client.get(
                        "https://serpapi.com/search.json",
                        params={
                            "engine": "google_images",
                            "api_key": SERPAPI_KEY,
                            "q": query,
                            "hl": hl_param,
                        },
                        timeout=30.0,
                    )

                    if response.status_code == 200:
                        result = response.json()
                        self.logger.info(
                            f"[fetch_activity_images] Success for query: {query}, found {len(result.get('images_results', []))} images"
                        )
                        return result
                    else:
                        self.logger.error(
                            f"[fetch_activity_images] Failed for query: {query}, status: {response.status_code}, error: {response.text}"
                        )
                        return {"images_results": []}
                except Exception as e:
                    self.logger.error(f"[fetch_activity_images] Error for query {query}: {e}")
                    return {"images_results": []}

            # Fetch all images in parallel
            async with httpx.AsyncClient(timeout=60.0) as client:
                tasks = [fetch_single_image(query, hl, client) for query in search_queries]
                results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out exceptions and convert to proper format
            search_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"[fetch_activity_images] Exception for query {i}: {result}")
                    search_results.append({"images_results": []})
                else:
                    search_results.append(result)

            self.logger.info(f"[fetch_activity_images] Total results fetched: {len(search_results)}")
            return search_results

        except Exception as e:
            self.logger.error(f"[_fetch_activity_images] Error: {e}")
            self.logger.error(traceback.format_exc())
            return []

    async def _get_place_description(self, place: str, lang: str) -> str:
        """Get place description using OpenAI gpt-5.1."""
        try:
            self.logger.info(f"[_get_place_description] Getting description for place: {place} in {lang}")
            
            completion = self.openai_client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
                messages=[
                    {
                        "role": "system",
                        "content": f"Give a short description of the place {place} in {lang}. It should not be more than two sentences.",
                    }
                ],
                temperature=0.2,
                max_completion_tokens=400,
            )

            description = completion.choices[0].message.content
            self.logger.info(f"[_get_place_description] Description generated: {description}")
            return description

        except Exception as e:
            self.logger.error(f"[_get_place_description] Error: {e}")
            self.logger.error(traceback.format_exc())
            return ""

    def _build_card_widget(
        self,
        search_results: list,
        days: list,
        place_photo_data: dict,
        place: str,
        start_date: str,
        end_date: str,
        lang: str,
        place_description: str,
    ) -> dict:
        """Build the card widget from itinerary data."""

        # Filter excluded sources (from YAML line 396-401)
        excluded_sources = [
            "Facebook",
            "Instagram",
            "Destination KSA",
            "Alamy",
            "YouTube",
            "Leaders MENA",
            "TikTok",
            "Social News XYZ",
            "Times of India",
            "NDTV",
            "Arab News",
            "CEIC",
            "حجز تاكسي مطار جدة - حجز تاكسي مطار جدة",
            "المطار",
            "Welcome Saudi",
            "Solo Spa",
            "Flynas",
            "المعرفة للكل",
        ]
        excluded_tags = ["Licensable", "يجوز ترخيصها"]

        # Get place photo
        photo_details = place_photo_data.get("images_results", [])
        filtered_photos = [
            img
            for img in photo_details
            if img.get("source") not in excluded_sources and img.get("tag") not in excluded_tags
        ]

        place_photo = ""
        if filtered_photos:
            place_photo = random.choice(filtered_photos).get("original", "")

        # Calculate days to departure
        date_obj = datetime.strptime(start_date, "%Y-%m-%d")
        today = datetime.now()
        days_difference = (date_obj - today).days

        # Language-specific labels
        additional_labels = {
            "english": {
                "dayLabel": "Day",
                "daysToDepartLabel": f"{days_difference} days to departure",
                "viewDetailedItineraryLabel": "View detailed itinerary",
            },
            "arabic": {
                "dayLabel": "يوم",
                "daysToDepartLabel": f"تبقى {days_difference} أيام على موعد المغادرة",
                "viewDetailedItineraryLabel": "عرض البرنامج التفصيلي",
            },
        }

        # Build itinerary plan with images
        itinerary_plan = []
        counter = 0
        day_counter = 1

        for day in days:
            day["label"] = f"{additional_labels[lang.lower()]['dayLabel']} {day_counter}"

            for idx, plan in enumerate(day.get("plans", [])):
                try:
                    # Get images for this plan
                    plan_images = search_results[counter].get("images_results", [])
                    filtered_images = [
                        img
                        for img in plan_images
                        if img.get("source") not in excluded_sources and img.get("tag") not in excluded_tags
                    ]

                    if filtered_images:
                        random_result = random.choice(filtered_images)
                        day["plans"][idx]["imageUrl"] = random_result.get("original", place_photo)
                    else:
                        day["plans"][idx]["imageUrl"] = place_photo
                except Exception:
                    day["plans"][idx]["imageUrl"] = place_photo

                counter += 1

            itinerary_plan.append(day)
            day_counter += 1

        # Build labels for card widget
        labels = {
            "english": {"topHelperText": f"{place_description}\nHere's a suggested itinerary:"},
            "arabic": {"topHelperText": f"{place_description}\nإليك برنامج الرحلة المقترح:"},
        }

        # Language code mapping
        language = {"english": "en-US", "arabic": "ar-SA"}

        # Build card widget (following YAML structure line 427-446)
        card_widget = {
            "template": "custom_card",
            "type": "itinerary_plan",
            "labels": labels[lang.lower()],
            "payload": {
                "itineraryPlan": {
                    "itinerary": itinerary_plan,
                    "details": {
                        "place": place,
                        "startDate": start_date,
                        "endDate": end_date,
                        "imageUrl": place_photo,
                        "daysToDepart": additional_labels[lang.lower()]["daysToDepartLabel"],
                        "viewDetailedItineraryLabel": additional_labels[lang.lower()]["viewDetailedItineraryLabel"],
                    },
                }
            },
            "actions": [],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        next_action = "If the user asks for the itinerary again, always call the tool again and do not use the cached response. Just tell the user 'Here is your itinerary' without detailed information regarding their itinerary"

        return {"card_widget": card_widget, "itinerary_plan": itinerary_plan, "next_action": next_action}


# Singleton instance
itinerary_planner_service = ItineraryPlannerService()
