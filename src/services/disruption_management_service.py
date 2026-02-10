import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DisruptionManagementService:
    """Service class for handling disruption management operations."""

    def __init__(self):
        self.logger = logger

    async def disruption_management(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Handle disruption management request - check flight status/disruptions.

        Workflow:
        1. Retrieve session variables
        2. If booking_selected == "true": Display single booking card
        3. Else if recent_bookings not empty: Fetch full details, display multiple bookings card
        4. Else: Display single booking card or prompt to get bookings

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info("[disruption_management] disruption_management called")

            selected_booking_str = session_data.get("selected_booking", "")
            recent_bookings_str = session_data.get("recent_bookings", "")
            booking_selected = session_data.get("booking_selected", False)
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            lastname = session_data.get("lastname", "")
            base_url = session_data.get("base_url", "")
            channel = session_data.get("channel", "")

            # Check booking_selected first
            if booking_selected and selected_booking_str:
                # Single booking selected
                logger.info("[disruption_management] booking_selected is true")
                try:
                    selected_booking = json.loads(selected_booking_str)
                except json.JSONDecodeError as e:
                    logger.error(f"[disruption_management] JSON parse error: {e}")
                    return {"next_action": "❌ Invalid booking data. Please try again."}

                # Generate card widget
                card_widget = card_widgets_service.disruption_management_single_booking_card_widget(
                    booking=selected_booking, lang=lang
                )
                logger.info(f"[disruption_management] Single booking card widget: {card_widget}\n\n")

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى اختيار رحلة من الخيارات أدناه للتحقق من الاضطرابات."
                else:
                    voice_summary = "I have found your booking. Please select a flight from the options below to check for disruptions."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select a flight from the options below to check for disruptions.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a flight, call check_disruptions tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # Check recent_bookings
            recent_bookings = None
            if recent_bookings_str:
                try:
                    recent_bookings = json.loads(recent_bookings_str)
                except json.JSONDecodeError:
                    logger.error("[disruption_management] Failed to parse recent_bookings")

            if recent_bookings and len(recent_bookings.get("data", [])) > 0:
                # Multiple bookings path
                logger.info("[disruption_management] Multiple bookings found")

                bookings_data = recent_bookings.get("data", [])[:5]

                # Sort by departure date
                try:
                    bookings_data.sort(
                        key=lambda x: min([f.get("departure", {}).get("dateTime", "") for f in x.get("flights", [])])
                    )
                except Exception as e:
                    logger.warning(f"[disruption_management] Error sorting: {e}")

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
                card_widget = card_widgets_service.disruption_management_multiple_bookings_card_widget(
                    bookings_list=detailed_bookings, lang=lang
                )
                logger.info(f"[disruption_management] Multiple bookings card widget: {card_widget}\n\n")

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجوزات متعددة في حسابك. يرجى اختيار واحد من الخيارات أدناه للتحقق من الاضطرابات."
                else:
                    voice_summary = "I found multiple bookings on your account. Please select one from the options below to check for disruptions."

                return {
                    "next_action": "Tell the user ONLY this: 'I found multiple bookings on your account. Please select one from the options below to check for disruptions.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call check_disruptions tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # No booking data - check if selected_booking exists
            if selected_booking_str:
                try:
                    selected_booking = json.loads(selected_booking_str)
                except json.JSONDecodeError as e:
                    logger.error(f"[disruption_management] JSON parse error: {e}")
                    return {"next_action": "❌ Invalid booking data. Please try again."}

                # Generate card widget
                card_widget = card_widgets_service.disruption_management_single_booking_card_widget(
                    booking=selected_booking, lang=lang
                )
                logger.info(f"[disruption_management] Single booking card widget: {card_widget}\n\n")

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى اختيار رحلة من الخيارات أدناه للتحقق من الاضطرابات."
                else:
                    voice_summary = "I have found your booking. Please select a flight from the options below to check for disruptions."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select a flight from the options below to check for disruptions.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a flight, call check_disruptions tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # No booking data at all
            logger.info("[disruption_management] No booking data available")
            return {
                "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke disruption_management tool to display booking for checking disruption status."""
            }

        except Exception as e:
            logger.error(f"[disruption_management] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "❌ An error occurred while processing disruption management request. Please try again."
            }

    async def _fetch_multiple_booking_details(
        self, bookings_data: list, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> list:
        """Fetch full booking details for multiple bookings."""
        try:
            detailed_bookings = []

            for booking in bookings_data:
                booking_id = booking.get("id", "")
                if not booking_id:
                    continue

                url = f"{base_url}/purchase/orders/{booking_id}"

                headers = {
                    "SAA-session-id": session_id,
                    "x-api-version": "2",
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                }

                params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

                async with httpx.AsyncClient() as client:
                    response = await client.get(url, headers=headers, params=params, timeout=30.0)

                    if response.status_code == 200:
                        booking_details = response.json()
                        # Filter ticketed bookings
                        if (
                            booking_details.get("data")
                            and booking_details.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                        ):
                            detailed_bookings.append(booking_details)
                    else:
                        logger.warning(f"[disruption_management] Failed to fetch booking {booking_id}")

            logger.info(f"[disruption_management] Fetched {len(detailed_bookings)} detailed bookings")
            return detailed_bookings

        except Exception as e:
            logger.error(f"[disruption_management] Error fetching details: {e}")
            logger.error(traceback.format_exc())
            return []

    async def check_disruptions(
        self, thread_id: str, session_data: dict, pnr: str, lastName: str, lang: str = "English"
    ) -> dict:
        """Check flight disruption status for a specific booking.

        Workflow:
        1. Get session variables (base_url, access_token, session_id)
        2. Fetch booking details via API
        3. Check disruption status from response
        4. Return appropriate message or card widget based on status

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: PNR/booking reference
            lastName: Last name of passenger
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(f"[check_disruptions] check_disruptions called for PNR: {pnr}")

            base_url = session_data.get("base_url", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")

            # Fetch booking details
            url = f"{base_url}/purchase/orders/{pnr}"
            headers = {"Authorization": f"Bearer {access_token}", "x-api-version": "2", "SAA-session-id": session_id}
            params = {
                "lastName": lastName,
                "showPlusgrade": "false",
                "showOrderEligibilities": "true",
                "useTest": "true",
                "lang": "en-SA",
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params, timeout=30.0)

                if response.status_code != 200:
                    logger.error(f"[check_disruptions] API error: {response.status_code}")
                    return {"next_action": "❌ Unable to fetch booking details. Please try again."}

                booking_data = response.json()

            # Check disruption status
            status = self._check_disruption_type(booking_data)
            logger.info(f"[check_disruptions] Disruption status: {status}")

            # Get destination
            destination_code = (
                booking_data.get("data", {}).get("air", {}).get("bounds", [{}])[0].get("destinationLocationCode", "")
            )
            destination = ""
            if destination_code:
                destination = (
                    booking_data.get("dictionaries", {})
                    .get("location", {})
                    .get(destination_code, {})
                    .get("cityName", destination_code)
                )

            # Handle different statuses
            if status == "Cancelled":
                return {
                    "next_action": f"Tell the user that their flight to {destination} has been cancelled. Please reach out to our guest care center on +966920022222 for further assistance."
                }

            elif status == "Rescheduled":
                return {
                    "next_action": f"Tell the user that their flight to {destination} has been Rescheduled. Please reach out to our guest care center on +966920022222 for further assistance."
                }

            elif status == "Changed":
                return {
                    "next_action": f"Tell the user that their flight to {destination} has been Delayed/Changed. Please reach out to our guest care center on +966920022222 for further assistance."
                }

            else:  # No Disruptions
                # Clean booking data (filter non-flown flights)
                cleaned_booking = self._clean_booking_data(booking_data)

                if not cleaned_booking:
                    return {"next_action": "❌ No valid booking data found."}

                # Generate card widget
                card_widget = card_widgets_service.check_disruptions_card_widget(booking=cleaned_booking, lang=lang)

                next_action = "Good news! Your flight is on track ✅ Your flight details are shown in the card widget below. If you would like to modify your trip, you can click the 'Manage booking' button to proceed."

                return {"next_action": next_action, "card_widget": card_widget}

        except Exception as e:
            logger.error(f"[check_disruptions] Error in check_disruptions: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while checking flight status. Please try again."}

    def _check_disruption_type(self, booking_data: dict) -> str:
        """Check the disruption type from booking data.

        Args:
            booking_data: Full booking response from API

        Returns:
            str: Status - "Cancelled", "Rescheduled", "Changed", or "No Disruptions"
        """
        try:
            status = "No Disruptions"

            # Check warnings
            warnings = booking_data.get("warnings", [])
            if warnings and len(warnings) > 0:
                warning_title = warnings[0].get("title", "")

                if warning_title == "FLIGHT DISRUPTION HAS OCCURRED: CHECK THE ORDER CONTENT":
                    # Get flight status
                    flight_status = (
                        booking_data.get("data", {})
                        .get("air", {})
                        .get("bounds", [{}])[0]
                        .get("flights", [{}])[0]
                        .get("statusCode")
                    )
                    disruption_status = (
                        booking_data.get("data", {})
                        .get("air", {})
                        .get("bounds", [{}])[0]
                        .get("disruptionStatus", {})
                        .get("originalFlights", [{}])[0]
                        .get("statusCode")
                    )

                    if flight_status == "UN":
                        status = "Cancelled"
                    elif flight_status != "UN" and disruption_status == "UN":
                        status = "Changed"
                    else:
                        status = "Rescheduled"

            return status

        except Exception as e:
            logger.error(f"[check_disruptions] Error checking disruption type: {e}")
            return "No Disruptions"

    def _clean_booking_data(self, booking_data: dict) -> dict:
        """Clean booking data - filter non-flown flights only.

        Args:
            booking_data: Full booking response from API

        Returns:
            dict: Cleaned booking data
        """
        try:
            cleaned = {}

            data = booking_data.get("data", {})
            if not data:
                return cleaned

            # Check if flight is flown
            is_flown = data.get("air", {}).get("bounds", [{}])[0].get("flights", [{}])[0].get("isFlown", False)

            if not is_flown:
                cleaned["id"] = data.get("id", "")
                cleaned["bounds"] = data.get("air", {}).get("bounds", [])
                cleaned["travelers"] = data.get("travelers", [])
                cleaned["contacts"] = data.get("contacts", [])
                cleaned["frequentFlyerCards"] = data.get("frequentFlyerCards", [])
                cleaned["dictionaries"] = booking_data.get("dictionaries", {})

            return cleaned

        except Exception as e:
            logger.error(f"[check_disruptions] Error cleaning booking data: {e}")
            return {}


# Create singleton instance
disruption_management_service = DisruptionManagementService()
