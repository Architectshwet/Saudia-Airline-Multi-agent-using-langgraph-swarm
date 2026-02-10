"""
Booking Management Service - Business logic for managing existing bookings
Organized as a class for better maintainability and code organization.
"""

import base64
import hashlib
import hmac
import json
import traceback

import httpx

from src.services.baggage_service import baggage_service
from src.services.cabin_upgrade_service import cabin_upgrade_service
from src.services.cancel_flight_service import cancel_flight_service
from src.services.card_widgets_service import card_widgets_service
from src.services.change_flight_service import change_flight_service
from src.services.checkin_service import checkin_service
from src.services.disruption_management_service import disruption_management_service
from src.services.meal_service import meal_service
from src.services.seat_change_service import seat_change_service
from src.services.send_ticket_email_service import select_ticket_to_send_in_mail_service
from src.services.special_assistance_service import special_assistance_service
from src.services.supervisor_service import supervisor_service
from src.services.update_contact_info_service import update_contact_info_service
from src.state.store import get_session, get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class BookingManagementService:
    """Service class for booking management operations."""

    def __init__(self):
        """Initialize the booking management service."""
        self.logger = logger

    # ==========================================================================
    # PUBLIC METHODS - GET BOOKINGS
    # ==========================================================================

    async def get_bookings(self, thread_id: str, session_data: dict, intent: str = "Others", pnr: str = "") -> dict:
        """Service function to get user bookings.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            intent: User intent
            pnr: Optional PNR for specific booking

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        self.logger.info(f"[get_bookings] Starting for thread {thread_id}, intent: {intent}, pnr: {pnr}")

        # Check if intent is "Others" - escalate to agent
        if intent == "Others":
            self.logger.info("[get_bookings] Intent is Others, escalating to agent")
            return {"next_action": "Tell the user that you are being escalated to the agent."}

        # Get session variables
        find_new_booking = session_data.get("find_new_booking", "")
        logged_in = session_data.get("logged_in", "")
        base_url = session_data.get("base_url", "")
        access_token = session_data.get("access_token", "")
        session_id = session_data.get("session_id", "")
        alfursan_id = session_data.get("alfursan_id", "")
        lastname = session_data.get("lastname", "")
        language = session_data.get("language", "english")
        jwt_token = session_data.get("jwt_token", "")

        # Safety check: If base_url is not set, call initialize_session_and_greet
        if not base_url:
            self.logger.info("[get_bookings] base_url not found, initializing session")
            await supervisor_service.initialize_session_and_greet(
                thread_id=thread_id,
                language=language,
                alfursan_id=alfursan_id,
                jwt_token=jwt_token
            )
            # Retrieve session data again
            store = get_store()
            session_data = await get_session(store, thread_id)
            find_new_booking = session_data.get("find_new_booking", "")
            logged_in = session_data.get("logged_in", "")
            base_url = session_data.get("base_url", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            alfursan_id = session_data.get("alfursan_id", "")
            lastname = session_data.get("lastname", "")
            language = session_data.get("language", "english")
            jwt_token = session_data.get("jwt_token", "")
            self.logger.info("[get_bookings] Session initialized, base_url retrieved")

        # Set generic message based on language
        generic_message = "Sure, I can help you with that"
        if language.lower() != "english":
            generic_message = "بالتأكيد، يمكنني مساعدتك في ذلك"

        store = get_store()

        # Check if find_new_booking is empty
        if not find_new_booking:
            # find_new_booking is empty - proceed with API call
            self.logger.info("[get_bookings] find_new_booking is empty, proceeding with API")

            # Output generic message
            # Then check if PNR is provided
            if pnr:
                # PNR is provided - proceed with searching booking
                self.logger.info(f"[get_bookings] PNR provided: {pnr}")
                return {
                    "next_action": "Proceed with searching a booking based on lastname and booking reference number using the get_booking_by_lastname_pnr tool"
                }

            # Check if user is logged in
            if logged_in:
                # User is logged in - proceed with API call
                self.logger.info("[get_bookings] User is logged in")

                try:
                    # Generate x-v-token
                    self.logger.info("[get_bookings] Generating x-v-token")
                    lastname = lastname.title()
                    x_v_token = self._generate_x_v_token(alfursan_id, lastname)
                    self.logger.info(f"[get_bookings] Generated x-v-token: {x_v_token} and lastname: {lastname}")

                    # Call order-previews API
                    self.logger.info("[get_bookings] Calling order-previews API")
                    url = f"{base_url}/purchase/order-previews"

                    headers = {
                        "Content-Type": "application/json",
                        "x-api-version": "2",
                        "Authorization": f"Bearer {access_token}",
                        "SAA-session-id": session_id,
                        "x-v-token": x_v_token,
                        "platform": "quant",
                    }

                    params = {
                        "frequentFlyerCardNumber": alfursan_id,
                        "companyCode": "SV",
                        "lastName": lastname,
                        "useTest": "true",
                        "lang": "en-SA",
                    }

                    async with httpx.AsyncClient(timeout=30.0) as client:
                        response = await client.get(url, headers=headers, params=params)

                        # Check API response status
                        if response.status_code != 200:
                            self.logger.error(f"[get_bookings] API failed: {response.status_code}")
                            return {
                                "next_action": "Tell the user that there is some problem retrieving the recent bookings."
                            }

                        # Parse and filter bookings by isFlown
                        bookings_data = response.json()
                        all_bookings = bookings_data.get("data", [])
                        recent_bookings_data = []
                        is_flown = "true"

                        for booking in all_bookings:
                            flights = booking.get("flights", [])
                            if flights and len(flights) > 0:
                                if flights[0].get("isFlown") == False:
                                    recent_bookings_data.append(booking)
                                    is_flown = "false"

                        recent_booking_found = len(recent_bookings_data) > 0
                        bookings_data["data"] = recent_bookings_data

                        self.logger.info(f"[get_bookings] Found {len(recent_bookings_data)} active bookings")

                        # Check if all flights have already flown
                        if is_flown != "false":
                            return {
                                "next_action": "Tell the user that the flight is already in air and they cannot add any ancillary support."
                            }

                        # Store recent_bookings in session
                        session_data["recent_bookings"] = json.dumps(bookings_data)

                        # Check if bookings were found
                        if recent_booking_found:
                            # Bookings found - store bookings_response
                            session_data["bookings_response"] = json.dumps(bookings_data)

                            # Get next action based on intent
                            next_action = self._get_next_action_based_on_intent(intent)

                            await set_session(store, thread_id, session_data)
                            return {"next_action": next_action}
                        else:
                            # No bookings found - create card widget
                            card_widget = card_widgets_service.lastname_pnr_input_card_widget(language)

                            await set_session(store, thread_id, session_data)

                            return {
                                "next_action": "Tell the user that there are no bookings. Ask the user if they want to search for a booking by last name and booking reference number using the get_booking_by_lastname_pnr tool",
                                "card_widget": card_widget,
                            }

                except httpx.HTTPError as e:
                    self.logger.error(f"[get_bookings] HTTP error: {e}")
                    self.logger.error(traceback.format_exc())
                    return {"next_action": "Tell the user that there is some problem retrieving the recent bookings."}

                except Exception as e:
                    self.logger.error(f"[get_bookings] Error: {e}")
                    self.logger.error(traceback.format_exc())
                    return {"next_action": "Tell the user that there is some problem retrieving the recent bookings."}

            else:
                # User is not logged in - show card widget
                self.logger.info("[get_bookings] User is not logged in, showing card widget")

                # Create card widget for PNR/lastname search
                card_widget = card_widgets_service.lastname_pnr_input_card_widget(language)
                await set_session(store, thread_id, session_data)

                return {
                    "next_action": "Ask the user if they want to search for a booking by last name and booking reference number and get the booked flight based on last name and booking reference number using the get_booking_by_lastname_pnr tool",
                    "card_widget": card_widget,
                }

        else:
            # find_new_booking is NOT empty - show card widget
            self.logger.info("[get_bookings] find_new_booking is not empty, showing card widget")

            # Create card widget for PNR/lastname search
            card_widget = card_widgets_service.lastname_pnr_input_card_widget(language)
            await set_session(store, thread_id, session_data)

            return {
                "next_action": "Ask the user if they want to search for a booking by last name and booking reference number and get the booked flight based on last name and booking reference number using the get_booking_by_lastname_pnr tool",
                "card_widget": card_widget,
            }

    # ==========================================================================
    # PUBLIC METHODS - GET BOOKING BY LASTNAME AND PNR
    # ==========================================================================

    async def get_booking_by_lastname_pnr(
        self, thread_id: str, session_data: dict, lastname: str, pnr: str, lang: str = "English", intent: str = "Others"
    ) -> dict:
        """Get booking details using lastname and PNR.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lastname: Passenger last name
            pnr: Booking reference number
            lang: Language (English/Arabic)
            intent: User intent

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        self.logger.info(
            f"[get_booking_by_lastname_pnr] Called with lastname: {lastname}, pnr: {pnr}, lang: {lang}, intent: {intent}"
        )

        try:
            store = get_store()

            # Get session variables
            alfursan_id = session_data.get("alfursan_id", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            # Safety check: If base_url is not set, call initialize_session_and_greet
            if not base_url:
                self.logger.info("[get_booking_by_lastname_pnr] base_url not found, initializing session")
                await supervisor_service.initialize_session_and_greet(
                    thread_id=thread_id,
                    language=lang,
                    alfursan_id=alfursan_id,
                    jwt_token=jwt_token
                )
                # Retrieve session data again
                session_data = await get_session(store, thread_id)
                alfursan_id = session_data.get("alfursan_id", "")
                access_token = session_data.get("access_token", "")
                session_id = session_data.get("session_id", "")
                base_url = session_data.get("base_url", "")
                jwt_token = session_data.get("jwt_token", "")
                self.logger.info("[get_booking_by_lastname_pnr] Session initialized, base_url retrieved")

            self.logger.info("[get_booking_by_lastname_pnr] Retrieved session variables")

            lastname = lastname.title()
            # Capitalize first letter of lastname
            # if lastname:
            #   lastname = lastname[0].upper() + lastname[1:] if len(lastname) > 1 else lastname.upper()

            # Clean PNR - remove spaces and dashes
            pnr = pnr.replace(" ", "").replace("-", "")

            self.logger.info(f"[get_booking_by_lastname_pnr] Cleaned lastname: {lastname}, pnr: {pnr}")

            # Call API to get booking
            self.logger.info("[get_booking_by_lastname_pnr] Calling order API")
            url = f"{base_url}/purchase/orders/{pnr}"

            headers = {
                "Content-Type": "application/json",
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "SAA-session-id": session_id,
            }

            params = {
                "lastName": lastname,
                "showPlusgrade": "false",
                "showOrderEligibilities": "true",
                "useTest": "true",
                "lang": "ar-SA" if lang.lower() == "arabic" else "en-SA",
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                status_code = response.status_code

                self.logger.info(f"[get_booking_by_lastname_pnr] API response status: {status_code}")

                if status_code == 200 or status_code == 201:
                    # Parse response
                    selected_booking = response.json()

                    # Check if booking has unflown flights
                    has_unflown = False
                    current_booking = {}
                    selected_profile = []

                    if "data" in selected_booking and "air" in selected_booking["data"]:
                        bounds = selected_booking["data"]["air"].get("bounds", [])

                        for bound in bounds:
                            flights = bound.get("flights", [])
                            for flight in flights:
                                if flight.get("isFlown") == False or "isFlown" not in flight:
                                    has_unflown = True
                                    break
                            if has_unflown:
                                break

                        if has_unflown:
                            # Build current_booking
                            current_booking["id"] = selected_booking["data"].get("id", "")
                            current_booking["bounds"] = selected_booking["data"]["air"].get("bounds", [])
                            current_booking["travelers"] = selected_booking["data"].get("travelers", [])
                            current_booking["contacts"] = selected_booking["data"].get("contacts", [])
                            current_booking["frequentFlyerCards"] = selected_booking["data"].get(
                                "frequentFlyerCards", ""
                            )
                            current_booking["dictionaries"] = selected_booking.get("dictionaries", {})

                            # Build selected_profile
                            travelers = selected_booking["data"].get("travelers", [])
                            for traveler in travelers:
                                # Extract traveler details (simplified version)
                                names = traveler.get("names", [{}])[0] if traveler.get("names") else {}

                                profile = {
                                    "personalInformation": {
                                        "title": names.get("title", ""),
                                        "passengerType": traveler.get("passengerTypeCode", ""),
                                        "firstName": names.get("firstName", ""),
                                        "lastName": names.get("lastName", ""),
                                        "gender": "",
                                        "nationality": "",
                                        "country": "",
                                    },
                                    "contactInformation": {"email": "", "mobilePhone": ""},
                                }
                                selected_profile.append(profile)

                    # Store selected_profiles in session
                    session_data["selected_profiles"] = json.dumps(selected_profile)

                    # Check if booking was found
                    if current_booking:
                        # Booking found - store in session
                        session_data["selected_booking"] = json.dumps(current_booking)
                        session_data["booking_selected"] = True
                        session_data["lastname"] = lastname
                        await set_session(store, thread_id, session_data)

                        self.logger.info("[get_booking_by_lastname_pnr] Booking found and stored")

                        # Return next action based on intent using the helper function
                        next_action = self._get_next_action_based_on_intent(intent)

                        return {"next_action": next_action}
                    else:
                        # Booking not found
                        self.logger.info("[get_booking_by_lastname_pnr] Booking not found")

                        # Set find_new_booking to true
                        session_data["find_new_booking"] = "true"
                        await set_session(store, thread_id, session_data)

                        # Create card widget
                        card_widget = card_widgets_service.booking_not_found_card_widget(lang)

                        next_action = "Selected booking is not found ask the user if they want to try again or talk to an agent and if they choose try again then call get_booking_by_lastname_pnr tool. If the user is going for try again more than 2 time then escalate to an agent"

                        return {"next_action": next_action, "card_widget": card_widget}

                else:
                    # API call failed
                    self.logger.error(f"[get_booking_by_lastname_pnr] API failed with status: {status_code}")

                    # Set find_new_booking to true
                    session_data["find_new_booking"] = "true"
                    await set_session(store, thread_id, session_data)

                    # Create card widget
                    card_widget = card_widgets_service.booking_not_found_card_widget(lang)

                    next_action = "Selected booking is not found ask the user if they want to try again or talk to an agent and if they choose try again then call get_booking_by_lastname_pnr tool. If the user is going for try again more than 2 time then escalate to an agent"

                    return {"next_action": next_action, "card_widget": card_widget}

        except httpx.HTTPError as e:
            self.logger.error(f"[get_booking_by_lastname_pnr] HTTP error: {e}")
            self.logger.error(traceback.format_exc())

            # Set find_new_booking to true
            session_data["find_new_booking"] = "true"
            await set_session(store, thread_id, session_data)

            card_widget = card_widgets_service.booking_not_found_card_widget(lang)
            next_action = "Selected booking is not found ask the user if they want to try again or talk to an agent and if they choose try again then call get_booking_by_lastname_pnr tool. If the user is going for try again more than 2 time then escalate to an agent"

            return {"next_action": next_action, "card_widget": card_widget}

        except Exception as e:
            self.logger.error(f"[get_booking_by_lastname_pnr] Error: {e}")
            self.logger.error(traceback.format_exc())

            # Set find_new_booking to true
            session_data["find_new_booking"] = "true"
            await set_session(store, thread_id, session_data)

            card_widget = card_widgets_service.booking_not_found_card_widget(lang)
            next_action = "Selected booking is not found ask the user if they want to try again or talk to an agent and if they choose try again then call get single booking tool. If the user is going for try again more than 2 time then escalate to an agent"

            return {"next_action": next_action, "card_widget": card_widget}

    # ==========================================================================
    # PUBLIC METHODS - CABIN UPGRADE (Delegated to CabinUpgradeService)
    # ==========================================================================

    async def select_booking_to_upgrade_cabin_class(
        self, thread_id: str, session_data: dict, lang: str = "English"
    ) -> dict:
        """Service function to select a booking for cabin upgrade.

        This method delegates to CabinUpgradeService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await cabin_upgrade_service.select_booking_for_upgrade(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def upgrade_cabin_class(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, lang: str = "English"
    ) -> dict:
        """Service function to upgrade cabin class for a booking.

        This method delegates to CabinUpgradeService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            lastname: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await cabin_upgrade_service.upgrade_cabin_class(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

    # ==========================================================================
    # PUBLIC METHODS - ADD BAGGAGE (Delegated to BaggageService)
    # ==========================================================================

    async def add_baggage(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to add baggage to a booking.

        This method delegates to BaggageService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await baggage_service.add_baggage(thread_id=thread_id, session_data=session_data, lang=lang)

    # ==========================================================================
    # PUBLIC METHODS - CHECK-IN (Delegated to CheckInService)
    # ==========================================================================

    async def check_in(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to check-in for a flight.

        This method delegates to CheckInService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await checkin_service.check_in(thread_id=thread_id, session_data=session_data, lang=lang)

    async def check_checkin_eligibility(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str = "", lang: str = "English"
    ) -> dict:
        """Service function to check if user or flight is eligible for check-in.

        This method delegates to CheckInService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: 6 character PNR or booking reference number
            lastname: Last name of the passenger (optional, uses session if not provided)
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        return await checkin_service.check_checkin_eligibility(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, lang=lang
        )

    async def select_booking_special_assistance(
        self, thread_id: str, session_data: dict, lang: str = "English"
    ) -> dict:
        """Service function to select a booking for special assistance.

        This method delegates to SpecialAssistanceService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await special_assistance_service.select_booking_special_assistance(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def get_special_assistance_services(
        self, thread_id: str, session_data: dict, pnr: str, last_name: str, lang: str = "English"
    ) -> dict:
        """Service function to get available special assistance services.

        This method delegates to SpecialAssistanceService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            last_name: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action, card_widget, and options
        """
        return await special_assistance_service.get_special_assistance_services(
            thread_id=thread_id, session_data=session_data, pnr=pnr, last_name=last_name, lang=lang
        )

    async def add_special_assistance(
        self, thread_id: str, session_data: dict, selected_service_ids: list, pnr: str, last_name: str
    ) -> dict:
        """Service function to add special assistance services to a booking.

        This method delegates to SpecialAssistanceService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            selected_service_ids: List of selected service IDs
            pnr: Booking reference number
            last_name: Passenger last name

        Returns:
            dict: JSON response with next_action
        """
        return await special_assistance_service.add_special_assistance(
            thread_id=thread_id,
            session_data=session_data,
            selected_service_ids=selected_service_ids,
            pnr=pnr,
            last_name=last_name,
        )

    async def cancel_flight(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to cancel a flight.

        This method delegates to CancelFlightService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await cancel_flight_service.cancel_flight(thread_id=thread_id, session_data=session_data, lang=lang)

    async def select_booking_meal(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to select a booking for meal selection.

        This method delegates to MealService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await meal_service.select_booking_meal(thread_id=thread_id, session_data=session_data, lang=lang)

    async def get_meal_options(
        self, thread_id: str, session_data: dict, pnr: str, last_name: str, lang: str = "English"
    ) -> dict:
        """Service function to get available meal options.

        This method delegates to MealService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            last_name: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await meal_service.get_meal_options(
            thread_id=thread_id, session_data=session_data, pnr=pnr, last_name=last_name, lang=lang
        )

    async def add_meal(
        self, thread_id: str, session_data: dict, selected_meal_service_id: str, pnr: str, last_name: str
    ) -> dict:
        """Service function to add meal to booking.

        This method delegates to MealService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            selected_meal_service_id: Service ID of selected meal
            pnr: Booking reference number
            last_name: Passenger last name

        Returns:
            dict: JSON response with next_action
        """
        return await meal_service.add_meal(
            thread_id=thread_id,
            session_data=session_data,
            selected_meal_service_id=selected_meal_service_id,
            pnr=pnr,
            last_name=last_name,
        )

    async def seat_change(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to handle seat change request.

        This method delegates to SeatChangeService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await seat_change_service.seat_change(thread_id=thread_id, session_data=session_data, lang=lang)

    async def disruption_management(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to handle disruption management request.

        This method delegates to DisruptionManagementService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await disruption_management_service.disruption_management(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def check_disruptions(
        self, thread_id: str, session_data: dict, pnr: str, lastName: str, lang: str = "English"
    ) -> dict:
        """Service function to check flight disruption status.

        This method delegates to DisruptionManagementService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: PNR/booking reference
            lastName: Last name of passenger
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await disruption_management_service.check_disruptions(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastName=lastName, lang=lang
        )

    async def select_ticket_to_send_in_mail(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to handle select ticket to send in mail request.

        This method delegates to SendTicketEmailService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        return await select_ticket_to_send_in_mail_service.select_ticket_to_send_in_mail(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def send_ticket_to_mail(
        self, thread_id: str, session_data: dict, pnr: str, lastName: str, lang: str = "English"
    ) -> dict:
        """Service function to send ticket to mail.

        This method delegates to SelectTicketToSendInMailService class.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: PNR/booking reference
            lastName: Last name of passenger
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        return await select_ticket_to_send_in_mail_service.send_ticket_to_mail(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastName=lastName, lang=lang
        )

    # ==========================================================================
    # PRIVATE HELPER METHODS
    # ==========================================================================

    @staticmethod
    def _generate_x_v_token(alfursan_id: str, lastname: str) -> str:
        """Generate x-v-token using HMAC SHA-512.

        Args:
            alfursan_id: AlFursan member ID
            lastname: Passenger last name

        Returns:
            Base64 encoded HMAC-SHA512 hash
        """
        try:
            data = str(alfursan_id) + lastname
            secret_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"

            hmac_hash = hmac.new(secret_key.encode("utf-8"), data.encode("utf-8"), hashlib.sha512)

            hex_digest = hmac_hash.hexdigest()
            x_v_token = base64.b64encode(hex_digest.encode("utf-8")).decode("utf-8")

            logger.info("[_generate_x_v_token] Generated x-v-token")
            return x_v_token

        except Exception as e:
            logger.error(f"Error generating x-v-token: {e}")
            return ""

    @staticmethod
    def _get_next_action_based_on_intent(intent: str) -> str:
        """Get next action based on intent.

        Args:
            intent: User intent string

        Returns:
            Next action instruction string
        """
        intent_actions = {
            "Choose or Add Meal": "ALWAYS call `select_booking_meal` tool.",
            "Add Special Assistance": "ALWAYS call `select_booking_special_assistance` tool.",
            "Check-in": "ALWAYS call `check_in` tool",
            "Change Flight": "ALWAYS call `select_booking_for_change_flight` tool",
            "Cancel Flight": "ALWAYS call `cancel_Flight` tool",
            "Upgrade Cabin Class": "ALWAYS call `select_booking_to_upgrade_cabin_class` tool.",
            "Change Seat": "ALWAYS call `seat_change` tool",
            "Add Baggage": "ALWAYS call `add_baggage` tool.",
            "Request Refund": "ALWAYS call `refund_request` tool.",
            "Check Alfursan Availability": "ALWAYS call `check_if_alfursan_present` tool.",
            "send ticket to email": "ALWAYS call `select_ticket_to_send_in_mail` tool.",
            "Update Contact Information": "ALWAYS call `select_ticket_update_contact_info` tool.",
            "Check Flight Status or Handle Disruption": "ALWAYS call `disruption_management` tool.",
        }

        next_action = intent_actions.get(
            intent, f"NEVER ask the user what to do. Proceed with user's request. The user's request is {intent}"
        )

        return next_action

    # ==========================================================================
    # CHANGE FLIGHT OPERATIONS
    # ==========================================================================

    async def select_booking_for_change_flight(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to select booking for change flight.
        This method delegates to ChangeFlightService class.
        """
        return await change_flight_service.select_booking_for_change_flight(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def check_eligibility_for_change_flight(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, trip_type: str, lang: str = "English"
    ) -> dict:
        """Service function to check eligibility for change flight.
        This method delegates to ChangeFlightService class.
        """
        return await change_flight_service.check_eligibility_for_change_flight(
            thread_id=thread_id, session_data=session_data, pnr=pnr, lastname=lastname, trip_type=trip_type, lang=lang
        )

    async def search_alternative_flights_for_change_flight(
        self,
        thread_id: str,
        session_data: dict,
        trip_details: str,
        trip_type: str,
        selected_air_bound_id: str = "",
        lang: str = "English",
    ) -> dict:
        """Service function to search alternative flights for change flight.
        This method delegates to ChangeFlightService class.
        """
        return await change_flight_service.search_alternative_flights_for_change_flight(
            thread_id=thread_id,
            session_data=session_data,
            trip_details=trip_details,
            trip_type=trip_type,
            selected_air_bound_id=selected_air_bound_id,
            lang=lang,
        )

    async def select_ticket_update_contact_info(
        self, thread_id: str, session_data: dict, lang: str = "English"
    ) -> dict:
        """Service function to select ticket for updating contact info.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.select_ticket_update_contact_info(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def verify_email_sms_card(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Service function to display verification method selection card.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.verify_email_sms_card(
            thread_id=thread_id, session_data=session_data, lang=lang
        )

    async def send_otp(
        self, thread_id: str, session_data: dict, getOtpBy: str, lastname: str, pnr: str, lang: str = "English"
    ) -> dict:
        """Service function to send OTP for updating contact information.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.send_otp(
            thread_id=thread_id, session_data=session_data, getOtpBy=getOtpBy, lastname=lastname, pnr=pnr, lang=lang
        )

    async def verify_otp(self, thread_id: str, session_data: dict, code: str, lang: str = "English") -> dict:
        """Service function to verify OTP for updating contact information.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.verify_otp(
            thread_id=thread_id, session_data=session_data, code=code, lang=lang
        )

    async def select_contact_details_to_update_on_booking(
        self, thread_id: str, session_data: dict, isUserVerified: str, infoToBeUpdated: str, lang: str = "English"
    ) -> dict:
        """Service function to select contact details to update on booking.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.select_contact_details_to_update_on_booking(
            thread_id=thread_id,
            session_data=session_data,
            isUserVerified=isUserVerified,
            infoToBeUpdated=infoToBeUpdated,
            lang=lang,
        )

    async def update_contact_details_on_booking(
        self,
        thread_id: str,
        session_data: dict,
        updatedEmail: str = "",
        updatedPhoneNumber: str = "",
        pnr: str = "",
        lastname: str = "",
    ) -> dict:
        """Service function to update contact details on booking.
        This method delegates to UpdateContactInfoService class.
        """
        return await update_contact_info_service.update_contact_details_on_booking(
            thread_id=thread_id,
            session_data=session_data,
            updatedEmail=updatedEmail,
            updatedPhoneNumber=updatedPhoneNumber,
            pnr=pnr,
            lastname=lastname,
        )


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
booking_management_service = BookingManagementService()
