"""
Booking Service - Business logic for passenger details and cabin class selection
Note: Flight search logic has been moved to search_flight_service.py for better organization
"""

import json
import traceback
from datetime import datetime

import httpx

from src.services.add_to_cart_service import add_to_cart_service
from src.services.fare_options_service import fare_options_service
from src.services.reserve_flight_service import reserve_flight_service
from src.services.supervisor_service import supervisor_service
from src.state.store import get_session, get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_current_datetime_string() -> str:
    """Get current date and time as formatted string.
    
    Returns:
        str: Formatted datetime string like "February 03, 2026 (Monday) at 10:30 AM"
    """
    now = datetime.now()
    date_str = now.strftime("%B %d, %Y (%A)")
    time_str = now.strftime("%I:%M %p")
    return f"{date_str} at {time_str}"


async def _clear_regular_booking_session_variables(thread_id: str, session_data: dict) -> None:
    """Clear all regular booking session variables (get_passenger → search_flight → fare_options → add_to_cart)."""
    logger.info("[booking_service] 🧹 Clearing REGULAR BOOKING session variables")

    # ============================================================================
    # REGULAR BOOKING FLOW - Search Flight Variables
    # ============================================================================
    session_data["inbound"] = ""
    session_data["outbound"] = ""
    session_data["trip_type"] = ""
    session_data["travelPlans"] = ""
    session_data["air_bounds_response"] = ""
    session_data["flights"] = ""
    session_data["multi_city_two_leg"] = ""

    # ============================================================================
    # REGULAR BOOKING FLOW - Fare Options Variables
    # ============================================================================
    session_data["fare_categories"] = ""
    session_data["selected_air_bound"] = ""
    session_data["selected_flight"] = ""
    session_data["currency_details"] = ""

    # ============================================================================
    # REGULAR BOOKING FLOW - Add to Cart Variables
    # ============================================================================
    session_data["trip_details"] = ""
    session_data["air_bound_cart"] = ""
    session_data["airboundId"] = ""
    session_data["cart_id"] = ""

    store = get_store()
    await set_session(store, thread_id, session_data)

    logger.info("[booking_service] ✅ Regular booking session variables cleared")


async def _clear_change_flight_session_variables(thread_id: str, session_data: dict) -> None:
    """Clear all change flight session variables (check_eligibility → search_alternative → fare_options → add_to_cart)."""
    logger.info("[booking_service] 🧹 Clearing CHANGE FLIGHT session variables")

    # ============================================================================
    # CHANGE FLIGHT FLOW - Search Alternative Flights Variables
    # ============================================================================
    session_data["inbound_change_flight"] = ""
    session_data["outbound_change_flight"] = ""
    session_data["trip_type_change_flight"] = ""
    session_data["travelPlans_change_flight"] = ""
    session_data["air_bounds_response_change_flight"] = ""
    session_data["flights_change_flight"] = ""
    session_data["selected_booking_change_flight"] = ""
    session_data["selected_profiles_change_flight"] = ""
    session_data["total_prices_change_flight"] = ""
    session_data["pnr_change_flight"] = ""
    session_data["booking_intent"] = ""

    # ============================================================================
    # CHANGE FLIGHT FLOW - Fare Options Variables (Manage Booking)
    # ============================================================================
    session_data["fare_categories_change_flight"] = ""
    session_data["selected_air_bound_change_flight"] = ""
    session_data["selected_flight_change_flight"] = ""
    session_data["currency_details_change_flight"] = ""
    session_data["air_bound_id_map_change_flight"] = ""

    # ============================================================================
    # CHANGE FLIGHT FLOW - Add to Cart Variables (Manage Booking)
    # ============================================================================
    session_data["trip_details_change_flight"] = ""
    session_data["air_bound_cart_change_flight"] = ""
    session_data["airboundId_change_flight"] = ""
    session_data["cart_id_change_flight"] = ""

    store = get_store()
    await set_session(store, thread_id, session_data)

    logger.info("[booking_service] ✅ Change flight session variables cleared")


async def get_travel_details_service() -> str:
    """
    Service function to provide step-by-step travel detail collection instructions.

    Returns:
        str: Detailed instructions for collecting travel details one step at a time
    """
    logger.info("[get_travel_details_service] Providing travel detail collection instructions")

    next_action = """STEP 1: Infer trip type from conversation
• One-way: Single leg from City A to City B
• Round trip: Two legs where final destination = starting city (City A → City B → City A)
• Multi-city: Exactly two legs with one layover (City A → City B → City C). More than two legs is invalid.
If unclear → Ask trip type (What type of trip: One-way, Round trip, or Multi-city?)

STEP 2: Ask for MISSING details (one question if only one missing, multiple together if multiple missing):
- Origin city (if user said "from [city]", you have it)
- Destination city (if user said "to [city]", you have it)
- Departure date (NEVER assume - always ask if not provided)

CRITICAL: STOP and ASK for missing details. DO NOT proceed to STEP 3 until ALL details provided.

STEP 3: Based on trip type:
- Round trip → Ask: "What is the return date?"
- Multi-city → Ask for each leg details
- One-way → Call search_flights

RULES:
- NEVER assume dates
- Wait for user answer before next step
- Once ALL details collected → Call search_flights"""

    return next_action


def _build_get_passenger_details_card_widget_web(passengers: list, cabin_classes: list, lang: str) -> dict:
    """Build card widget for web channel.

    Args:
        passengers: List of passenger dictionaries
        cabin_classes: List of cabin class options
        lang: Language code ("english" or "arabic")

    Returns:
        Card widget dictionary
    """
    labels = {
        "english": {
            "topHelperText": "Absolutely! I'd be delighted to assist you with that! Please select the passengers and cabin class.",
            "selectPassengerCabinClassActionLabel": "Select passenger & cabin class",
            "bottomSheetLabel": "Passenger & cabin class",
            "choosePassengerFieldLabel": "Choose passenger",
            "chooseCabinClassFieldLabel": "Choose cabin class",
            "selectAllActionLabel": "Select all",
            "unselectAllActionLabel": "Unselect all",
            "submitSelectPassengerCabinClassPrompt": "Selected passengers: {{passengerNames}} | Cabin class: {{cabinClass}}",
            "cancelSelectPassengerCabinClassLabel": "Cancel",
            "submitSelectPassengerCabinClassActionLabel": "Submit",
            "guestOptionLabel": "Guest",
            "businessOptionLabel": "Business",
            "firstOptionLabel": "First",
        },
        "arabic": {
            "topHelperText": "بالتأكيد! يسعدني مساعدتك في ذلك! يرجى اختيار الركاب ودرجة المقصورة.",
            "selectPassengerCabinClassActionLabel": "اختر الراكب ودرجة المقصورة",
            "bottomSheetLabel": "الراكب ودرجة المقصورة",
            "choosePassengerFieldLabel": "اختر الراكب",
            "chooseCabinClassFieldLabel": "اختر درجة المقصورة",
            "selectAllActionLabel": "تحديد الكل",
            "unselectAllActionLabel": "إلغاء تحديد الكل",
            "submitSelectPassengerCabinClassPrompt": "الركاب المختارون: {{passengerNames}} | درجة المقصورة: {{cabinClass}}",
            "cancelSelectPassengerCabinClassLabel": "إلغاء",
            "submitSelectPassengerCabinClassActionLabel": "إرسال",
            "guestOptionLabel": "ضيافة",
            "businessOptionLabel": "أعمال",
            "firstOptionLabel": "أولى",
        },
    }

    language_code = {"english": "en-US", "arabic": "ar-SA"}

    card_widget = {
        "template": "custom_card",
        "type": "select_passenger_cabin_class",
        "labels": labels[lang.lower()],
        "payload": {"passengers": passengers, "cabinClasses": cabin_classes},
        "actions": [
            {
                "id": "cancelSelectPassengerCabinClass",
                "type": "custom",
                "label": "cancelSelectPassengerCabinClassLabel",
                "blob": "",
                "variant": "secondary",
            },
            {
                "id": "submitSelectPassengerCabinClass",
                "type": "custom",
                "label": "submitSelectPassengerCabinClassActionLabel",
                "blob": "",
                "prompt": "submitSelectPassengerCabinClassPrompt",
                "variant": "primary",
            },
        ],
        "config": {"language": language_code.get(lang.lower(), "en-US"), "vertical": "airline", "customer": "saudia"},
    }

    return card_widget


def _build_get_passenger_details_card_widget_mobile(passengers: list, cabin_classes: list, lang: str) -> dict:
    """Build card widget for mobile channel.

    Args:
        passengers: List of passenger dictionaries
        cabin_classes: List of cabin class options
        lang: Language code ("english" or "arabic")

    Returns:
        Card widget dictionary
    """
    labels = {
        "english": {
            "topHelperText": "Absolutely! I'd be delighted to assist you with that! Please select the passengers and cabin class.",
            "selectPassengerCabinClassActionLabel": "Select passenger & cabin class",
            "bottomSheetLabel": "Passenger & cabin class",
            "choosePassengerFieldLabel": "Choose passenger",
            "chooseCabinClassFieldLabel": "Choose cabin class",
            "selectAllActionLabel": "Select all",
            "unselectAllActionLabel": "Unselect all",
            "submitSelectPassengerCabinClassPrompt": "Selected passengers: {{passengerNames}} | Cabin class: {{cabinClass}}",
            "cancelSelectPassengerCabinClassLabel": "Cancel",
            "submitSelectPassengerCabinClassActionLabel": "Submit",
            "guestOptionLabel": "Guest",
            "businessOptionLabel": "Business",
            "firstOptionLabel": "First",
        },
        "arabic": {
            "topHelperText": "بالتأكيد! يسعدني مساعدتك في ذلك! يرجى اختيار الركاب ودرجة المقصورة.",
            "selectPassengerCabinClassActionLabel": "اختر الراكب ودرجة المقصورة",
            "bottomSheetLabel": "الراكب ودرجة المقصورة",
            "choosePassengerFieldLabel": "اختر الراكب",
            "chooseCabinClassFieldLabel": "اختر درجة المقصورة",
            "selectAllActionLabel": "تحديد الكل",
            "unselectAllActionLabel": "إلغاء تحديد الكل",
            "submitSelectPassengerCabinClassPrompt": "الركاب المختارون: {{passengerNames}} | درجة المقصورة: {{cabinClass}}",
            "cancelSelectPassengerCabinClassLabel": "إلغاء",
            "submitSelectPassengerCabinClassActionLabel": "إرسال",
            "guestOptionLabel": "ضيافة",
            "businessOptionLabel": "أعمال",
            "firstOptionLabel": "أولى",
        },
    }

    language_code = {"english": "en-US", "arabic": "ar-SA"}

    card_widget = {
        "template": "custom_card",
        "type": "select_passenger_cabin_class",
        "labels": labels[lang.lower()],
        "payload": {"passengers": passengers, "cabinClasses": cabin_classes},
        "actions": [
            {
                "id": "cancelSelectPassengerCabinClass",
                "type": "custom",
                "label": "cancelSelectPassengerCabinClassLabel",
                "blob": "",
                "variant": "secondary",
            },
            {
                "id": "submitSelectPassengerCabinClass",
                "type": "custom",
                "label": "submitSelectPassengerCabinClassActionLabel",
                "blob": "",
                "prompt": "submitSelectPassengerCabinClassPrompt",
                "variant": "primary",
            },
        ],
        "config": {"language": language_code.get(lang.lower(), "en-US"), "vertical": "airline", "customer": "saudia"},
    }

    return card_widget


async def get_passenger_details_and_cabin_class_service(
    thread_id: str,
    session_data: dict,
    user_only_traveling: str,
    cabin_class_mentioned: str,
    travel_class: str = "",
    language: str = "English",
) -> dict:
    """Service function to get passenger details and cabin class.

    Args:
        thread_id: Thread ID for session management
        session_data: Current session data dictionary
        user_only_traveling: "true" if user is sole traveler
        cabin_class_mentioned: "true" if cabin class was mentioned
        travel_class: "GUEST", "BUSINESS", "FIRST", or empty

    Returns:
        dict: JSON response with next_action and card_widget
    """
    # Get session credentials
    base_url = session_data.get("base_url", "")
    access_token = session_data.get("access_token")
    session_id = session_data.get("session_id")
    jwt_token = session_data.get("jwt_token")
    # language = session_data.get("language", "english")
    logged_in = session_data.get("logged_in", False)
    alfursan_id = session_data.get("alfursan_id", "")
    channel = session_data.get("channel", "web")

    # Safety check: If base_url is not set, call initialize_session_and_greet
    if not base_url:
        logger.info("[get_passenger_details_cabin_class] base_url not found, initializing session")
        await supervisor_service.initialize_session_and_greet(
            thread_id=thread_id,
            language=language,
            alfursan_id=alfursan_id,
            jwt_token=jwt_token
        )
        # Retrieve session data again
        store = get_store()
        session_data = await get_session(store, thread_id)
        base_url = session_data.get("base_url", "")
        access_token = session_data.get("access_token")
        session_id = session_data.get("session_id")
        jwt_token = session_data.get("jwt_token")
        logged_in = session_data.get("logged_in", False)
        alfursan_id = session_data.get("alfursan_id", "")
        channel = session_data.get("channel", "web")
        logger.info("[get_passenger_details_cabin_class] Session initialized, base_url retrieved")

    # Check if user is logged in
    if not logged_in:
        current_datetime = get_current_datetime_string()
        return {
            "next_action": "❌ Ask the user to login into their AlFursan profile to continue booking the flights.",
            "current_datetime": current_datetime,
        }


    # ========================================================================
    # CASE 1: User traveling alone AND cabin class mentioned
    # → Proceed directly to search_flights (no need for passenger selection)
    # ========================================================================
    if user_only_traveling.lower() == "true" and cabin_class_mentioned.lower() == "true":
        logger.info("[get_passenger_details_cabin_class] ✅ Direct flow: User only traveling + cabin class mentioned")

        # Get user's first and last name from session if available
        firstname = session_data.get("firstname", "")
        lastname = session_data.get("lastname", "")

        logger.info(f"[get_passenger_details_cabin_class] First name: {firstname}, Last name: {lastname}")

        # Build response with consistent format
        if firstname and lastname:
            next_action = f"User's first name: {firstname}, last name: {lastname}. Now proceed to call get_travel_details tool to collect remaining travel information."
        else:
            next_action = "Now proceed to call get_travel_details tool to collect remaining travel information."

        # Clear old booking session variables
        await _clear_regular_booking_session_variables(thread_id, session_data)

        # Get current date and time
        current_datetime = get_current_datetime_string()

        return {
            "next_action": next_action,
            "current_datetime": current_datetime,
        }

    # ========================================================================
    # CASE 2: Need passenger selection (user traveling with others OR cabin class not mentioned)
    # ========================================================================

    # Call profile details API to get passenger list
    logger.info("[get_passenger_details_cabin_class] 📞 Calling Profile Details API...")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            profile_response = await client.get(
                f"{base_url}/customer/profile-details",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "idToken": jwt_token or "",
                    "SAA-session-id": session_id or "",
                    "x-api-version": "2",
                },
                params={
                    "includeSubMember": "true",
                    "includeLoyaltyInfo": "false",
                    "includeELMFamily": "true",
                    "includeB2GWalletInfo": "true",
                    "lang": "en-SA",
                },
            )

            # Parse passenger data based on API response
            if profile_response.status_code == 200:
                # API call successful - parse real profile data
                profile_data = profile_response.json()
                profiles = profile_data.get("data", {}).get("profiles", [])

                logger.info(f"[get_passenger_details_cabin_class] ✅ Found {len(profiles)} profile(s)")

                # Parse passenger data from API response
                passengers = []
                for profile in profiles:
                    personal_info = profile.get("personalInformation", {})
                    passengers.append(
                        {
                            "id": profile.get("customerId"),
                            "title": personal_info.get("title", ""),
                            "firstName": personal_info.get("firstName", ""),
                            "lastName": personal_info.get("lastName", ""),
                            "type": "AlFursan" if profile.get("airlineCode") == "SV" else "SkyTeam",
                        }
                    )
            else:
                # API call failed - use dummy data for testing
                try:
                    parsed = profile_response.json()
                    error_message = (
                        parsed.get("details", [{}])[0].get("message")
                        or parsed.get("message")
                        or "Error fetching the profile details."
                    )
                except:
                    error_message = "Error fetching the profile details."

                logger.warning(f"❌ Profile API failed with status {profile_response.status_code}: {error_message}")
                # return f"Mention the exact error message to the user. The error message is {error_message}"  # Commented for testing

                # Use dummy passenger data for local testing
                logger.info("[get_passenger_details_cabin_class] Using dummy passenger data for testing")
                passengers = [
                    {
                        "id": "1000020920",
                        "title": "Mr",
                        "firstName": "NASSER",
                        "lastName": "ALGHAMDI",
                        "type": "AlFursan",
                    }
                ]
                # Use same profile data as supervisor_service dummy data
                profile_data = {
                    "data": {
                        "profiles": [
                            {
                                "personalInformation": {
                                    "title": "Mr",
                                    "passengerType": "ADT",
                                    "firstName": "NASSER",
                                    "lastName": "ALGHAMDI",
                                    "dateOfBirth": "1999-11-20",
                                    "gender": "M",
                                    "nationality": "SA",
                                    "country": "SA",
                                    "nationalId": "1110117478",
                                },
                                "contactInformation": {
                                    "email": "nasserbinsaadgh@gmail.com",
                                    "mobilePhone": "+966548373471",
                                },
                                "airlineCode": "SV",
                                "customerId": "1000020920",
                                "accountNumber": "1000020920",
                                "isElmVerified": False,
                                "isPassportAvailable": True,
                                "isPassportElmVerfied": True,
                                "notificationSettings": {
                                    "offer": {"pushEnabled": True, "emailEnabled": True, "smsEnabled": True},
                                    "alfursan": {"pushEnabled": True, "emailEnabled": True, "smsEnabled": True},
                                    "general": {"pushEnabled": True, "emailEnabled": True, "smsEnabled": True},
                                },
                                "forceUpgrade": {"eligible": False},
                                "walletInfo": {
                                    "B2G": {
                                        "walletBalance": 0,
                                        "walletCurrency": "SAR",
                                        "nearerExpiryDetail": {
                                            "expiryAmount": 0,
                                            "expiryDate": 0,
                                            "expiryCurrencyCode": "SAR",
                                        },
                                        "isWalletCreated": False,
                                        "isWalletBlocked": False,
                                        "govGRCorporateCode": None,
                                    }
                                },
                            }
                        ],
                        "accountMiles": "0",
                        "accountNumber": "1000020920",
                    }
                }

            # Language determination
            lang = language.lower() if language.lower() in ["english", "arabic"] else "english"

            # Build cabin class options with proper labels
            labels = {
                "english": {
                    "guestOptionLabel": "Guest",
                    "businessOptionLabel": "Business",
                    "firstOptionLabel": "First",
                },
                "arabic": {
                    "guestOptionLabel": "ضيافة",
                    "businessOptionLabel": "أعمال",
                    "firstOptionLabel": "أولى",
                },
            }

            cabin_classes = [
                {"name": labels[lang.lower()]["guestOptionLabel"], "code": "GUEST"},
                {"name": labels[lang.lower()]["businessOptionLabel"], "code": "BUSINESS"},
                {"name": labels[lang.lower()]["firstOptionLabel"], "code": "FIRST"},
            ]

            # Pre-select cabin class if user mentioned it
            if cabin_class_mentioned.lower() == "true" and travel_class:
                travel_class_lower = travel_class.lower()
                # Modify cabin_classes in place to mark selected cabin
                for i, cabin in enumerate(cabin_classes):
                    if cabin["code"].lower() == travel_class_lower:
                        cabin_classes[i]["isSelected"] = True  # Explicitly update the list
                        logger.info(
                            f"[get_passenger_details_cabin_class] Pre-selected cabin class: {cabin_classes[i]['name']}"
                        )
                        break  # Stop iterating once match is found

            # Build card widget based on channel
            if channel.lower() == "mobile":
                card_widget = _build_get_passenger_details_card_widget_mobile(passengers, cabin_classes, lang)
            else:
                card_widget = _build_get_passenger_details_card_widget_web(passengers, cabin_classes, lang)

            # Build simple response - card widget handles passenger/cabin selection
            # Language-aware next_action message
            if lang.lower() == "arabic":
                next_action = """اطلب من المستخدم أن يختار الركاب الذين سيسافرون ودرجة المقصورة من الخيارات أدناه.

[تعليمات للنموذج]
- لا تسأل عن عدد الركاب
- لا تسأل عن درجة المقصورة
- لا تضف أي شروحات
- بمجرد أن يختار المستخدم الخيارين، تابع باستدعاء أداة get_travel_details"""
            else:
                next_action = """Ask the user to select the passengers travelling and cabin class from the options below.

[LLM_INSTRUCTION]
- DO NOT ask how many passengers
- DO NOT ask which cabin class
- DO NOT add any explanations
- Once user selects both options, proceed with calling the get_travel_details tool"""

            # Clear old booking session variables
            await _clear_regular_booking_session_variables(thread_id, session_data)

            # Store profile_details in session
            store = get_store()
            session_data["profile_details"] = json.dumps(profile_data)
            await set_session(store, thread_id, session_data)

            logger.info("[get_passenger_details_cabin_class] ✅ Profile details stored in session")

            # Prepare voice summary for TTS
            if lang.lower() == "arabic":
                voice_summary = "يرجى اختيار الركاب الذين سيسافرون ودرجة المقصورة من الخيارات أدناه."
            else:
                voice_summary = "Please select the passengers travelling and cabin class from the options below."

            # Get current date and time
            current_datetime = get_current_datetime_string()

            return {
                "next_action": next_action,
                "card_widget": card_widget,
                "voice_summary": voice_summary,
                "current_datetime": current_datetime,
                # "passengers": passengers,
                # "cabin_class": travel_class
            }

    except httpx.HTTPError as e:
        logger.error(f"HTTP error calling profile API: {e}")
        current_datetime = get_current_datetime_string()
        return {
            "next_action": f"Error connecting to profile service: {str(e)}. Please try again.",
            "current_datetime": current_datetime,
        }


# ==============================================================================
# FARE OPTIONS SERVICE WRAPPER
# ==============================================================================


async def get_fare_options_service(
    thread_id: str, session_data: dict, selected_flight_option: int, trip_type: str, lang: str = "English"
) -> str:
    """
    Get fare options for a selected flight.

    This service retrieves fare options from the fare_options_service module.

    Args:
        thread_id: Thread ID
        session_data: Session data containing air_bounds_response
        selected_flight_option: Index of selected flight (1-based)
        trip_type: Trip type (One-way, Round, Multi-city)
        lang: Language (English or Arabic)

    Returns:
        str: Next action message
    """
    logger.info(f"[get_fare_options] Calling fare_options_service for flight option {selected_flight_option}")

    try:
        result = await fare_options_service.get_fare_options(
            thread_id=thread_id,
            session_data=session_data,
            selected_flight_option=selected_flight_option,
            trip_type=trip_type,
            lang=lang,
        )

        logger.info("[get_fare_options] Fare options retrieved successfully")
        return result

    except Exception as e:
        logger.error(f"[get_fare_options] Error: {e}")
        logger.error(traceback.format_exc())
        return "An error occurred while fetching fare options. Please try again."


# ==============================================================================
# ADD TO CART SERVICE WRAPPER
# ==============================================================================


async def add_to_cart(thread_id: str, session_data: dict, airBoundId: str, tripType: str) -> dict:
    """
    Add a flight to the cart.

    This service adds a selected flight to the cart and handles both regular booking
    and change flight scenarios.

    Args:
        thread_id: Thread ID
        session_data: Session data
        airBoundId: AirBound ID of the selected flight
        tripType: Trip type (One-way, Round, Multi-city)

    Returns:
        dict: JSON response with next_action, tripType, airBoundId
    """
    logger.info(f"[add_to_cart] Calling add_to_cart_service for airBoundId: {airBoundId}")

    try:
        result = await add_to_cart_service.add_to_cart(
            thread_id=thread_id, session_data=session_data, airBoundId=airBoundId, tripType=tripType
        )

        logger.info("[add_to_cart] Flight added to cart successfully")
        return result

    except Exception as e:
        logger.error(f"[add_to_cart] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "next_action": "An error occurred while adding flight to cart. Please try again.",
            "tripType": tripType,
            "airBoundId": airBoundId,
        }


# ==============================================================================
# RESERVE FLIGHT SERVICE WRAPPER
# ==============================================================================


async def reserve_flight(thread_id: str, session_data: dict, lang: str = "English") -> dict:
    """
    Reserve the flight selected by the user.

    This service handles the complete flight reservation workflow including
    cart creation, traveler info, frequent flyer cards, contacts, and purchase order creation.

    Args:
        thread_id: Thread ID
        session_data: Session data
        lang: Language (English or Arabic)

    Returns:
        dict: JSON response with next_action and card_widget (if applicable)
    """
    logger.info("[reserve_flight] Calling reserve_flight_service")

    try:
        result = await reserve_flight_service.reserve_flight(thread_id=thread_id, session_data=session_data, lang=lang)

        logger.info("[reserve_flight] Flight reserved successfully")
        return result

    except Exception as e:
        logger.error(f"[reserve_flight] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "An error occurred while reserving the flight. Please try again."}


async def manage_booking(thread_id: str, session_data: dict, lastname: str, pnr: str, lang: str) -> dict:
    """
    Manage booking - Display booking details with option to manage booking.
    After payment is completed, this tool shows the booking summary and provides
    options for the user to manage their booking.

    Args:
        thread_id: Thread ID for session management
        session_data: Session data containing access tokens and configuration
        lastname: Last name of the passenger
        pnr: Booking reference number (PNR)
        lang: Language (English or Arabic)

    Returns:
        dict: Contains card_widget and next_action
    """
    try:
        logger.info(f"[manage_booking] Called for PNR: {pnr}, lastname: {lastname}, lang: {lang}")

        # Get session variables
        session_id = session_data.get("session_id")
        access_token = session_data.get("access_token")
        base_url = session_data.get("base_url", "")
        redirection_base_url = session_data.get("redirection_base_url", "")
        jwt_token = session_data.get("jwt_token")
        alfursan_id = session_data.get("alfursan_id", "")

        # Safety check: If base_url is not set, call initialize_session_and_greet
        if not base_url or base_url == "https://dapi-uat.dcloud.saudia.com":
            logger.info("[manage_booking] base_url not found or default, initializing session")
            await supervisor_service.initialize_session_and_greet(
                thread_id=thread_id,
                language=lang,
                alfursan_id=alfursan_id,
                jwt_token=jwt_token
            )
            # Retrieve session data again
            store = get_store()
            session_data = await get_session(store, thread_id)
            session_id = session_data.get("session_id")
            access_token = session_data.get("access_token")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")
            jwt_token = session_data.get("jwt_token")
            alfursan_id = session_data.get("alfursan_id", "")
            logger.info("[manage_booking] Session initialized, base_url retrieved")

        if not session_id or not access_token:
            return {"next_action": "Session expired. Please restart the booking process."}

        # API call to get booking details
        logger.info("[manage_booking] Fetching booking details from API")
        headers = {
            "Content-Type": "application/json",
            "x-api-version": "2",
            "SAA-session-id": session_id,
            "Authorization": f"Bearer {access_token}",
        }

        params = {"lastName": lastname, "showPlusgrade": "false", "showOrderEligibilities": "true", "lang": "en-SA"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{base_url}/purchase/orders/{pnr}", headers=headers, params=params)

            logger.info(f"[manage_booking] API response status: {response.status_code}")

            if response.status_code != 200:
                error_data = response.json()
                error_message = error_data.get("details", [{}])[0].get(
                    "message", error_data.get("message", "Error fetching the booking details.")
                )
                return {
                    "next_action": f"Mention the exact error message to the user. The error message is {error_message}"
                }

            # Parse response
            booking_data = response.json()
            data = booking_data.get("data", {})
            dictionaries = booking_data.get("dictionaries", {})

            # Check if multicityRoute (if booking has flown or not)
            is_multicity_route = (
                data.get("air", {}).get("bounds", [{}])[0].get("flights", [{}])[0].get("isFlown", False)
            )

            if is_multicity_route:
                # Multicity route - just show a simple message
                return {
                    "card_widget": {},
                    "next_action": "Don't read out any information. Just say Your flight has been successfully booked have a safe flight",
                }

            # Build card widget (following the YAML logic)
            card_widget = _build_manage_booking_card_widget(data, dictionaries, lang, redirection_base_url)

            logger.info("[manage_booking] Card widget built successfully")

            return {
                "card_widget": card_widget,
                "next_action": "If user selects 'Manage Booking' option, silently call the transfer_to_booking_management_agent tool. Do NOT mention anything to the user about transferring.",
            }

    except Exception as e:
        logger.error(f"[manage_booking] Error: {e}")
        logger.error(traceback.format_exc())
        return {"next_action": "An error occurred while fetching booking details. Please try again."}


def _build_manage_booking_card_widget(data: dict, dictionaries: dict, lang: str, redirection_base_url: str) -> dict:
    """Build the manage booking card widget"""

    # Helper functions
    def convert_minutes_to_time(total_seconds: int) -> str:
        total_duration = total_seconds // 60
        hours = total_duration // 60
        minutes = total_duration % 60
        return f"{hours}hr {minutes}m"

    def layover_type(no_of_segments: int) -> str:
        if no_of_segments == 1:
            return "Non-stop"
        elif no_of_segments == 2:
            return "1 Stop"
        return f"{no_of_segments - 1} Stops"

    def get_travel_class(booking_class: str) -> str:
        booking_class_map = {"SXUVNTQLHKMEBY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        for key, value in booking_class_map.items():
            if booking_class in key:
                return value
        return "Unknown"

    def get_city_name_from_code(city_code: str) -> str:
        location = dictionaries.get("location", {}).get(city_code, {})
        return location.get("cityName", city_code)

    # Fare families mapping
    fare_families = {"NCFFGUESTN": "Guest", "NCFFBUSN": "Business", "NCFFFIRSTN": "First"}

    # Build journey
    pnr = data.get("id", "")

    # Extract passengers
    passengers = []
    for traveler in data.get("travelers", []):
        name = traveler.get("names", [{}])[0]
        passengers.append(
            {
                "title": name.get("title", ""),
                "firstName": name.get("firstName", ""),
                "lastName": name.get("lastName", ""),
            }
        )

    # Extract flights
    flights = []
    for bound in data.get("air", {}).get("bounds", []):
        bound_flights = bound.get("flights", [])
        if not bound_flights:
            continue

        departure_flight = dictionaries.get("flight", {}).get(bound_flights[0].get("id", ""), {})
        arrival_flight = dictionaries.get("flight", {}).get(bound_flights[-1].get("id", ""), {})

        departure_date_time = departure_flight.get("departure", {}).get("dateTime", "")
        arrival_date_time = arrival_flight.get("arrival", {}).get("dateTime", "")

        if departure_date_time and arrival_date_time:
            dep_dt = datetime.fromisoformat(departure_date_time.replace("Z", "+00:00"))
            arr_dt = datetime.fromisoformat(arrival_date_time.replace("Z", "+00:00"))

            origin_code = bound.get("originLocationCode", "")
            dest_code = bound.get("destinationLocationCode", "")

            flight_numbers = []
            for flight in bound_flights:
                f_details = dictionaries.get("flight", {}).get(flight.get("id", ""), {})
                marketing_code = f_details.get("marketingAirlineCode", "")
                marketing_number = f_details.get("marketingFlightNumber", "")
                if marketing_code and marketing_number:
                    flight_numbers.append(f"{marketing_code}{marketing_number}")

            booking_class = fare_families.get(
                bound_flights[0].get("commercialFareFamilyCode", ""),
                get_travel_class(bound_flights[0].get("bookingClass", "")),
            )

            flights.append(
                {
                    "departure": {
                        "city": dictionaries.get("location", {})
                        .get(origin_code, {})
                        .get("cityName", get_city_name_from_code(origin_code)),
                        "code": origin_code,
                        "date": dep_dt.strftime("%b %d, %Y"),
                        "time": dep_dt.strftime("%H:%M"),
                    },
                    "arrival": {
                        "city": dictionaries.get("location", {})
                        .get(dest_code, {})
                        .get("cityName", get_city_name_from_code(dest_code)),
                        "code": dest_code,
                        "date": arr_dt.strftime("%b %d, %Y"),
                        "time": arr_dt.strftime("%H:%M"),
                    },
                    "segmentInfo": {
                        "duration": convert_minutes_to_time(bound.get("duration", 0)),
                        "type": layover_type(len(bound_flights)),
                        "flightNumber": ", ".join(flight_numbers),
                        "bookingClass": booking_class,
                    },
                }
            )

    journey = {"pnr": pnr, "passengers": passengers, "flights": flights}

    # Language mapping
    lang_normalized = lang.lower()
    is_arabic = lang_normalized.startswith("ar")
    language_code = "ar-SA" if is_arabic else "en-US"

    labels = {
        "english": {
            "topHelperText": "Here are your booked ticket details:",
            "bottomHelperText": "",
            "manageBookingActionLabel": "Manage Booking",
        },
        "arabic": {"topHelperText": "إليك تفاصيل التذكرة المحجوزة:", "bottomHelperText": ""},
    }

    label_key = "arabic" if is_arabic else "english"

    # Build card widget
    card_widget = {
        "template": "custom_card",
        "type": "ticket_lookup_result",
        "labels": labels[label_key],
        "payload": {"journeys": [journey]},
        "actions": [
            {
                "id": "manageBooking",
                "type": "redirect",
                "label": "manageBookingActionLabel",
                "redirectUrl": f"{redirection_base_url}/{language_code}/managemybooking",
                "variant": "primary",
            }
        ],
        "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
    }

    return card_widget
