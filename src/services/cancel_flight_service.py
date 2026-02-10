import asyncio
import json
import traceback
from datetime import datetime

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CancelFlightService:
    """Service class for handling flight cancellation operations."""

    def __init__(self):
        self.logger = logger

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    async def fetch_booking_details(
        self, booking_id: str, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> dict:
        """Fetch full booking details from API.

        Args:
            booking_id: Booking reference ID
            lastname: Passenger last name
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            dict: Full booking details or empty dict if error
        """
        try:
            headers = {
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

            url = f"{base_url}/purchase/orders/{booking_id}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()

                logger.info(f"[cancel_flight] Successfully fetched booking details for {booking_id}")
                return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(f"[cancel_flight] HTTP error fetching booking details for {booking_id}: {e}")
            logger.error(traceback.format_exc())
            return {}
        except Exception as e:
            logger.error(f"[cancel_flight] Error fetching booking details for {booking_id}: {e}")
            logger.error(traceback.format_exc())
            return {}

    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================

    async def cancel_flight(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Process flight cancellation request.

        Workflow:
        1. Check if selected_booking exists
        2. If yes, display single booking card with cancel/change option
        3. If no, check for recent_bookings
        4. If recent_bookings exist, fetch full details and display multiple bookings
        5. If no recent_bookings, prompt to get bookings first

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(f"[cancel_flight] cancel_flight called for thread_id: {thread_id}, lang: {lang}")

            selected_booking = session_data.get("selected_booking")
            recent_bookings = session_data.get("recent_bookings")
            access_token = session_data.get("access_token", "")
            lastname = session_data.get("lastname", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")

            logger.info(
                f"[cancel_flight] Session state - "
                f"has_selected_booking: {selected_booking is not None}, "
                f"has_recent_bookings: {recent_bookings is not None}"
            )

            # Logic 1: If selected_booking exists, show single booking card
            if selected_booking:
                logger.info("[cancel_flight] Selected booking found, generating single booking card")

                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                card_widget = card_widgets_service.cancel_flight_single_booking_card_widget(
                    selected_booking=selected_booking, lang=lang, redirection_base_url=redirection_base_url
                )

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. سيؤدي تحديده إلى إعادة توجيهك إلى شاشة إلغاء الرحلة."
                else:
                    voice_summary = "I have found your booking. Selecting it will redirect you to the cancel flight screen."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Selecting it will redirect you to the cancel flight screen.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:  # no selected_booking
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[cancel_flight] Recent bookings found, fetching full details")

                    if isinstance(recent_bookings, str):
                        recent_bookings = json.loads(recent_bookings)

                    bookings_data = (
                        recent_bookings.get("data", []) if isinstance(recent_bookings, dict) else recent_bookings
                    )

                    # Sort by earliest departure date
                    try:
                        bookings_data.sort(
                            key=lambda b: min(
                                datetime.fromisoformat(f["departure"]["dateTime"].replace("Z", "+00:00"))
                                for f in b.get("flights", [])
                            )
                        )
                    except Exception as e:
                        logger.warning(f"[cancel_flight] Could not sort bookings: {e}")

                    # Filter top 5 bookings
                    filtered_bookings = bookings_data[:5]

                    # ============================================================
                    # OLD CODE (SEQUENTIAL) - Kept as backup, commented out
                    # Uncomment this if parallel version has issues
                    # ============================================================
                    # detailed_bookings = []
                    #
                    # # Fetch full details for each booking
                    # for booking in filtered_bookings:
                    #     booking_id = booking.get("id")
                    #     if booking_id:
                    #         details = await self.fetch_booking_details(
                    #             booking_id=booking_id,
                    #             lastname=lastname,
                    #             access_token=access_token,
                    #             session_id=session_id,
                    #             base_url=base_url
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

                    card_widget = card_widgets_service.cancel_flight_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang, redirection_base_url=redirection_base_url
                    )
                    logger.info(f"[cancel_flight] Card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه للإلغاء. سيؤدي تحديد الحجز إلى إعادة توجيهك إلى شاشة إدارة الحجز."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below to cancel. Selecting a booking will redirect you to the manage booking screen."

                    return {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to cancel. Selecting a booking will redirect you to the manage booking screen.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                else:  # no recent_bookings
                    # Logic 3: No booking data available, prompt user to get booking first
                    logger.info("[cancel_flight] No booking data available, prompting to get booking first")
                    return {
                        "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke cancel_flight tool to proceed with cancellation."""
                    }

        except Exception as e:
            logger.error(f"[cancel_flight] Error in cancel_flight: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing flight cancellation. Please try again."}


# Create singleton instance
cancel_flight_service = CancelFlightService()
