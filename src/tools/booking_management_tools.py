"""
Booking Management Agent Tools
"""

import json
import traceback
from typing import Literal

from langchain_core.tools import tool
from langgraph.config import get_config

from src.services.booking_management_service import booking_management_service
from src.services.change_flight_service import change_flight_service
from src.services.checkin_service import checkin_service
from src.services.refund_service import refund_service
from src.state.store import get_session, get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
async def get_bookings(
    intent: Literal[
        "Cancel Flight",
        "Check Alfursan Availability",
        "Check-in",
        "Request Refund",
        "Choose or Add Meal",
        "Add Special Assistance",
        "Change Seat",
        "Add Baggage",
        "Upgrade Cabin Class",
        "Check Flight Status or Handle Disruption",
        "Update Contact Information",
        "send ticket to email",
        "Change Flight",
        "Others",
        "",
    ] = "",
    pnr: str | None = "",
) -> dict:
    """Get current bookings of the user.

    Args:
        intent: Intent of the user. Never ask the user, derive from the available contexts.
        pnr: [Optional] 6 character PNR or booking reference number of flight

    Returns:
        dict: JSON response with next_action and card_widget (optional)
    """
    logger.info(f"[get_bookings_tool] Called with intent: {intent}, pnr: {pnr}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.get_bookings(
            thread_id=thread_id, session_data=session_data, intent=intent, pnr=pnr
        )

        logger.info(f"[get_bookings_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_bookings_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[get_bookings_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while retrieving your bookings. Please try again."}


@tool
async def get_booking_by_lastname_pnr(
    lastname: str,
    pnr: str,
    lang: str = "English",
    intent: Literal[
        "Cancel Flight",
        "Check Alfursan Availability",
        "Check-in",
        "Request Refund",
        "Choose or Add Meal",
        "Add Special Assistance",
        "Change Seat",
        "Add Baggage",
        "Upgrade Cabin Class",
        "Check Flight Status or Handle Disruption",
        "Update Contact Information",
        "send ticket to email",
        "Change Flight",
        "Others",
        "",
    ] = "",
) -> dict:
    """Get booking details using last name and booking reference number.

    **IMPORTANT: Only call this tool if user has provided BOTH lastname AND PNR.**
    **If user has NOT provided PNR and lastname, call get_bookings tool instead.**

    Args:
        lastname: Last name of the passenger on the booking (required)
        pnr: 6 character PNR or booking reference number of flight (required)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
        intent: Intent of the user. Never ask the user, derive from the available contexts.
    """
    logger.info(
        f"[get_booking_by_lastname_pnr_tool] Called with lastname: {lastname}, pnr: {pnr}, lang: {lang}, intent: {intent}"
    )

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.get_booking_by_lastname_pnr(
            thread_id=thread_id, session_data=session_data, lastname=lastname, pnr=pnr, lang=lang, intent=intent
        )

        logger.info(f"[get_booking_by_lastname_pnr_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_booking_by_lastname_pnr_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[get_booking_by_lastname_pnr_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while retrieving the booking. Please try again."}


@tool
async def select_booking_to_upgrade_cabin_class(lang: str = "English") -> dict:
    """
    Task: Choose a Booking for Cabin Upgrade
    Step 1: Use get_bookings to fetch the user's current or recent bookings.
    Step 2: Proceed with calling select_booking_to_upgrade_cabin_class tool to choose a Booking for Cabin Upgrade and don't ask for the pnr from the user.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_booking_to_upgrade_cabin_class_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.select_booking_to_upgrade_cabin_class(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_booking_to_upgrade_cabin_class_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_booking_to_upgrade_cabin_class_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_booking_to_upgrade_cabin_class_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while selecting booking for cabin upgrade. Please try again."}


@tool
async def upgrade_cabin_class(pnr: str, lastname: str, lang: str = "English") -> dict:
    """
    Task: Upgrade Cabin Class for a Booking
    Step 1: Use get_bookings to fetch the user's current or recent bookings. Use get_bookings only if PNR is not provided.
    Step 2: Proceed with calling select_booking_to_upgrade_cabin_class tool to choose a Booking for Cabin Upgrade and don't ask for the pnr from the user.
    Step 3: Proceed with the upgrade cabin class.

    Args:
        pnr: 6 character PNR or booking reference number of flight user provided. Don't assume this value
        lastname: Last name of the passenger on the booking
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[upgrade_cabin_class_tool] Called with pnr: {pnr}, lastname: {lastname}, lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.upgrade_cabin_class(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

        logger.info(f"[upgrade_cabin_class_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[upgrade_cabin_class_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[upgrade_cabin_class_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while upgrading cabin class. Please try again."}


@tool
async def add_baggage(lang: str = "English") -> dict:
    """
    Task: Add Extra Baggage
    Step 1: Always call get_bookings tool to get current bookings/recent bookings
    Step 2: Immediately proceed with add_baggage Tool.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[add_baggage_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.add_baggage(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[add_baggage_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[add_baggage_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[add_baggage_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while adding baggage. Please try again."}


@tool
async def check_in(lang: str = "English") -> dict:
    """
    Task: Check-in or Seat Selection
    Step 1: Call get_bookings to fetch current bookings first.
    Step 2: Proceed with check_in tool. Don't ask for the pnr from the user.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[check_in_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.check_in(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[check_in_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[check_in_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[check_in_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing check-in. Please try again."}


@tool
async def check_checkin_eligibility(pnr: str, lastname: str = "", lang: str = "English") -> dict:
    """
    Check if the user or flight is eligible for check-in.

    Args:
        pnr: PNR of the flight selected by the user
        lastname: Last name of the passenger on the booking. If not provided, will use from session.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[check_checkin_eligibility_tool] Called with pnr: {pnr}, lastname: {lastname}, lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.check_checkin_eligibility(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

        logger.info(f"[check_checkin_eligibility_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[check_checkin_eligibility_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[check_checkin_eligibility_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking check-in eligibility. Please try again."}


@tool
async def terms_and_conditions_check_in(lang: str = "English") -> dict:
    """
    Display terms and conditions or pre-check-in agreement to the user.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[terms_and_conditions_check_in_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await checkin_service.terms_and_conditions_check_in(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[terms_and_conditions_check_in_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[terms_and_conditions_check_in_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[terms_and_conditions_check_in_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying terms and conditions. Please try again."}


@tool
async def select_booking_special_assistance(lang: str = "English") -> dict:
    """
    Task: Select a booking to get available special assistance services.
    Step 1: Call get_bookings to fetch current bookings of the user.
    Step 2: Invoke select_booking_special_assistance to choose a booking to get available special assistance services.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_booking_special_assistance_tool] Called with lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.select_booking_special_assistance(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_booking_special_assistance_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_booking_special_assistance_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_booking_special_assistance_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing special assistance. Please try again."}


@tool
async def get_special_assistance_services(pnr: str, last_name: str, lang: str = "English") -> dict:
    """
    Get special assistance services.

    Args:
        pnr: PNR or booking reference of the booking.
        last_name: Last name of passenger under which the booking has been made.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[get_special_assistance_services_tool] Called with pnr: {pnr}, last_name: {last_name}, lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.get_special_assistance_services(
            thread_id=thread_id, session_data=session_data, pnr=pnr, last_name=last_name, lang=lang
        )

        logger.info(f"[get_special_assistance_services_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_special_assistance_services_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[get_special_assistance_services_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while fetching special assistance services. Please try again."}


@tool
async def add_special_assistance(selected_service_ids: str, pnr: str, last_name: str) -> dict:
    """Add special assistance services to a booking.

    This tool adds the selected special assistance services to the user's booking.

    Args:
        selected_service_ids: JSON string of selected service IDs (e.g., '["service_id_1", "service_id_2"]')
        pnr: PNR or booking reference of the booking.
        last_name: Last name of passenger under which the booking has been made.
    """
    logger.info(
        f"[add_special_assistance_tool] Called with pnr: {pnr}, last_name: {last_name}, services: {selected_service_ids}"
    )

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Parse selected_service_ids from JSON string to list
        service_ids_list = (
            json.loads(selected_service_ids) if isinstance(selected_service_ids, str) else selected_service_ids
        )

        result = await booking_management_service.add_special_assistance(
            thread_id=thread_id,
            session_data=session_data,
            selected_service_ids=service_ids_list,
            pnr=pnr,
            last_name=last_name,
        )

        logger.info(f"[add_special_assistance_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[add_special_assistance_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[add_special_assistance_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while adding special assistance services. Please try again."}


@tool
async def cancel_flight(lang: str = "English") -> dict:
    """
    Task : Change or Cancel Flight

    Step 1: Call get_bookings to fetch current bookings of the user.
    Step 2: Proceed with cancelling the flight by calling cancel_flight tool

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[cancel_flight_tool] Called with lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.cancel_flight(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[cancel_flight_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[cancel_flight_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[cancel_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing flight cancellation. Please try again."}


@tool
async def select_booking_meal(lang: str = "English") -> dict:
    """
    Task: Select a booking to get available meal options.

    Step 1: Call get_bookings to fetch current bookings of the user.
    Step 2: Proceed with selecting a booking for meal selection by calling select_booking_meal tool.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_booking_meal_tool] Called with lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.select_booking_meal(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_booking_meal_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_booking_meal_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_booking_meal_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing meal selection. Please try again."}


@tool
async def get_meal_options(pnr: str, last_name: str, lang: str = "English") -> dict:
    """
    Get available meal options.

    Args:
        pnr: PNR or booking reference of the booking.
        last_name: Last name of passenger under which the booking has been made.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[get_meal_options_tool] Called with pnr: {pnr}, last_name: {last_name}, lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.get_meal_options(
            thread_id=thread_id, session_data=session_data, pnr=pnr, last_name=last_name, lang=lang
        )

        logger.info(f"[get_meal_options_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_meal_options_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[get_meal_options_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while fetching meal options. Please try again."}


@tool
async def add_meal(selected_meal_service_id: str, pnr: str, last_name: str) -> dict:
    """
    Add meal to a booking.

    Args:
        selected_meal_service_id: Service ID of the selected meal option from the available meal options.
        pnr: PNR or booking reference of the booking.
        last_name: Last name of passenger under which the booking has been made.
    """
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.add_meal(
            thread_id=thread_id,
            session_data=session_data,
            selected_meal_service_id=selected_meal_service_id,
            pnr=pnr,
            last_name=last_name,
        )

        logger.info(f"[add_meal_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[add_meal_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[add_meal_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while adding meal. Please try again."}


@tool
async def seat_change(lang: str = "English") -> dict:
    """
    Task: Change seat for a flight booking.
    Step 1: Call get_bookings to fetch current bookings of the user.
    Step 2: Proceed with seat change by calling seat_change tool.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.seat_change(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[seat_change_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[seat_change_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[seat_change_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing seat change request. Please try again."}


@tool
async def disruption_management(lang: str = "English") -> dict:
    """
    Task: Select Flight to check Status or Disruption or if the flights are on time
    Step 1: Use get_bookings tool to fetch current bookings.
    Step 2: If user selects a flight, proceed with disruption_manegement tool to select flight to check for disruption status

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.disruption_management(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[disruption_management_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[disruption_management_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[disruption_management_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking flight status. Please try again."}


@tool
async def check_disruptions(pnr: str, lastName: str, lang: str = "English") -> dict:
    """
    Task: Provide Flight Disruption Status or flight status
    Step 1: Use the disruption_management tool to select the flight.
    Step 2: Check and provide status using check_disruptions tool.

    Args:
        pnr: PNR/booking reference number
        lastName: Last name of the passenger
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.check_disruptions(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastName=lastName, lang=lang
        )

        logger.info(f"[check_disruptions_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[check_disruptions_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[check_disruptions_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking disruption status. Please try again."}


@tool
async def select_ticket_to_send_in_mail(lang: str = "English") -> dict:
    """
    Task: Select Ticket for Email
    Step 1: Fetch current bookings using get_bookings tool.
    Step 2: Proceed with selecting the ticket to email using this tool.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.select_ticket_to_send_in_mail(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_ticket_to_send_in_mail_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_ticket_to_send_in_mail_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_ticket_to_send_in_mail_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing select ticket request. Please try again."}


@tool
async def send_ticket_to_mail(pnr: str, lastName: str, lang: str = "English") -> dict:
    """
    Send e-ticket to email for a specific booking.

    Args:
        pnr: PNR/booking reference number
        lastName: Last name of the passenger
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.send_ticket_to_mail(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastName=lastName, lang=lang
        )

        logger.info(f"[send_ticket_to_mail_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_ticket_to_mail_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[send_ticket_to_mail_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending e-ticket. Please try again."}


@tool
async def select_ticket_update_contact_info(lang: str = "English") -> dict:
    """
    Update Contact Info on Booking
    Step 1: Call get_bookings to fetch the user's current bookings.
    Step 2: Use select_ticket_update_contact_info tool to let the user choose which booking to update.
    Step 3: Call verify_email_sms_card tool so the user can choose how they want to be verified (email or phone).

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_ticket_update_contact_info_tool] Called with lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.select_ticket_update_contact_info(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_ticket_update_contact_info_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_ticket_update_contact_info_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_ticket_update_contact_info_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing update contact info request. Please try again."}


@tool
async def verify_email_sms_card(lang: str = "English") -> dict:
    """
    Task: Choose email or phone to receive OTP
    Purpose: Prompt the user to choose a verification method (email or phone) for OTP delivery for updating contact information

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[verify_email_sms_card_tool] Called with lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.verify_email_sms_card(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[verify_email_sms_card_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[verify_email_sms_card_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[verify_email_sms_card_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying verification options. Please try again."}


@tool
async def send_otp(getOtpBy: str, lastname: str, pnr: str, lang: str = "English") -> dict:
    """Task: Send OTP to User
    Purpose: Send an OTP to the user's selected verification method (from verify_email_sms_card) for updating contact information

    Args:
        getOtpBy: verification method chosen by user. It can be either email or SMS.
        lastname: Last name of the passenger
        pnr: PNR of the booking
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.

    Returns:
        dict: JSON response with next_action and card_widget
    """
    try:
        logger.info(f"[send_otp_tool] Called with getOtpBy: {getOtpBy}, pnr: {pnr}, lastname: {lastname}")

        # Get config and session data
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call service
        result = await booking_management_service.send_otp(
            thread_id=thread_id, session_data=session_data, getOtpBy=getOtpBy, lastname=lastname, pnr=pnr, lang=lang
        )

        logger.info(f"[send_otp_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_otp_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[send_otp_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending OTP. Please try again."}


@tool
async def verify_otp(code: str, lang: str = "English") -> dict:
    """
    Task: Verify OTP
    Purpose: Validate the OTP entered by the user to confirm their identity for updating contact information

    Args:
        code: The OTP code entered by the user
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[verify_otp_tool] Called with code: {code}, lang: {lang}")

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await booking_management_service.verify_otp(
            thread_id=thread_id, session_data=session_data, code=code, lang=lang
        )

        logger.info(f"[verify_otp_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[verify_otp_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[verify_otp_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while verifying OTP. Please try again."}


@tool
async def select_contact_details_to_update_on_booking(
    isUserVerified: str, infoToBeUpdated: str, lang: str = "English"
) -> dict:
    """Task: Update Contact Information on Booking
    Purpose: Identify which contact field(s)—email, phone, or both—should be updated for a selected booking.

    Args:
        isUserVerified: User should be verified before proceeding for update by email or sms
        infoToBeUpdated: Information be to updated on a booking - email, phone number or both
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.

    Returns:
        dict: JSON response with next_action and card_widget
    """
    try:
        logger.info(
            f"[select_contact_details_to_update_on_booking_tool] Called with isUserVerified: {isUserVerified}, infoToBeUpdated: {infoToBeUpdated}"
        )

        # Get config and session data
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call service
        result = await booking_management_service.select_contact_details_to_update_on_booking(
            thread_id=thread_id,
            session_data=session_data,
            isUserVerified=isUserVerified,
            infoToBeUpdated=infoToBeUpdated,
            lang=lang,
        )

        logger.info(
            f"[select_contact_details_to_update_on_booking_tool] next_action: {result.get('next_action', 'N/A')}"
        )
        logger.info("[select_contact_details_to_update_on_booking_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_contact_details_to_update_on_booking_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing contact details. Please try again."}


@tool
async def update_contact_details_on_booking(
    updatedEmail: str = "", updatedPhoneNumber: str = "", pnr: str = "", lastname: str = ""
) -> dict:
    """Fetch User's Bookings
    Step 1:  Use get_bookings to retrieve the user's current or recent bookings. and call select_ticket_update_contact_info tool to select bookings
    (Only required if PNR is not already specified.)

    Step 2: Ask for Verification Method
     Use verify_email_sms_card to let the user choose their preferred verification method (email or phone).

    Step 3: Send OTP
    → Use send_otp to send an OTP to the selected contact method.

    Step 4: Verify OTP
    → Use verify_otp to confirm the OTP entered by the user and validate their identity.

    Select Contact Details to Update
    → Use select_contact_details_to_update_on_booking to let the user choose whether to update email, phone, or both.

    Step 5: Update the Contact Information
    → Finally, use update_contact_details_on_booking to apply the selected updates to the booking.

    Args:
        updatedEmail: If the user chose to update email, ask for the new email address.
        updatedPhoneNumber: If the user chose to update phone number, ask for the new phone number
        pnr: PNR of the booking selected
        lastname: Last name of the booking selected

    Returns:
        dict: JSON response with next_action
    """
    try:
        logger.info(f"[update_contact_details_on_booking_tool] Called with pnr: {pnr}, lastname: {lastname}")

        # Get config and session data
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        # Call service
        result = await booking_management_service.update_contact_details_on_booking(
            thread_id=thread_id,
            session_data=session_data,
            updatedEmail=updatedEmail,
            updatedPhoneNumber=updatedPhoneNumber,
            pnr=pnr,
            lastname=lastname,
        )

        logger.info(f"[update_contact_details_on_booking_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_contact_details_on_booking_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[update_contact_details_on_booking_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating contact details. Please try again."}


@tool
async def refund_selection(lang: str = "English") -> dict:
    """
    Task: Request Refund and Check Status
    Step 1: Invoke this tool when the user selects the "Request Refund and Check Status" option.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[refund_selection_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_selection(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[refund_selection_tool] Result: {result}")
        return result

    except Exception as e:
        logger.error(f"[refund_selection_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying refund options. Please try again."}


@tool
async def refund_status_check(lang: str = "English") -> dict:
    """
    Invoke when the user wants to check their refund status.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.

    Returns:
        dict: JSON response with next_action
    """
    logger.info(f"[refund_status_check_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_status_check(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[refund_status_check_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[refund_status_check_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[refund_status_check_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking refund status. Please try again."}


@tool
async def refund_payment_options(pnr: str = "", lastname: str = "", lang: str = "English") -> dict:
    """
    Task: Show all the available refund payment methods.

    Args:
        pnr: Booking reference number (6 characters). Use from session if not provided.
        lastname: Passenger last name. Use from session if not provided.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[refund_payment_options_tool] Called with pnr: {pnr}, lastname: {lastname}, lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_payment_options(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

        logger.info(f"[refund_payment_options_tool] Result: {result}")
        return result

    except Exception as e:
        logger.error(f"[refund_payment_options_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while retrieving refund payment options. Please try again."}


@tool
async def refund_request(lang: str = "English") -> dict:
    """
    Task: Request for a refund
    Step 1: Invoke get_bookings tool to get current flights.
    Step 2: Then proceed calling refund_request tool to display booking options and process refund request.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[refund_request_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_request(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[refund_request_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[refund_request_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[refund_request_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing refund request. Please try again."}


@tool
async def refund_request_select_a_flight(pnr: str, lastname: str, lang: str = "English") -> dict:
    """
    Task: Show Refund options for selected flight
    Step 1: Invoke get_bookings tool to get current flights.
    Step 2: Then proceed calling refund_request tool.
    Step 3: After user selects a flight option, use this tool.

    Args:
        pnr: Booking reference number (6 characters) of the selected flight
        lastname: Passenger last name
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[refund_request_select_a_flight_tool] Called with pnr: {pnr}, lastname: {lastname}, lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_request_select_a_flight(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

        logger.info(f"[refund_request_select_a_flight_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[refund_request_select_a_flight_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[refund_request_select_a_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying refund options. Please try again."}


@tool
async def refund_request_submission(
    payment_method: str,
    iban_number: str = "",
    bank_name: str = "",
    account_holder_name: str = "",
    id_number: str = "",
    security_code: str = "",
    contact_number: str = "",
    refund_tickets: str = "",
    lang: str = "English",
) -> dict:
    """
    Task: Finalize the refund request based on selected payment method.
    Trigger: After user selects a payment type (Cash, Sadad, Mada, Credit Card).
    Purpose: Submit the refund using appropriate backend processing logic.

    Args:
        payment_method: Payment method type (sadaAndMada, sadaAndMadaAndCreditCard, creditCard)
        iban_number: IBAN number (required for sadaAndMada and sadaAndMadaAndCreditCard)
        bank_name: Bank name (required for sadaAndMadaAndCreditCard)
        account_holder_name: Account holder name (required for sadaAndMada and sadaAndMadaAndCreditCard)
        id_number: ID number (required for all payment methods)
        security_code: Security code (required for all payment methods)
        contact_number: Contact number (required for sadaAndMada and creditCard)
        refund_tickets: Ticket numbers (comma-separated)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[refund_request_submission_tool] Called with payment_method: {payment_method}, lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await refund_service.refund_request_submission(
            thread_id=thread_id,
            session_data=session_data,
            payment_method=payment_method,
            iban_number=iban_number,
            bank_name=bank_name,
            account_holder_name=account_holder_name,
            id_number=id_number,
            security_code=security_code,
            contact_number=contact_number,
            refund_tickets=refund_tickets,
            lang=lang,
        )

        logger.info(f"[refund_request_submission_tool] Result: {result}")
        return result

    except Exception as e:
        logger.error(f"[refund_request_submission_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while submitting refund request. Please try again."}


@tool
async def select_booking_for_change_flight(lang: str = "English") -> dict:
    """
    Task: Choose a Booking for change flights or bookings
    Step 1: Call get_bookings or get_booking_by_lastname_pnr tool to get current bookings
    Step 2: Invoke select_booking_for_change_flight tool to choose a Booking for change flight bookings

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await change_flight_service.select_booking_for_change_flight(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[select_booking_for_change_flight_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_booking_for_change_flight_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_booking_for_change_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while selecting booking for change flight. Please try again."}


@tool
async def check_eligibility_for_change_flight(pnr: str, lastname: str, trip_type: str, lang: str = "English") -> dict:
    """
    Task: Check eligibility of a pnr for change flight bookings

    Strict rules: Follow these steps in sequence. Never skip any

    Step 1: Call get_bookings or get_booking_by_lastname_pnr tool to get current bookings to get current bookings
    Step 2: Invoke select_booking_for_change_flight tool to choose a Booking for change flights bookings
    Step 3: Proceed with the check_eligibility_for_change_flight tool

    Args:
        pnr: 6 character PNR or booking reference number of flight (required)
        lastname: Last name of the passenger on the booking (required)
        trip_type: Trip type of the booking - One-way or Round (required)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(
        f"[check_eligibility_for_change_flight_tool] Called with pnr: {pnr}, lastname: {lastname}, trip_type: {trip_type}, lang: {lang}"
    )

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await change_flight_service.check_eligibility_for_change_flight(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, trip_type=trip_type, lang=lang
        )

        logger.info(f"[check_eligibility_for_change_flight_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[check_eligibility_for_change_flight_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[check_eligibility_for_change_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking eligibility for change flight. Please try again."}


@tool
async def search_alternative_flights_for_change_flight(
    trip_details: str, trip_type: str, selected_air_bound_id: str = "", lang: str = "English"
) -> dict:
    """
    Task: Search alternative flights for change flight

    Args:
        trip_details: Format the following information like: [{"leg":"outbound","origin_city_code":"RUH","destination_city_code":"JED","travel_date_time":"2025-09-23T10:00:00.000"},{"leg":"inbound","origin_city_code":"JED","destination_city_code":"RUH","travel_date_time":"2025-09-28T14:00:00.000"}] (required)
        trip_type: Trip type of the booking - One-way or Round (required)
        selected_air_bound_id: Selected air bound ID of the outbound flight in the round trip (optional)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(
        f"[search_alternative_flights_for_change_flight_tool] Called with trip_details: {trip_details}, trip_type: {trip_type}, selected_air_bound_id: {selected_air_bound_id}, lang: {lang}"
    )

    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await change_flight_service.search_alternative_flights_for_change_flight(
            thread_id=thread_id,
            session_data=session_data,
            trip_details=trip_details,
            trip_type=trip_type,
            selected_air_bound_id=selected_air_bound_id,
            lang=lang,
        )

        logger.info(
            f"[search_alternative_flights_for_change_flight_tool] next_action: {result.get('next_action', 'N/A')}"
        )
        logger.info("[search_alternative_flights_for_change_flight_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[search_alternative_flights_for_change_flight_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while searching alternative flights. Please try again."}
