"""
Alfursan Booking Service - Handles Alfursan loyalty program operations for bookings
"""

import json
import traceback
from urllib.parse import quote

import httpx

from src.config.settings import SITECORE_API_KEY
from src.services.card_widgets_service import card_widgets_service
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AlfursanBookingService:
    """Service class for Alfursan booking management operations."""

    def __init__(self):
        """Initialize the Alfursan booking service."""
        self.logger = logger

    # ==========================================================================
    # CHECK IF ALFURSAN IS PRESENT
    # ==========================================================================

    async def check_if_alfursan_present(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """
        Check if Alfursan or any other loyalty program is already associated with the booking.

        Workflow:
        1. Get selected_booking from session
        2. Check if selected_booking is null
           - If null: Return instruction to call get_booking_by_lastname_pnr tool
           - If not null: Continue
        3. Parse selected_booking and check if frequentFlyerCards != ""
           - If alfursan present: Return message about alfursan already present with travelerId, lastname, pnr
           - If not present: Fetch programs from API, create card widget, return next action with card_widget, travelerId, lastname, pnr

        Args:
            thread_id: Thread ID
            session_data: Session data containing selected_booking, lastname, base_url
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action, and conditionally card_widget, travelerId, lastname, pnr
        """
        self.logger.info("[check_if_alfursan_present] Starting alfursan check")
        self.logger.info(f"[check_if_alfursan_present] lang: {lang}")

        try:
            # Get selected_booking from session
            selected_booking_str = session_data.get("selected_booking", "")

            # Check if selected_booking is null or empty
            if not selected_booking_str or selected_booking_str == "null":
                self.logger.info("[check_if_alfursan_present] selected_booking is null, need to get booking")
                return {"next_action": "****CALL get_booking_by_lastname_pnr tool to get the selected booking****"}

            # Parse selected_booking
            try:
                selected_booking = (
                    json.loads(selected_booking_str) if isinstance(selected_booking_str, str) else selected_booking_str
                )
            except json.JSONDecodeError as e:
                self.logger.error(f"[check_if_alfursan_present] Failed to parse selected_booking: {e}")
                return {"next_action": "****CALL get_booking_by_lastname_pnr tool to get the selected booking****"}

            # Get other session variables
            lastname = session_data.get("lastname", "")
            base_url = session_data.get("base_url", "")

            # Extract pnr and travelerId from selected_booking
            pnr = selected_booking.get("id", "")
            travelers = selected_booking.get("travelers", [])
            traveler_id = travelers[0].get("id", "") if travelers else ""

            # Check if alfursan is present
            frequent_flyer_cards = selected_booking.get("frequentFlyerCards", "")
            alfursan_present = "true" if frequent_flyer_cards != "" else "false"

            self.logger.info(f"[check_if_alfursan_present] alfursan_present: {alfursan_present}")

            # If alfursan is present
            if alfursan_present == "true":
                self.logger.info("[check_if_alfursan_present] Alfursan is already present")
                return {
                    "next_action": "Tell user Alfursan is already present. would they like to change? if they say yes then call present_alfursan_program_form tool. If no then ask if is there is anything else user like to do?",
                    "travelerId": traveler_id,
                    "lastname": lastname,
                    "pnr": pnr,
                }

            # If alfursan is not present, fetch programs and create card widget
            self.logger.info("[check_if_alfursan_present] Alfursan not present, fetching programs")

            alfursan_program = []

            # Make HTTP GET request to fetch alfursan programs
            try:
                encoded_api_key = quote(SITECORE_API_KEY, safe="")
                url = f"{base_url}/sitecore/api/layout/render/jss?item=%2Fbooking%2FpassengerDetails&sc_apikey={encoded_api_key}&sc_site=SaudiaWebApp&sc_lang=en-SA&tracking=true"

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(url)
                    status_code = response.status_code

                    self.logger.info(f"[check_if_alfursan_present] HTTP request status: {status_code}")

                    if status_code == 200:
                        body = response.json()

                        # Parse the response to extract program elements
                        program_element = body["sitecore"]["route"]["placeholders"]["jss-main"][0]["placeholders"][
                            "jss-one-column"
                        ][0]["placeholders"]["JssChildComponentPlaceholder"]

                        for i in range(len(program_element)):
                            if program_element[i]["componentName"] == "JssPassengerDetails":
                                for program in program_element[i]["fields"]["selectProgramList"]:
                                    prog = {
                                        "label": program["fields"]["selectProgramValue"]["value"],
                                        "value": program["fields"]["selectProgramKey"]["value"],
                                    }
                                    alfursan_program.append(prog)
                    else:
                        # Use default hardcoded list if API fails
                        self.logger.info("[check_if_alfursan_present] Using default alfursan programs list")
                        alfursan_program = self._get_default_alfursan_programs()

            except Exception as e:
                self.logger.error(f"[check_if_alfursan_present] Error fetching programs: {e}")
                self.logger.error(traceback.format_exc())

                # Use default hardcoded list if exception occurs
                alfursan_program = self._get_default_alfursan_programs()

            # Generate card widget
            card_widget = card_widgets_service.alfursan_program_form_card_widget(
                alfursan_program=alfursan_program, lang=lang
            )

            self.logger.info("[check_if_alfursan_present] Card widget created")

            # Return next action, card widget, and other details
            return {
                "next_action": "Ask the user for Alfursan program they want to enroll in and the their Alfursan ID and then call add_alfursan_to_booking tool",
                "card_widget": card_widget,
                "travelerId": traveler_id,
                "lastname": lastname,
                "pnr": pnr,
            }

        except Exception as e:
            self.logger.error(f"[check_if_alfursan_present] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while checking alfursan status. Please try again."}

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    def _get_default_alfursan_programs(self) -> list:
        """Get default hardcoded list of alfursan programs.

        Returns:
            list: List of alfursan program dictionaries
        """
        return [
            {"label": "Alfursan Miles - SV", "value": "SV"},
            {"label": "Air France - AF", "value": "AF"},
            {"label": "Aeromexico - AM", "value": "AM"},
            {"label": "Aerolineas Argentinas - AR", "value": "AR"},
            {"label": "Italia Trasporto Aereo (ITA) - AZ", "value": "AZ"},
            {"label": "China Airlines Ltd. - CI", "value": "CI"},
            {"label": "Delta Air Lines - DL", "value": "DL"},
            {"label": "Etihad Airways - EY", "value": "EY"},
            {"label": "Garuda Indonesia - GA", "value": "GA"},
            {"label": "Korean Air - KE", "value": "KE"},
            {"label": "KLM Royal Dutch Airlines - KL", "value": "KL"},
            {"label": "Kenya Airways - KQ", "value": "KQ"},
            {"label": "Middle East Airlines - ME", "value": "ME"},
            {"label": "Xiamen Airlines - MF", "value": "MF"},
            {"label": "China Eastern Airlines - MU", "value": "MU"},
            {"label": "China Southern Sky Pearl club - CZ", "value": "CZ"},
            {"label": "TAROM - RO", "value": "RO"},
            {"label": "Aeroflot - SU", "value": "SU"},
            {"label": "Air Europa - UX", "value": "UX"},
            {"label": "Vietnam Airlines - VN", "value": "VN"},
            {"label": "Virgin Atlantic - VS", "value": "VS"},
            {"label": "Scandinavian Airlines (SAS) - SK", "value": "SK"},
        ]

    # ==========================================================================
    # PRESENT ALFURSAN PROGRAM FORM
    # ==========================================================================

    async def present_alfursan_program_form(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """
        Present alfursan program or loyalty program form.

        This method fetches alfursan program options from the API and presents
        a form for the user to select their frequent flyer program and enter
        their program number.

        Args:
            thread_id: Thread ID
            session_data: Session data
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        self.logger.info("[present_alfursan_program_form] Starting alfursan program form presentation")
        self.logger.info(f"[present_alfursan_program_form] lang: {lang}")

        try:
            alfursan_program = []

            # Make HTTP GET request to fetch alfursan programs
            try:
                encoded_api_key = quote(SITECORE_API_KEY, safe="")
                url = f"https://booking-uat.dcloud.saudia.com/sitecore/api/layout/render/jss?item=%2Fbooking%2FpassengerDetails&sc_apikey={encoded_api_key}&sc_site=SaudiaWebApp&sc_lang=en-SA&tracking=true"

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(url)
                    status_code = response.status_code

                    self.logger.info(f"[present_alfursan_program_form] HTTP request status: {status_code}")

                    if status_code == 200:
                        body = response.json()

                        # Parse the response to extract program elements
                        program_element = body["sitecore"]["route"]["placeholders"]["jss-main"][0]["placeholders"][
                            "jss-one-column"
                        ][0]["placeholders"]["JssChildComponentPlaceholder"]

                        for i in range(len(program_element)):
                            if program_element[i]["componentName"] == "JssPassengerDetails":
                                for program in program_element[i]["fields"]["selectProgramList"]:
                                    prog = {
                                        "label": program["fields"]["selectProgramValue"]["value"],
                                        "value": program["fields"]["selectProgramKey"]["value"],
                                    }
                                    alfursan_program.append(prog)
                    else:
                        # Use default hardcoded list if API fails
                        self.logger.info("[present_alfursan_program_form] Using default alfursan programs list")
                        alfursan_program = self._get_default_alfursan_programs()

            except Exception as e:
                self.logger.error(f"[present_alfursan_program_form] Error fetching programs: {e}")
                self.logger.error(traceback.format_exc())

                # Use default hardcoded list if exception occurs
                alfursan_program = self._get_default_alfursan_programs()

            # Generate card widget
            card_widget = card_widgets_service.alfursan_program_form_card_widget(
                alfursan_program=alfursan_program, lang=lang
            )

            self.logger.info("[present_alfursan_program_form] Card widget created")

            # Return next action and card widget
            return {
                "next_action": "Ask the user for Alfursan program they want to enroll in and the their Alfursan ID and then call add_alfursan_to_booking tool",
                "card_widget": card_widget,
            }

        except Exception as e:
            self.logger.error(f"[present_alfursan_program_form] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while presenting alfursan program form. Please try again."}

    # ==========================================================================
    # ADD ALFURSAN TO BOOKING
    # ==========================================================================

    async def add_alfursan_to_booking(
        self,
        thread_id: str,
        session_data: dict,
        alfursan_company_code: str,
        frequent_flyer_number: str,
        lastname: str,
        pnr: str,
        traveler_id: str,
        lang: str = "English",
    ) -> dict:
        """
        Add Alfursan or loyalty program to booking.

        Workflow:
        1. Get access_token and session_id from session
        2. Prepare success message based on language
        3. Make POST request to /purchase/orders/{pnr}/frequent-flyer-cards
        4. Check status code:
           - If 200 or 201: Return success message
           - Else: Return error message

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id
            alfursan_company_code: Alfursan company code (e.g., "SV", "AF", etc.)
            frequent_flyer_number: Frequent flyer card number
            lastname: Last name of the passenger
            pnr: PNR/booking reference number
            traveler_id: Traveler ID
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info("[add_alfursan_to_booking] Starting add alfursan to booking")
        self.logger.info(
            f"[add_alfursan_to_booking] pnr: {pnr}, alfursan_company_code: {alfursan_company_code}, lang: {lang}"
        )

        try:
            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            # Prepare success message based on language
            if lang.lower() != "english":
                success_message = "لقد تم التحقق من صحة التفاصيل الخاصة بك وحفظها بنجاح"
            else:
                success_message = "Your details have been validated and saved successfully "

            self.logger.info("[add_alfursan_to_booking] Making POST request to add alfursan")

            # Make POST request to add alfursan to booking
            url = f"{base_url}/purchase/orders/{pnr}/frequent-flyer-cards"

            headers = {
                "Content-Type": "application/json",
                "x-api-version": "2",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
            }

            params = {"lastName": lastname}

            payload = [
                {
                    "frequentFlyerCard": {
                        "companyCode": alfursan_company_code,
                        "cardNumber": frequent_flyer_number,
                        "travelerId": "PT2",
                    }
                }
            ]

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, params=params, json=payload)
                status_code = response.status_code

                self.logger.info(f"[add_alfursan_to_booking] API response status: {status_code}")

                # Check if status code is 200 or 201 (success)
                if status_code == 200 or status_code == 201:
                    self.logger.info("[add_alfursan_to_booking] Alfursan added successfully")
                    return {"next_action": f"Tell the user explicitly this: {success_message}"}
                else:
                    # API call failed
                    self.logger.error(f"[add_alfursan_to_booking] API failed with status: {status_code}")
                    return {
                        "next_action": "Tell the user there is an issue while adding booking to alfursan program. is there anything else they want to do?"
                    }

        except Exception as e:
            self.logger.error(f"[add_alfursan_to_booking] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "next_action": "Tell theuser there is an issue while adding booking to alfursan program. is there anything else they want to do?"
            }


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
alfursan_booking_service = AlfursanBookingService()
