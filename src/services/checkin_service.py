"""
Check-In Service - Handles flight check-in operations
Organized as a class for better maintainability and code organization.
"""

import asyncio
import json
import traceback
from datetime import datetime

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CheckInService:
    """Service class for handling check-in operations."""

    def __init__(self):
        """Initialize the check-in service."""
        self.logger = logger

    # ==========================================================================
    # TERMS AND CONDITIONS
    # ==========================================================================

    async def terms_and_conditions_check_in(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Display terms and conditions or pre-check-in agreement.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            logger.info(f"[terms_and_conditions_check_in] Called for thread_id: {thread_id}, lang: {lang}")

            # Generate card widget
            card_widget = card_widgets_service.terms_and_conditions_checkin_card_widget(lang=lang)

            return {
                "next_action": "The pre-check-in agreement with terms and conditions has been displayed. If user has agreed for pre-checkin agreement, send boarding pass to the user. If user has disagreed, say No worries, You can check in when you board the flight and ask if there is anything else that you can help with.",
                "card_widget": card_widget,
            }

        except Exception as e:
            logger.error(f"[terms_and_conditions_check_in] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while displaying the terms and conditions. Please try again."}

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    async def fetch_booking_details(
        self, booking_id: str, lastname: str, access_token: str, session_id: str, base_url: str, lang: str
    ) -> dict:
        """Fetch full booking details from API.

        Args:
            booking_id: Booking reference ID
            lastname: Passenger last name
            access_token: API authorization token
            session_id: SAA session ID
            base_url: Base URL for API
            lang: Language (en-SA or ar-SA)

        Returns:
            dict: API response with booking details
        """
        try:
            url = f"{base_url}/purchase/orders/{booking_id}"
            headers = {
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": lang}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                return response.json()

        except Exception as e:
            logger.error(f"[CheckInService] Error fetching booking details for {booking_id}: {e}")
            return {}

    # ==========================================================================
    # CHECK-IN ELIGIBILITY
    # ==========================================================================

    async def check_checkin_eligibility(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str = "", lang: str = "English"
    ) -> dict:
        """Check if the user or flight is eligible for check-in.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: 6 character PNR or booking reference number (required)
            lastname: Last name of the passenger (optional, uses session if not provided)
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(f"[check_checkin_eligibility] Called for thread_id: {thread_id}, pnr: {pnr}, lang: {lang}")

            store = get_store()

            # Get session variables
            session_id = session_data.get("session_id", "")
            access_token = session_data.get("access_token", "")
            base_url = session_data.get("base_url", "")

            # Use provided lastname or get from session
            if not lastname:
                lastname = session_data.get("lastname", "")

            logger.info(f"[check_checkin_eligibility] Making API call with pnr: {pnr}, lastname: {lastname}")

            # Make POST request to checkin/journeys endpoint
            url = f"{base_url}/checkin/journeys"
            headers = {
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            payload = {"lastName": lastname, "orderId": pnr}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                status_code = response.status_code

                logger.info(f"[check_checkin_eligibility] API response status: {status_code}")

                # Check if status code is 201 (success)
                if status_code == 201:
                    # Parse response body
                    body = response.json()

                    # Extract eligibility information
                    # let eligibility_status = 'eligible'
                    eligibility_status = "eligible"

                    # let journey_id = json_body.data[0].id;
                    journey_id = body["data"][0]["id"]

                    # let journey_element_id = json_body.data[0].journeyElements[0].id
                    journey_element_id = body["data"][0]["journeyElements"][0]["id"]

                    logger.info(
                        f"[check_checkin_eligibility] Eligibility: {eligibility_status}, journey_id: {journey_id}, journey_element_id: {journey_element_id}"
                    )

                    # Store journey_id and journey_element_id in session
                    session_data["journey_id"] = journey_id
                    session_data["journey_element_id"] = journey_element_id
                    await set_session(store, thread_id, session_data)

                    # Check eligibility status
                    if eligibility_status == "eligible":
                        return {"next_action": "Proceed with calling the terms_and_conditions_checkin tool."}
                    else:
                        return {"next_action": "Tell the user they are ineligible for check in"}

                else:
                    # Status code is not 201 - log error and return user-friendly message
                    body = response.text
                    logger.error(f"[check_checkin_eligibility] API error - Status: {response.status_code}, Body: {body}")
                    return {"next_action": "Tell the user: We are currently experiencing technical difficulties with our check-in system. Please try again in a few moments or contact our customer support for assistance."}

        except Exception as e:
            logger.error(f"[check_checkin_eligibility] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while checking check-in eligibility. Please try again."}

    # ==========================================================================
    # MAIN SERVICE METHODS
    # ==========================================================================

    async def check_in(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Process check-in for a selected booking.

        This method handles the check-in workflow:
        1. Check if booking_selected is true -> Show single booking card
        2. Else check if recent_bookings exists -> Fetch details and show multiple bookings card
        3. Else check if selected_booking exists -> Show single booking card
        4. Else -> Prompt to get booking first

        Args:
            thread_id: Thread/conversation ID
            session_data: Session data with booking info
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(f"[check_in] check_in called for thread_id: {thread_id}, lang: {lang}")

            # Extract session variables
            selected_booking = session_data.get("selected_booking")
            recent_bookings = session_data.get("recent_bookings")
            booking_selected = session_data.get("booking_selected", False)
            access_token = session_data.get("access_token", "")
            lastname = session_data.get("lastname", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")

            logger.info(
                f"[check_in] Session state - booking_selected: {booking_selected}, "
                f"has_recent_bookings: {recent_bookings is not None}, "
                f"has_selected_booking: {selected_booking is not None}"
            )

            # Logic 1: If booking is already selected, show single booking card
            if booking_selected:
                logger.info("[check_in] Booking already selected, generating single booking card")

                # Parse selected booking if it's a string
                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                # Build single booking card for check-in
                card_widget = card_widgets_service.check_in_single_booking_card_widget(
                    selected_booking=selected_booking, lang=lang, redirection_base_url=redirection_base_url
                )
                logger.info(f"[check_in] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة تسجيل الوصول."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with check-in."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with check-in.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call check_checkin_eligibility tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[check_in] Recent bookings found, fetching full details")

                    # Parse recent_bookings if it's a string
                    if isinstance(recent_bookings, str):
                        recent_bookings = json.loads(recent_bookings)

                    # Get list of bookings
                    bookings_data = (
                        recent_bookings.get("data", []) if isinstance(recent_bookings, dict) else recent_bookings
                    )

                    # Sort bookings by earliest departure date
                    try:
                        bookings_data.sort(
                            key=lambda b: min(
                                datetime.fromisoformat(f["departure"]["dateTime"].replace("Z", "+00:00"))
                                for f in b.get("flights", [])
                            )
                        )
                    except Exception as e:
                        logger.warning(f"[CheckInService] Could not sort bookings: {e}")

                    # Take top 5 bookings
                    filtered_bookings = bookings_data[:5]

                    # Fetch full details for each booking
                    lang_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"

                    # ============================================================
                    # OLD CODE (SEQUENTIAL) - Kept as backup, commented out
                    # Uncomment this if parallel version has issues
                    # ============================================================
                    # detailed_bookings = []
                    #
                    # for booking in filtered_bookings:
                    #     booking_id = booking.get("id")
                    #     if booking_id:
                    #         details = await self.fetch_booking_details(
                    #             booking_id=booking_id,
                    #             lastname=lastname,
                    #             access_token=access_token,
                    #             session_id=session_id,
                    #             base_url=base_url,
                    #             lang=lang_code
                    #         )
                    #         if details:
                    #             detailed_bookings.append(json.dumps(details))
                    # ============================================================

                    # ============================================================
                    # NEW CODE (PARALLEL) - Fetch all booking details concurrently
                    # This reduces fetch time from 15-18s to ~3-4s for 5 bookings
                    # ============================================================
                    async def fetch_single_booking_details(booking):
                        """Helper function to fetch a single booking's details."""
                        booking_id = booking.get("id")
                        if not booking_id:
                            return None

                        details = await self.fetch_booking_details(
                            booking_id=booking_id,
                            lastname=lastname,
                            access_token=access_token,
                            session_id=session_id,
                            base_url=base_url,
                            lang=lang_code,
                        )
                        if details:
                            return json.dumps(details)
                        return None

                    # Fetch all booking details concurrently using asyncio.gather
                    tasks = [fetch_single_booking_details(booking) for booking in filtered_bookings]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    detailed_bookings = [
                        result for result in results if result is not None and not isinstance(result, Exception)
                    ]
                    # ============================================================

                    # Build multiple bookings card for check-in
                    card_widget = card_widgets_service.check_in_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang, redirection_base_url=redirection_base_url
                    )
                    logger.info(f"[check_in] Multiple bookings card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة تسجيل الوصول."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below to proceed with check-in."

                    return {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with check-in.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call check_checkin_eligibility tool.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                else:
                    # Logic 3: If selected_booking exists (but booking_selected is false), show single booking card
                    if selected_booking:
                        logger.info("[check_in] Selected booking found, generating single booking card")

                        # Parse selected booking if it's a string
                        if isinstance(selected_booking, str):
                            selected_booking = json.loads(selected_booking)

                        # Build single booking card for check-in
                        card_widget = card_widgets_service.check_in_single_booking_card_widget(
                            selected_booking=selected_booking, lang=lang, redirection_base_url=redirection_base_url
                        )
                        logger.info(f"[check_in] Single booking card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة تسجيل الوصول."
                        else:
                            voice_summary = "I have found your booking. Please select it to proceed with check-in."

                        return {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with check-in.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call check_checkin_eligibility tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                    else:
                        # Logic 4: No booking data available, prompt user to get booking first
                        logger.info("[check_in] No booking data available, prompting to get booking first")
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke check_in tool to proceed with check in"""
                        }

        except Exception as e:
            logger.error(f"[check_in] Error in check_in: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing check-in. Please try again."}


# Create singleton instance
checkin_service = CheckInService()
