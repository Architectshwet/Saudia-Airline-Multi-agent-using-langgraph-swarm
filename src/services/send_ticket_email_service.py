import asyncio
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SelectTicketToSendInMailService:
    """Service class for handling select ticket to send in mail operations."""

    def __init__(self):
        self.logger = logger

    async def select_ticket_to_send_in_mail(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Handle select ticket to send in mail request - select flight to send e-ticket.

        Workflow:
        1. Retrieve session variables
        2. If recent_bookings exists: Fetch full details, display multiple bookings card
        3. Else if selected_booking exists: Display single booking card
        4. Else: Prompt to get bookings

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            store = get_store()
            logger.info("[select_ticket_to_send_in_mail] send_ticket_email called")

            selected_booking_str = session_data.get("selected_booking", "")
            recent_bookings_str = session_data.get("recent_bookings", "")
            lastname = session_data.get("lastname", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            channel = session_data.get("channel", "")

            # Check recent_bookings first
            recent_bookings = None
            if recent_bookings_str:
                try:
                    recent_bookings = json.loads(recent_bookings_str)
                except json.JSONDecodeError:
                    logger.error("[select_ticket_to_send_in_mail] Failed to parse recent_bookings")

            if recent_bookings and len(recent_bookings.get("data", [])) > 0:
                # Multiple bookings path
                logger.info("[select_ticket_to_send_in_mail] Multiple bookings found")

                bookings_data = recent_bookings.get("data", [])[:5]

                # Fetch full details
                detailed_bookings = await self._fetch_multiple_booking_details(
                    bookings_data=bookings_data,
                    lastname=lastname,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )

                if not detailed_bookings:
                    return {"next_action": "❌ Unable to fetch booking details. Please try again."}

                # Generate card widget
                card_widget = card_widgets_service.send_ticket_email_multiple_bookings_card_widget(
                    bookings_list=detailed_bookings, lang=lang, lastname=lastname
                )
                logger.info(f"[select_ticket_to_send_in_mail] Multiple bookings card widget: {card_widget}\n\n")

                # Clear recent_bookings from session to prevent stale data
                store = get_store()
                session_data["recent_bookings"] = ""
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لإرسال التذكرة إلى بريدك الإلكتروني."
                else:
                    voice_summary = "Here are your available bookings. Please select one from the options below to send the ticket to your email."

                return {
                    "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to send the ticket to your email.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call send_ticket_to_mail tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # Check selected_booking
            if selected_booking_str:
                try:
                    selected_booking = json.loads(selected_booking_str)
                except json.JSONDecodeError as e:
                    logger.error(f"[select_ticket_to_send_in_mail] JSON parse error: {e}")
                    return {"next_action": "❌ Invalid booking data. Please try again."}

                # Generate card widget
                card_widget = card_widgets_service.send_ticket_email_single_booking_card_widget(
                    booking=selected_booking, lang=lang, lastname=lastname
                )
                logger.info(f"[select_ticket_to_send_in_mail] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لإرسال التذكرة إلى بريدك الإلكتروني."
                else:
                    voice_summary = "I have found your booking. Please select it to send the ticket to your email."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to send the ticket to your email.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call send_ticket_to_mail tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # No booking data
            logger.info("[select_ticket_to_send_in_mail] No booking data available")
            return {
                "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Proceed with select ticket to send mail tool so that user can choose from the bookings"""
            }

        except Exception as e:
            logger.error(f"[select_ticket_to_send_in_mail] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing select ticket request. Please try again."}

    async def _fetch_multiple_booking_details(
        self, bookings_data: list, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> list:
        """Fetch full booking details for multiple bookings."""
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
            #             # Filter ticketed bookings
            #             if booking_details.get("data") and booking_details.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True:
            #                 detailed_bookings.append(booking_details)
            #         else:
            #             logger.warning(f"[select_ticket_to_send_in_mail] Failed to fetch booking {booking_id}")
            #
            # logger.info(f"[select_ticket_to_send_in_mail] Fetched {len(detailed_bookings)} detailed bookings")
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
                        # Filter ticketed bookings
                        if (
                            booking_details.get("data")
                            and booking_details.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                        ):
                            return booking_details
                        return None
                    else:
                        logger.warning(f"[select_ticket_to_send_in_mail] Failed to fetch booking {booking_id}")
                        return None
                except Exception as e:
                    logger.warning(f"[select_ticket_to_send_in_mail] Error fetching booking {booking_id}: {e}")
                    return None

            # Fetch all bookings concurrently using asyncio.gather
            async with httpx.AsyncClient() as client:
                tasks = [fetch_single_booking(booking, client) for booking in bookings_data]
                results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out None values and exceptions
            detailed_bookings = [
                result for result in results if result is not None and not isinstance(result, Exception)
            ]

            logger.info(f"[select_ticket_to_send_in_mail] Fetched {len(detailed_bookings)} detailed bookings")
            return detailed_bookings
            # ============================================================

        except Exception as e:
            logger.error(f"[select_ticket_to_send_in_mail] Error fetching details: {e}")
            logger.error(traceback.format_exc())
            return []

    async def send_ticket_to_mail(
        self, thread_id: str, session_data: dict, pnr: str, lastName: str, lang: str = "English"
    ) -> dict:
        """Send e-ticket to email for a specific booking.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: PNR/booking reference
            lastName: Last name of passenger
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(f"[send_ticket_to_mail] send_ticket_to_mail called for PNR: {pnr}, lastName: {lastName} and lang: {lang}")

            # Get session variables
            base_url = session_data.get("base_url", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            lastName = lastName.title()

            # Clean PNR - remove spaces and dashes
            pnr = pnr.replace(" ", "").replace("-", "")

            logger.info(f"[send_ticket_to_mail] Cleaned PNR: {pnr}, lastName: {lastName}")

            # Call API to send e-ticket (correct endpoint from YAML)
            url = f"{base_url}/notification/communication/internal/send-email"

            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
            }

            # Payload structure from YAML
            payload = {
                "notificationEvent": "eticket",
                "lang": "en-SA",
                "pnr": pnr,
                "lastName": lastName
            }

            # Prepare success and failure messages based on language
            if lang.lower() != "english":
                success_message = "عظيم! لقد تم إرسال تذكرتك الإلكترونية إلى"
                failure_message = "عذرًا، يبدو أن هناك مشكلة أثناء إرسال التذكرة"
            else:
                success_message = "Great! Your e-ticket has been sent to"
                failure_message = "Sorry, There seems to be an issue while sending the ticket."

            logger.info(f"[send_ticket_to_mail] Calling send ticket API: {url}")

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)

                logger.info(f"[send_ticket_to_mail] API response status: {response.status_code}")

                if response.status_code in [200, 201, 202]:
                    # Success - extract email from response
                    try:
                        response_data = response.json()
                        email = response_data.get("data", {}).get("email", "")

                        if email:
                            next_action = f"{success_message} {email}. after that you should simply respond with: Is there anything else I can help you with?. you should not add any additional text or information on your own"
                        else:
                            next_action = f"{success_message} your email. after that you should simply respond with: Is there anything else I can help you with?. you should not add any additional text or information on your own"

                        return {"next_action": next_action}
                    except Exception as e:
                        logger.error(f"[send_ticket_to_mail] Error parsing response: {e}")
                        return {
                            "next_action": f"{success_message} your email. after that you should simply respond with: Is there anything else I can help you with?. you should not add any additional text or information on your own"
                        }
                else:
                    # API call failed
                    logger.error(f"[send_ticket_to_mail] API failed with status: {response.status_code}")
                    logger.info(f"[send_ticket_to_mail] API response: {response.text}")
                    return {
                        "next_action": f"{failure_message} after that you should simply respond with: Is there anything else I can help you with?. you should not add any additional text or information on its own."
                    }

        except httpx.HTTPError as e:
            logger.error(f"[send_ticket_to_mail] HTTP error in send_ticket_to_mail: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while sending the e-ticket. Please try again."}
        except Exception as e:
            logger.error(f"[send_ticket_to_mail] Error in send_ticket_to_mail: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while sending the e-ticket. Please try again."}


# Create singleton instance
select_ticket_to_send_in_mail_service = SelectTicketToSendInMailService()
