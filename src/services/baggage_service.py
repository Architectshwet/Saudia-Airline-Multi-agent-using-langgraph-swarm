"""
Baggage Service - Handles add baggage operations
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


class BaggageService:
    """Service class for handling add baggage operations."""

    def __init__(self):
        """Initialize the baggage service."""
        self.logger = logger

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
            params = {"lastName": lastname, "lang": lang}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                return response.json()

        except Exception as e:
            logger.error(f"[BaggageService] Error fetching booking details for {booking_id}: {e}")
            return {}

    # ==========================================================================
    # MAIN SERVICE METHODS
    # ==========================================================================

    async def add_baggage(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Add baggage to a selected booking.

        This method handles the add baggage workflow:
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
            logger.info(f"[add_baggage] add_baggage called for thread_id: {thread_id}, lang: {lang}")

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
                f"[add_baggage] Session state - booking_selected: {booking_selected}, "
                f"has_recent_bookings: {recent_bookings is not None}, "
                f"has_selected_booking: {selected_booking is not None}"
            )

            # Logic 1: If booking is already selected, show single booking card
            if booking_selected:
                logger.info("[add_baggage] Booking already selected, generating single booking card")

                # Parse selected booking if it's a string
                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                # Build single booking card for add baggage
                card_widget = card_widgets_service.add_baggage_single_booking_card_widget(
                    selected_booking=selected_booking,
                    lang=lang,
                    lastname=lastname,
                    redirection_base_url=redirection_base_url,
                )
                logger.info(f"[add_baggage] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. سيؤدي تحديد الحجز إلى إعادة توجيهك إلى إعدادات الأمتعة."
                else:
                    voice_summary = "I have found your booking. Selecting the booking will redirect you to the baggage settings."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Selecting the booking will redirect you to the baggage settings.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[add_baggage] Recent bookings found, fetching full details")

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
                        logger.warning(f"[BaggageService] Could not sort bookings: {e}")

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

                    # Build multiple bookings card for add baggage
                    card_widget = card_widgets_service.add_baggage_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang, redirection_base_url=redirection_base_url
                    )

                    logger.info(f"[add_baggage] Card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه. سيؤدي تحديد الحجز إلى إعادة توجيهك إلى إعدادات الأمتعة."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below. Selecting a booking will redirect you to the baggage settings."

                    return {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below. Selecting a booking will redirect you to the baggage settings.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                else:
                    # Logic 3: If selected_booking exists (but booking_selected is false), show single booking card
                    if selected_booking:
                        logger.info("[add_baggage] Selected booking found, generating single booking card")

                        # Parse selected booking if it's a string
                        if isinstance(selected_booking, str):
                            selected_booking = json.loads(selected_booking)

                        # Build single booking card for add baggage
                        card_widget = card_widgets_service.add_baggage_single_booking_card_widget(
                            selected_booking=selected_booking,
                            lang=lang,
                            lastname=lastname,
                            redirection_base_url=redirection_base_url,
                        )
                        logger.info(f"[add_baggage] Card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. سيؤدي تحديد الحجز إلى إعادة توجيهك إلى إعدادات الأمتعة."
                        else:
                            voice_summary = "I have found your booking. Selecting the booking will redirect you to the baggage settings."

                        return {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Selecting the booking will redirect you to the baggage settings.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                    else:
                        # Logic 4: No booking data available, prompt user to get booking first
                        logger.info("[add_baggage] No booking data available, prompting to get booking first")
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke add_baggage tool to proceed with adding baggage"""
                        }

        except Exception as e:
            logger.error(f"[add_baggage] Error in add_baggage: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while adding baggage. Please try again."}


# Create singleton instance
baggage_service = BaggageService()
