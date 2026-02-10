"""
Booking Agent Tools - Flight search and booking tools
"""

import traceback
from typing import Literal

from langchain_core.tools import tool
from langgraph.config import get_config

from src.services.booking_service import add_to_cart as add_to_cart_service
from src.services.booking_service import (
    get_fare_options_service,
    get_passenger_details_and_cabin_class_service,
    get_travel_details_service,
)
from src.services.booking_service import manage_booking as manage_booking_service
from src.services.booking_service import reserve_flight as reserve_flight_service
from src.services.search_flight_service import search_flight_service
from src.services.weather_service import weather_service
from src.state.store import get_session, get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
async def get_passenger_details_and_cabin_class(
    user_only_traveling: Literal["true", "false"],
    cabin_class_mentioned: Literal["true", "false"],
    travel_class: Literal["GUEST", "BUSINESS", "FIRST", ""] = "",
    lang: str | None = "English",
) -> dict:
    """STEP 1: Fetch passenger details and cabin class for booking/searching a flight.

    Args:
        user_only_traveling: Set to "true" if user specifically mentioned they are the SOLE traveler
                           (e.g., "book a flight for ME", "I am traveling alone").
                           Defaults to "false" otherwise.

        cabin_class_mentioned: Set to "true" if user mentioned a cabin class (Guest/Economy, Business, or First).
                              Defaults to "false" if not mentioned.

        travel_class: The cabin class mentioned by user. Only populate if cabin_class_mentioned is "true".
                     Options: "GUEST" (Economy), "BUSINESS", or "FIRST".
                     Leave empty ("") if cabin_class_mentioned is "false".

        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.

    Returns:
        dict: JSON response with next_action and card_widget
    """
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        if not thread_id:
            return {"next_action": "Error: No session found. Please start a new conversation."}

        logger.info(
            f"Getting passenger details for thread {thread_id} | user_only_traveling={user_only_traveling} | cabin_class_mentioned={cabin_class_mentioned} | travel_class={travel_class} | lang={lang}"
        )

        # Get session data from store
        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call service layer
        result = await get_passenger_details_and_cabin_class_service(
            thread_id=thread_id,
            session_data=session_data,
            user_only_traveling=user_only_traveling,
            cabin_class_mentioned=cabin_class_mentioned,
            travel_class=travel_class,
            language=lang,
        )

        logger.info(f"[get_passenger_details_and_cabin_class] Next action: {result['next_action']}")
        return result

    except Exception as e:
        logger.error(f"Error in get_passenger_details_and_cabin_class: {e}")
        traceback.print_exc()
        return {"next_action": f"Sorry, an error occurred while processing your request: {str(e)}"}


@tool
async def get_travel_details() -> dict:
    """STEP 1.5: Get remaining travel details from user after they have selected passengers and cabin class.

    This tool provides detailed instructions on what information to collect from the user step by step.
    Call this tool immediately after user confirms passenger and cabin class selection.

    Returns:
        dict: JSON response with next_action containing step-by-step instructions for collecting travel details
    """
    try:
        logger.info("[get_travel_details_tool] Called")
        result = await get_travel_details_service()
        return {"next_action": result}

    except Exception as e:
        logger.error(f"[get_travel_details_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "next_action": "Please provide travel details: trip type, origin city, destination city, and departure date."
        }


@tool
async def search_flights(
    passenger_details: str,
    cabin_class: Literal["GUEST", "BUSINESS", "FIRST"],
    trip_type: Literal["One-way", "Round trip", "Multi-city", ""] = "",
    lang: str | None = "English",
    non_stop: str | None = "No",
    selected_air_bound_id: str | None = "",
    travel_plans: str | None = "",
) -> dict:
    """STEP 2: Search for available flights after completing STEP 1 and STEP 1.5.

    Args:
        passenger_details: List of passengers with their first name (firstName), last name (lastName) for each of the passenger in a JSON serialized form. Fetch the passenger details for the user and ask the user to select the passengers so that you can derive first name and last name.

        cabin_class: Cabin class - can either be GUEST, BUSINESS or FIRST. Fetch the cabin classes for the user and ask the user to pick one so that you can derive the cabin class.

        lang: Language used by the user. It can only be either English or Arabic.

        trip_type: Trip type - One-way, Round trip, or Multi-city. DO NOT assume trip type. If user hasn't specified, always ask them first.

        non_stop: Optional. Indicates whether the user wants only non-stop flights. Valid values are "Yes" or "No". Default is "No".

        selected_air_bound_id: Selected air bound ID of the outbound flight in the round trip. MANDATORY for round trip.

        travel_plans: Travel Plan Extraction Rules  Output: JSON list with origin_city_name (valid English city like Jeddah not jiddah or juda), destination_city_name (valid English city), departure_date (YYYY-MM-DDTHH:MM:SS.sss). ALWAYS CHECK IF CITY DETAILS PROVIDED ARE VALID CITIES OR NOT. **** Dates:  If missing, ask for it.  For round trips, ask for both outbound and return dates**** For multi-city trips, ask for dates of ALL the legs. Travel date should always be a valid future travel date.**** NEVER assume travel dates without asking the user****.  Round trips: Always add return trip as separate entry. Multi-city trips: Always add each leg as separate entry.  Cities:  Must be valid city names in English.  If missing → ask.  If in another language → translate to English.  If country given → ask for city.  If invalid/unrecognizable → ask to confirm or correct. ALWAYS a list of travel plans in JSON serialized form.
    """
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        if not thread_id:
            return {"next_action": "Error: No session found. Please start a new conversation."}

        logger.info(f"[search_flights] Searching flights for thread {thread_id}")

        # Validate trip_type - must not be empty
        if not trip_type or not trip_type.strip():
            return {
                "next_action": "Trip type is required. Please ask the user: 'What type of trip would you like? One-way, Round trip, or Multi-city?'"
            }

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the search flight service to handle the business logic
        response = await search_flight_service.search_flights(
            thread_id=thread_id,
            session_data=session_data,
            passenger_details=passenger_details,
            cabin_class=cabin_class,
            lang=lang,
            non_stop=non_stop,
            trip_type=trip_type,
            selected_air_bound_id=selected_air_bound_id,
            travel_plans=travel_plans,
        )

        # Log response details
        logger.info(f"\n{'=' * 80}\n[SEARCH FLIGHTS RESPONSE]\nNext Action: {response.get('next_action', 'N/A')}")
        if "flight_options" in response:
            logger.info(f"Flight Options Count: {len(response.get('flight_options', []))}")
        logger.info(f"{'=' * 80}\n")

        return response

    except Exception as e:
        logger.error(f"Error in search_flights tool: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "An unexpected error occurred while searching for flights. Please try again."}


@tool
async def get_fare_options(selected_flight_option: int, trip_type: str, lang: str = "English") -> dict:
    """Get fare options of a flight.

    Args:
        selected_flight_option: Selected flight option.
        trip_type: A trip can be one-way, round trip, or multi-city. A one-way trip has a single leg from City A to City B. A round trip has two legs where the final destination is the same as the starting city. A multi-city trip has exactly two legs, from City A to City B and then from City B to City C, with only one layover city allowed. Any trip with more than two legs is invalid.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    try:
        logger.info(
            f"[get_fare_options_tool] Called with selected_flight_option: {selected_flight_option}, trip_type: {trip_type}, lang: {lang}"
        )

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the service function to handle the business logic
        response = await get_fare_options_service(
            thread_id=thread_id,
            session_data=session_data,
            selected_flight_option=selected_flight_option,
            trip_type=trip_type,
            lang=lang,
        )

        logger.info(f"[get_fare_options_tool] Next action: {response['next_action']}")
        logger.info("[get_fare_options_tool] Service completed successfully")
        return response

    except Exception as e:
        logger.error(f"[get_fare_options_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while fetching fare options. Please try again."}


@tool
async def add_to_cart(airBoundId: str, tripType: str) -> dict:
    """Add a flight to the cart.

    Args:
        airBoundId: AirBound ID of the selected flight.
        tripType: Trip type - one-way, round trip, or multi-city.
    """
    try:
        logger.info(f"[add_to_cart_tool] Called with airBoundId: {airBoundId}, tripType: {tripType}")

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the service function to handle the business logic
        response = await add_to_cart_service(
            thread_id=thread_id, session_data=session_data, airBoundId=airBoundId, tripType=tripType
        )

        logger.info(f"[add_to_cart_tool] Next action: {response}")
        return response

    except Exception as e:
        logger.error(f"[add_to_cart_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "next_action": "❌ An error occurred while adding flight to cart. Please try again.",
            "tripType": tripType,
            "airBoundId": airBoundId,
        }


@tool
async def reserve_flight(lang: str = "English") -> dict:
    """Reserve the flight selected by the user.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    try:
        logger.info(f"[reserve_flight_tool] Called with lang: {lang}")

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the service function to handle the business logic
        response = await reserve_flight_service(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[reserve_flight_tool] Next action: {response['next_action']}")
        logger.info("[reserve_flight_tool] Reservation completed")
        return response

    except Exception as e:
        logger.error(f"[reserve_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while reserving the flight. Please try again."}


@tool
async def get_weather_information(city_name: str, date_to_check: str) -> dict:
    """Get weather information for a specific city and date.

    Invoke when user wants to know weather information of certain cities.

    Args:
        city_name: Name of the city to get weather information for (e.g., "Jeddah", "Riyadh", "Dubai", "London")
        date_to_check: Date to check weather for (e.g., "2024-01-15", "tomorrow", "next week")

    Returns:
        dict: JSON response with weather_information and next_action
    """
    try:
        logger.info(
            f"[get_weather_information_tool] Called with city_name: {city_name}, date_to_check: {date_to_check}"
        )

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the service function to handle the business logic
        response = await weather_service.get_weather_info(
            thread_id=thread_id, session_data=session_data, city_name=city_name, date_to_check=date_to_check
        )

        logger.info("[get_weather_information_tool] Weather information retrieved successfully")
        return response

    except Exception as e:
        logger.error(f"[get_weather_information_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "weather_information": "{}",
            "next_action": "❌ An error occurred while retrieving weather information. Please try again.",
        }


@tool
async def manage_booking(lastname: str, pnr: str, lang: str = "English") -> dict:
    """Manage a Booking. Invoke ONLY when user wants to manage their booking after payment is completed.

    This tool displays booking details with options to manage the booking. After the user completes
    payment and booking is confirmed, call this tool to show the booking summary with manage booking options.

    Args:
        lastname: Last name of the passenger (as entered during booking)
        pnr: Booking reference number (PNR/Confirmation code)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.

    Returns:
        dict: JSON response with card_widget showing booking details and next_action for handoff
    """
    try:
        logger.info(f"[manage_booking_tool] Called with PNR: {pnr}, lastname: {lastname}, lang: {lang}")

        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        if not thread_id:
            return {"next_action": "Error: No session found. Please start a new conversation."}

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call the manage booking service
        result = await manage_booking_service(
            thread_id=thread_id, session_data=session_data, lastname=lastname, pnr=pnr, lang=lang
        )

        logger.info("[manage_booking_tool] Booking details retrieved successfully")
        return result

    except Exception as e:
        logger.error(f"[manage_booking_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "An unexpected error occurred while fetching booking details. Please try again."}
