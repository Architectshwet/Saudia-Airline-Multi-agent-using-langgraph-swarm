import asyncio
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SeatChangeService:
    """Service class for handling seat change operations."""

    def __init__(self):
        self.logger = logger

    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================

    async def seat_change(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Handle seat change request for booking.

        Workflow:
        1. Retrieve session variables (selected_booking, recent_bookings, booking_selected, etc.)
        2. Check if recent_bookings exists and is not empty
        3. If yes: Fetch full booking details for each and display multiple bookings card
        4. If no: Display single booking card based on selected_booking

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(f"[seat_change] seat_change called for thread_id: {thread_id}, lang: {lang}")

            # Get session variables
            selected_booking_str = session_data.get("selected_booking", "")
            recent_bookings_str = session_data.get("recent_bookings", "")
            booking_selected = session_data.get("booking_selected", False)
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            lastname = session_data.get("lastname", "")
            redirection_base_url = session_data.get("redirection_base_url", "")
            base_url = session_data.get("base_url", "")
            channel = session_data.get("channel", "")

            logger.info(
                f"[seat_change] Session data retrieved - booking_selected: {booking_selected}, has_recent_bookings: {bool(recent_bookings_str)}, has_selected_booking: {bool(selected_booking_str)}"
            )

            # Parse recent_bookings if available
            recent_bookings = None
            if recent_bookings_str:
                try:
                    recent_bookings = json.loads(recent_bookings_str)
                except json.JSONDecodeError:
                    logger.error("[seat_change] Failed to parse recent_bookings")
                    recent_bookings = None

            # Check if recent_bookings exists and is not empty
            if recent_bookings and len(recent_bookings.get("data", [])) > 0:
                # Logic: Multiple bookings - fetch full details and display card
                logger.info("[seat_change] Multiple bookings found, fetching full details")

                # Filter and sort bookings (top 5, sorted by departure date)
                bookings_data = recent_bookings.get("data", [])[:5]

                # Sort by departure date
                try:
                    bookings_data.sort(key=lambda x: x.get("flights", [{}])[0].get("departure", {}).get("dateTime", ""))
                except Exception as e:
                    logger.warning(f"[seat_change] Error sorting bookings: {e}")

                # Fetch full booking details for each
                detailed_bookings = await self._fetch_multiple_booking_details(
                    bookings_data=bookings_data,
                    lastname=lastname,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )

                if not detailed_bookings:
                    return {"next_action": "❌ Unable to fetch booking details. Please try again."}

                # Generate card widget for multiple bookings
                card_widget = card_widgets_service.seat_change_multiple_bookings_card_widget(
                    bookings_list=detailed_bookings, lang=lang, redirection_base_url=redirection_base_url
                )

                logger.info(f"[seat_change] Card widget: {card_widget}\n\n")

                # Clear recent_bookings from session to prevent stale data
                store = get_store()
                session_data["recent_bookings"] = ""
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد لمتابعة تغيير المقعد."
                else:
                    voice_summary = "Here are your available bookings. Please select one to proceed with seat change."

                return {
                    "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one to proceed with seat change.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:
                # Logic: Single booking - use selected_booking
                logger.info("[seat_change] Single booking scenario")

                if not selected_booking_str:
                    # No booking data available
                    logger.info("[seat_change] No booking data available")
                    return {
                        "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke seat_change tool to display booking for seat change."""
                    }

                # Parse selected_booking
                try:
                    selected_booking = json.loads(selected_booking_str)
                except json.JSONDecodeError as e:
                    logger.error(f"[seat_change] Failed to parse selected_booking: {e}")
                    return {"next_action": "❌ Invalid booking data. Please try again."}

                # Generate card widget for single booking
                card_widget = card_widgets_service.seat_change_single_booking_card_widget(
                    booking=selected_booking, lang=lang, lastname=lastname, redirection_base_url=redirection_base_url
                )
                logger.info(f"[seat_change] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. انقر فوق تغيير المقعد للمتابعة بتغيير مقعدك."
                else:
                    voice_summary = "I have found your booking. Click on Change Seat to proceed with changing your seat."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Click on Change Seat to proceed with changing your seat.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

        except Exception as e:
            logger.error(f"[seat_change] Error in seat_change: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing seat change request. Please try again."}

    # ==========================================================================
    # PRIVATE HELPER METHODS
    # ==========================================================================

    async def _fetch_multiple_booking_details(
        self, bookings_data: list, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> list:
        """Fetch full booking details for multiple bookings via API iteration.

        Args:
            bookings_data: List of booking summaries
            lastname: Passenger last name
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            list: List of full booking details
        """
        try:
            # ============================================================
            # OLD CODE (SEQUENTIAL) - Kept as backup, commented out
            # Uncomment this if parallel version has issues
            # ============================================================
            # detailed_bookings = []
            #
            # for booking in bookings_data:
            #     booking_id = booking.get("id", "")
            #     if not booking_id:
            #         continue
            #
            #     # Fetch full booking details
            #     url = f"{base_url}/purchase/orders/{booking_id}"
            #
            #     headers = {
            #         "SAA-session-id": session_id,
            #         "x-api-version": "2",
            #         "Authorization": f"Bearer {access_token}",
            #         "Content-Type": "application/json"
            #     }
            #
            #     params = {
            #         "lastName": lastname,
            #         "guestOfficeId": "JEDSV08BB",
            #         "lang": "en-SA"
            #     }
            #
            #     async with httpx.AsyncClient() as client:
            #         response = await client.get(url, headers=headers, params=params, timeout=30.0)
            #
            #         if response.status_code == 200:
            #             booking_details = response.json()
            #             detailed_bookings.append(booking_details)
            #         else:
            #             logger.warning(f"[seat_change] Failed to fetch booking {booking_id}: status {response.status_code}")
            #
            # logger.info(f"[seat_change] Fetched {len(detailed_bookings)} booking details")
            # return detailed_bookings
            # ============================================================

            # ============================================================
            # NEW CODE (PARALLEL) - Fetch all booking details concurrently
            # This reduces fetch time from 15-18s to ~3-4s for 5 bookings
            # ============================================================
            async def fetch_single_booking(booking, client):
                """Helper function to fetch a single booking's details."""
                booking_id = booking.get("id", "")
                if not booking_id:
                    return None

                # Fetch full booking details
                url = f"{base_url}/purchase/orders/{booking_id}"

                headers = {
                    "SAA-session-id": session_id,
                    "x-api-version": "2",
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                }

                params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

                try:
                    response = await client.get(url, headers=headers, params=params, timeout=30.0)

                    if response.status_code == 200:
                        booking_details = response.json()
                        return booking_details
                    else:
                        logger.warning(
                            f"[seat_change] Failed to fetch booking {booking_id}: status {response.status_code}"
                        )
                        return None
                except Exception as e:
                    logger.warning(f"[seat_change] Error fetching booking {booking_id}: {e}")
                    return None

            # Fetch all bookings concurrently using asyncio.gather
            async with httpx.AsyncClient() as client:
                tasks = [fetch_single_booking(booking, client) for booking in bookings_data]
                results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out None values and exceptions
            detailed_bookings = [
                result for result in results if result is not None and not isinstance(result, Exception)
            ]

            logger.info(f"[seat_change] Fetched {len(detailed_bookings)} booking details")
            return detailed_bookings
            # ============================================================

        except Exception as e:
            logger.error(f"[seat_change] Error fetching multiple booking details: {e}")
            logger.error(traceback.format_exc())
            return []


# Create singleton instance
seat_change_service = SeatChangeService()
