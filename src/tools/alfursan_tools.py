"""
Alfursan Agent Tools - Tools for managing Alfursan profile information
"""

import traceback
from typing import Literal

from langchain_core.tools import tool
from langgraph.config import get_config

from src.services.alfursan_booking_service import alfursan_booking_service
from src.services.alfursan_service import alfursan_service
from src.services.booking_management_service import booking_management_service
from src.services.itinerary_planner_service import itinerary_planner_service
from src.services.select_government_services_service import select_government_services_service
from src.state.store import get_session, get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
async def alfursan_fields_to_update(
    field_to_update: Literal["Name", "Passport_number", "Email", "Phone_number", "DOB", "Nationality", None]
    | None = None,
    lang: str = "English",
) -> dict:
    """
    Step 1 of Alfursan profile update: Initiate Profile Update
    Function: Display all editable fields if user has not mentioned the field already.
    Invocation: Triggered when the user explicitly requests a profile change without mentioning the field to update. If already mentioned move to step 2
    
    Args:
        field_to_update: alfursan profile fields that can be updated like name, passport number, email, phone number, DOB, nationality
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[alfursan_fields_to_update_tool] Called with field_to_update: {field_to_update}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.alfursan_fields_to_update(
            thread_id=thread_id, session_data=session_data, field_to_update=field_to_update, lang=lang
        )
        
        logger.info(f"[alfursan_fields_to_update_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[alfursan_fields_to_update_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[alfursan_fields_to_update_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing your request. Please try again."}


@tool
async def update_alfursan(
    field_to_update: Literal["Name", "Passport_number", "Email", "Phone_number", "DOB", "Nationality"],
    lang: str = "English",
) -> dict:
    """
    Step 2 of alfursan profile update: Collect New Field Value
    Purpose: Capture the new value for the selected field.
    Invocation: Use after field selection in Step 1, or immediately if the user already specified the field (e.g., name, email, nationality, DOB, phone).
    
    Args:
        field_to_update: Get all the fields available for editing in the Alfursan profile from Alfursan Fields to Update tool
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[update_alfursan_tool] Called with field_to_update: {field_to_update}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_alfursan(
            thread_id=thread_id, session_data=session_data, field_to_update=field_to_update, lang=lang
        )
        
        logger.info(f"[update_alfursan_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing your request. Please try again."}


@tool
async def update_alfursan_passport_number(passport_number: str, lang: str = "English") -> dict:
    """
    Task: Update Alfursan Passport number
    Purpose: Updates the passport number in the user's Alfursan profile.
    Invocation: Use only after the user enters the new passport number from update_alfursan tool.
    
    Args:
        passport_number: new passport number provided by the user
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[update_alfursan_passport_number_tool] Called with passport_number: {passport_number}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_passport_number(
            thread_id=thread_id, session_data=session_data, passport_number=passport_number, lang=lang
        )
        
        logger.info(f"[update_alfursan_passport_number_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_passport_number_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_passport_number_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating your passport number. Please try again."}


@tool
async def update_alfursan_date_of_birth(date_of_birth: str, lang: str = "English") -> dict:
    """
    Task: Update Alfursan Date of Birth
    Purpose: Updates the date of birth field in the user's Alfursan profile.
    Function: Applies the valid date of birth of the user
    Invocation: Use only after the user provides the valid DOB
    
    Args:
        date_of_birth: Valid date of birth provided by the user (format: YYYY-MM-DD)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[update_alfursan_date_of_birth_tool] Called with date_of_birth: {date_of_birth}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_date_of_birth(
            thread_id=thread_id, session_data=session_data, date_of_birth=date_of_birth, lang=lang
        )
        
        logger.info(f"[update_alfursan_date_of_birth_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_date_of_birth_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_date_of_birth_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating your date of birth. Please try again."}


@tool
async def update_alfursan_nationality(country_code: str, lang: str = "English") -> dict:
    """
    Task: Update Alfursan Nationality
    Purpose: Updates the nationality field in the user's Alfursan profile.
    Function: Applies the selected country code as the new nationality.
    Invocation: Use only after the user selects the desired country code from update_alfursan tool.
    
    Args:
        country_code: country code of the nationality user wants to update. Example America would be USA. India would be IN
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[update_alfursan_nationality_tool] Called with country_code: {country_code}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_nationality(
            thread_id=thread_id, session_data=session_data, country_code=country_code, lang=lang
        )
        
        logger.info(f"[update_alfursan_nationality_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_nationality_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_nationality_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating your nationality. Please try again."}


@tool
async def update_alfursan_phone_number(phone_number: str, otp: str, lang: str = "English") -> dict:
    """
    Task: Update Alfursan Phone Number and Verify OTP
    Purpose: Finalize the phone number update in the alfursan profile and also verifying the OTP given by user.
    Function: Apply the new phone number.
    Invocation: Use only after OTP is sent for alfursan phone number update.
    
    Args:
        phone_number: new phone number provided by user to update
        otp: OTP provided by user for verification
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(
        f"[update_alfursan_phone_number_tool] Called with phone_number: {phone_number}, otp: {otp}, lang: {lang}"
    )
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_phone_number_with_otp(
            thread_id=thread_id, session_data=session_data, phone_number=phone_number, otp=otp, lang=lang
        )

        logger.info(f"[update_alfursan_phone_number_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_phone_number_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_phone_number_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating your phone number. Please try again."}


@tool
async def update_alfursan_email(email: str, otp: str, lang: str = "English") -> dict:
    """
    Task: Update Alfursan Email and Verify OTP
    Purpose: Finalize the email update in the alfursan profile and also verifying the OTP given by user.
    Function: Apply the new email.
    Invocation: Use only after OTP is sent for alfursan email update.
    
    Args:
        email: new email provided by user to update
        otp: OTP provided by user for verification
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[update_alfursan_email_tool] Called with email: {email}, otp: {otp}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.update_email_with_otp(
            thread_id=thread_id, session_data=session_data, email=email, otp=otp, lang=lang
        )

        logger.info(f"[update_alfursan_email_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[update_alfursan_email_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[update_alfursan_email_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while updating your email. Please try again."}


@tool
async def send_email_otp(email: str, lang: str = "English") -> dict:
    """
    Task: Send Email OTP
    Purpose: Verify the new email address for alfursan profile update.
    Function: Send an OTP to the provided email.
    Invocation: Trigger after the user enters a new email address for alfursan profile update.
    
    Args:
        email: email address provided by user to update
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[send_email_otp_tool] Called with email: {email}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.send_email_otp(
            thread_id=thread_id, session_data=session_data, email=email, lang=lang
        )
        
        logger.info(f"[send_email_otp_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_email_otp_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[send_email_otp_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending OTP. Please try again."}


@tool
async def send_phone_otp(phone_number: str, lang: str = "English") -> dict:
    """
    Task: Send Phone OTP
    Purpose: Verify the new phone number for alfursan profile update.
    Function: Send an OTP to the provided phone number.
    Invocation: Trigger after the user enters a new phone number for alfursan profile update.
    
    Args:
        phone_number: phone number provided by user to update
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[send_phone_otp_tool] Called with phone_number: {phone_number}, lang: {lang}")
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.send_phone_otp(
            thread_id=thread_id, session_data=session_data, phone_number=phone_number, lang=lang
        )
        
        logger.info(f"[send_phone_otp_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_phone_otp_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[send_phone_otp_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending OTP. Please try again."}


@tool
async def hotel_recommendations(city_names: str, landmark: str | None = None, lang: str = "English") -> dict:
    """
    Recommend hotels in specified cities.
    
    Args:
        city_names: List of city names in JSON serialized form. City names are always a list of strings in JSON serialized form.
        landmark: Nearby landmark. Consider landmark only if one city name is mentioned. Landmark should not be any date.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    
    Returns:
        dict: JSON response with card_widget and hotel_list
    """
    logger.info(
        f"[hotel_recommendations_tool] Called with city_names: {city_names}, landmark: {landmark}, lang: {lang}"
    )
    
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.hotel_recommendations(
            thread_id=thread_id, session_data=session_data, city_names=city_names, landmark=landmark, lang=lang
        )

        logger.info(f"[hotel_recommendations_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[hotel_recommendations_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[hotel_recommendations_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"card_widget": {}, "hotel_list": []}


@tool
async def get_alfursan_id(lang: str = "English") -> dict:
    """
    Task: Provide Alfursan ID of the user
    Trigger: When user wants to know their Alfursan ID or needs it for any alfursan-related query.
    
    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[get_alfursan_id_tool] Called with lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.get_alfursan_id(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info(f"[get_alfursan_id_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_alfursan_id_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[get_alfursan_id_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while retrieving Alfursan ID. Please try again."}


@tool
async def send_otp_for_alfursan(phone_number: str, lang: str = "English") -> dict:
    """
    Task: Send OTP to retrieve Alfursan ID
    Trigger: After user enters phone number for getting their alfursan ID
    
    Args:
        phone_number: Phone number to send OTP to (required)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[send_otp_for_alfursan_tool] Called with phone_number: {phone_number}, lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.send_otp_for_alfursan(
            thread_id=thread_id, session_data=session_data, phone_number=phone_number, lang=lang
        )
        
        logger.info(f"[send_otp_for_alfursan_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_otp_for_alfursan_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[send_otp_for_alfursan_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending OTP for Alfursan ID. Please try again."}


@tool
async def get_phone_number_for_emd(lang: str = "English") -> dict:
    """
    Step 1: EMD ticket Enquiry - Collect phone number
    Trigger: When the user inquires about an EMD ticket, collect the phone number to fetch the tickets by invoking this flow.
    
    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[get_phone_number_for_emd_tool] Called with lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.get_phone_number_for_emd(
            thread_id=thread_id, session_data=session_data, lang=lang
        )
        
        logger.info(f"[get_phone_number_for_emd_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[get_phone_number_for_emd_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[get_phone_number_for_emd_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while processing your request. Please try again."}


@tool
async def send_otp_for_emd(phone_number: str, lang: str = "English") -> dict:
    """
    Task: Send OTP for EMD enquiry
    Step 1: Call get_phone_number_for_emd to collect phone number. 
    Step 2: Call send_otp_for_emd to send OTP to the phone number for EMD enquiry.
    
    Args:
        phone_number: Phone number provided by the user (with country code)
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[send_otp_for_emd_tool] Called with phone_number: {phone_number}, lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.send_otp_for_emd(
            thread_id=thread_id, session_data=session_data, phone_number=phone_number, lang=lang
        )
        
        logger.info(f"[send_otp_for_emd_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[send_otp_for_emd_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[send_otp_for_emd_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while sending OTP. Please try again."}


@tool
async def verify_phone_for_emd(otp: str, lang: str = "English") -> dict:
    """
    Step 3: Verify Phone for EMD Ticket Inquiry
    Task: Verify the OTP entered by the user.
    
    Args:
        otp: OTP code entered by the user
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[verify_phone_for_emd_tool] Called with otp: {otp}, lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.verify_phone_for_emd(
            thread_id=thread_id, session_data=session_data, otp=otp, lang=lang
        )
        
        logger.info(f"[verify_phone_for_emd_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[verify_phone_for_emd_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[verify_phone_for_emd_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while verifying OTP. Please try again."}


@tool
async def ticket_emd(phone_number: str, lang: str = "English") -> dict:
    """
    Step 4: Inquire about EMD after user verification
    Task: Fetch EMD ticket details securely post-verification.
    Trigger: After successful phone number OTP verification.
    
    Args:
        phone_number: Phone number to fetch EMD tickets for
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[ticket_emd_tool] Called with phone_number: {phone_number}, lang: {lang}")
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await alfursan_service.ticket_emd(
            thread_id=thread_id, session_data=session_data, phone_number=phone_number, lang=lang
        )
        
        logger.info(f"[ticket_emd_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[ticket_emd_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[ticket_emd_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while fetching EMD tickets. Please try again."}


@tool
async def plan_itinerary(place: str, start_date: str, end_date: str, lang: str = "English") -> dict:
    """
    Plan an itinerary for the user.
    
    Args:
        place: Name of the place for which the user wants itinerary for. Place can be either a city name or a country name.
        start_date: Start date of the itinerary in the format YYYY-MM-DD. Assume as tomorrow's date if the user does not specify start date explicitly but never ask. Get tomorrow's date using the time tool.
        end_date: End date of the itinerary in the format YYYY-MM-DD. If the user provides a duration (e.g., 'for 5 days'), this should be calculated from the start_date. If no end date or duration is given, assume a duration of 3 days from the current date.
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    
    Returns:
        dict: JSON response with card_widget, itinerary_plan, and next_action
    """
    
    try:
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")
        
        store = get_store()
        session_data = await get_session(store, thread_id)
        
        result = await itinerary_planner_service.plan_itinerary(
            thread_id=thread_id,
            session_data=session_data,
            place=place,
            start_date=start_date,
            end_date=end_date,
            lang=lang,
        )
        
        logger.info(f"[plan_itinerary_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[plan_itinerary_tool] Service completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[plan_itinerary_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "card_widget": {},
            "itinerary_plan": [],
            "next_action": "❌ An error occurred while planning itinerary. Please try again.",
        }


# ==============================================================================
# ALFURSAN BOOKING MANAGEMENT TOOLS
# ==============================================================================


@tool
async def get_bookings(intent: Literal["Check Alfursan Availability", ""] = "", pnr: str | None = "") -> dict:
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
    lastname: str, pnr: str, lang: str = "English", intent: Literal["Check Alfursan Availability", ""] = ""
) -> dict:
    """Get booking details using last name and booking reference number.

    **IMPORTANT: Only call this tool if user has provided BOTH lastname AND PNR.**
    **If user has NOT provided PNR and lastname, call get_bookings tool instead.**

    Args:
        lastname: Last name of the passenger on the booking
        pnr: 6 character PNR or booking reference number of flight
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
        intent: Intent of the user. Never ask the user, derive from the available contexts.

    Returns:
        dict: JSON response with next_action and card_widget (optional)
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
        return {"next_action": "❌ An error occurred while retrieving booking details. Please try again."}


@tool
async def check_if_alfursan_present(lang: str = "English") -> dict:
    """
    Task: Check for Alfursan or loyalty program associated in a booking.
    Step 1: Call get_booking_by_lastname_pnr tool to get the booking.
    Step 2: Use this tool to check if an Alfursan or any other loyalty program is already associated with the booking.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[check_if_alfursan_present_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await alfursan_booking_service.check_if_alfursan_present(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[check_if_alfursan_present_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[check_if_alfursan_present_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[check_if_alfursan_present_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while checking alfursan status. Please try again."}


@tool
async def present_alfursan_program_form(lang: str = "English") -> dict:
    """
    Call this tool to present alfursan program or loyalty program form after you have the booking details.

    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[present_alfursan_program_form_tool] Called with lang: {lang}")

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await alfursan_booking_service.present_alfursan_program_form(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

        logger.info(f"[present_alfursan_program_form_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[present_alfursan_program_form_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[present_alfursan_program_form_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while presenting alfursan program form. Please try again."}


@tool
async def add_alfursan_to_booking(
    alfursan_company_code: str,
    frequent_flyer_number: str,
    lastname: str,
    pnr: str,
    traveler_id: str,
    lang: str = "English",
) -> dict:
    """
    Task: Add Alfursan or loyalty program to booking.
    Step 1: Call get_booking_by_lastname_pnr tool to get the booking.
    Step 2: Call check_if_alfursan_present tool to check if Alfursan is already present.
    Step 3: Call this tool to add Alfursan or loyalty program to the booking.

    Args:
        alfursan_company_code: Alfursan company code (e.g., "SV" for Alfursan Miles, "AF" for Air France, etc.)
        frequent_flyer_number: Frequent flyer card number provided by the user
        lastname: Last name of the passenger on the booking
        pnr: 6 character PNR or booking reference number
        traveler_id: Traveler ID from the booking
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(
        f"[add_alfursan_to_booking_tool] Called with pnr: {pnr}, alfursan_company_code: {alfursan_company_code}, lang: {lang}"
    )

    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        store = get_store()
        session_data = await get_session(store, thread_id)

        result = await alfursan_booking_service.add_alfursan_to_booking(
            thread_id=thread_id,
            session_data=session_data,
            alfursan_company_code=alfursan_company_code,
            frequent_flyer_number=frequent_flyer_number,
            lastname=lastname,
            pnr=pnr,
            traveler_id=traveler_id,
            lang=lang,
        )

        logger.info(f"[add_alfursan_to_booking_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[add_alfursan_to_booking_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[add_alfursan_to_booking_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while adding Alfursan to booking. Please try again."}


@tool
async def select_government_service(lang: str = "English") -> dict:
    """
    Invoke this tool when someone wants to select a government service.
    
    Args:
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_government_service_tool] Called with lang: {lang}")

    try:
        result = await select_government_services_service.select_government_service(lang=lang)

        logger.info(f"[select_government_service_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_government_service_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_government_service_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying government service options. Please try again."}


@tool
async def select_specific_government_service(service_name: str, lang: str = "English") -> dict:
    """
    This tool is used when a user selects a specific government service option from the list of available government services. 
    It should only be called after the 'select_government_service' tool has been used to retrieve the available services.
    
    Args:
        service_name: Selected service name by the user
        lang: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
    """
    logger.info(f"[select_specific_government_service_tool] Called with service_name: {service_name}, lang: {lang}")

    try:
        result = await select_government_services_service.select_specific_government_service(
            service_name=service_name, lang=lang
        )

        logger.info(f"[select_specific_government_service_tool] next_action: {result.get('next_action', 'N/A')}")
        logger.info("[select_specific_government_service_tool] Service completed successfully")
        return result

    except Exception as e:
        logger.error(f"[select_specific_government_service_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "❌ An error occurred while displaying government service details. Please try again."}

