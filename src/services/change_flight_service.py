"""
Change Flight Service - Handles change flight operations for bookings
"""

import asyncio
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ChangeFlightService:
    """Service class for change flight operations."""

    def __init__(self):
        """Initialize the change flight service."""
        self.logger = logger

    def _convert_minutes_to_time(self, total_minutes: int) -> str:
        """Convert minutes to human-readable time format (e.g., '2hr 30m').

        Args:
            total_minutes: Total duration in minutes

        Returns:
            str: Formatted time string (e.g., '2hr 30m')
        """
        total_duration = int(total_minutes)
        hours = total_duration // 60
        minutes = total_duration % 60
        return f"{hours}hr {minutes}m"

    # ==========================================================================
    # SELECT BOOKING FOR CHANGE FLIGHT
    # ==========================================================================

    async def select_booking_for_change_flight(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """
        Select a booking for change flight.

        Workflow:
        1. Get session variables (recent_bookings, selected_booking, access_token, etc.)
        2. Check if selected_booking is empty:
           - If empty AND recent_bookings is not empty:
             * Make API calls to fetch full booking details for each recent booking
             * Generate multiple bookings card widget
             * Return JSON with next_action and card_widget
           - If empty AND recent_bookings is empty:
             * Return instruction to call get_bookings first
           - If not empty:
             * Generate single booking card widget
             * Return JSON with next_action, card_widget, and trip_type

        Args:
            thread_id: Thread ID
            session_data: Session data containing bookings, access_token, etc.
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action, card_widget (optional), and trip_type (optional)
        """
        self.logger.info("[select_booking_for_change_flight] Starting booking selection")

        try:
            store = get_store()

            # Get session variables
            recent_bookings = session_data.get("recent_bookings", "")
            selected_booking_str = session_data.get("selected_booking", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            lastname = session_data.get("lastname", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")
            bookings_response = session_data.get("bookings_response", "")
            self.logger.info(f"[select_booking_for_change_flight] lastname: {lastname}, lang: {lang}")

            self.logger.info(f"[select_booking_for_change_flight] selected_booking empty: {not selected_booking_str}")
            self.logger.info(f"[select_booking_for_change_flight] recent_bookings empty: {not recent_bookings}")

            # Check if selected_booking is empty
            if not selected_booking_str or selected_booking_str == "":
                # Check if recent_bookings is not empty
                if recent_bookings and recent_bookings != "":
                    # Multiple bookings - need to fetch full details and show card
                    self.logger.info("[select_booking_for_change_flight] Multiple bookings found, fetching details")

                    # Parse recent_bookings
                    recent_bookings_data = (
                        json.loads(recent_bookings) if isinstance(recent_bookings, str) else recent_bookings
                    )

                    # Filter and sort bookings by departure date (take top 5)
                    filtered_data = recent_bookings_data.get("data", [])[:5]

                    # Make API calls to get full booking details for each
                    # ============================================================
                    # OLD CODE (SEQUENTIAL) - Kept as backup, commented out
                    # Uncomment this if parallel version has issues
                    # ============================================================
                    # current_bookings_list = []
                    #
                    # for booking in filtered_data:
                    #     booking_id = booking.get("id")
                    #     try:
                    #         url = f"{base_url}/purchase/orders/{booking_id}"
                    #         headers = {
                    #             "SAA-session-id": session_id,
                    #             "x-api-version": "2",
                    #             "Authorization": f"Bearer {access_token}",
                    #             "Content-Type": "application/json"
                    #         }
                    #         params = {
                    #             "lastName": lastname,
                    #             "guestOfficeId": "JEDSV08BB",
                    #             "lang": "en-SA"
                    #         }
                    #
                    #         async with httpx.AsyncClient(timeout=30.0) as client:
                    #             response = await client.get(url, headers=headers, params=params)
                    #             if response.status_code in [200, 201]:
                    #                 booking_data = response.json()
                    #                 current_bookings_list.append(json.dumps(booking_data))
                    #     except Exception as e:
                    #         self.logger.error(f"[select_booking_for_change_flight] Error fetching booking {booking_id}: {e}")
                    #         continue
                    # ============================================================

                    # ============================================================
                    # NEW CODE (PARALLEL) - Fetch all bookings concurrently
                    # This reduces fetch time from 15-18s to ~3-4s for 5 bookings
                    # ============================================================
                    async def fetch_single_booking(booking, client):
                        """Helper function to fetch a single booking."""
                        booking_id = booking.get("id")
                        try:
                            url = f"{base_url}/purchase/orders/{booking_id}"
                            headers = {
                                "SAA-session-id": session_id,
                                "x-api-version": "2",
                                "Authorization": f"Bearer {access_token}",
                                "Content-Type": "application/json",
                            }
                            params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

                            response = await client.get(url, headers=headers, params=params)
                            if response.status_code in [200, 201]:
                                booking_data = response.json()
                                return json.dumps(booking_data)
                            return None
                        except Exception as e:
                            self.logger.error(
                                f"[select_booking_for_change_flight] Error fetching booking {booking_id}: {e}"
                            )
                            return None

                    # Fetch all bookings concurrently using asyncio.gather
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        tasks = [fetch_single_booking(booking, client) for booking in filtered_data]
                        results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    current_bookings_list = [
                        result for result in results if result is not None and not isinstance(result, Exception)
                    ]
                    # ============================================================

                    # Generate multiple bookings card widget
                    if current_bookings_list:
                        card_widget = card_widgets_service.change_flight_booking_list_card_widget(
                            current_bookings_list=current_bookings_list, lastname=lastname, lang=lang
                        )

                        self.logger.info("[select_booking_for_change_flight] Multiple bookings card created")
                        self.logger.info(f"[select_booking_for_change_flight] Multiple bookings card widget: {card_widget}\n\n")

                        # Log booking count and PNRs
                        pnr_list = []
                        for booking_str in current_bookings_list:
                            try:
                                booking_data = json.loads(booking_str) if isinstance(booking_str, str) else booking_str
                                pnr = booking_data.get("data", {}).get("id", "N/A")
                                pnr_list.append(pnr)
                            except:
                                pnr_list.append("N/A")
                        self.logger.info(
                            f"[select_booking_for_change_flight] 🎫 Found {len(current_bookings_list)} bookings - PNRs: {', '.join(pnr_list)}"
                        )

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة تغيير رحلتك."
                        else:
                            voice_summary = "Here are your available bookings. Please select one from the options below to proceed with changing your flight."

                        return {
                            "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with changing your flight.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call check_eligibility_for_change_flight tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }
                    else:
                        return {"next_action": "No bookings found. Please call get_bookings tool first."}
                else:
                    # No bookings found - ask to call get_bookings
                    self.logger.info("[select_booking_for_change_flight] No bookings found")
                    return {
                        "next_action": "First call the get_bookings tool to get the current bookings then proceed with select_booking_for_change_flight tool"
                    }
            else:
                # Single selected booking - generate single booking card
                self.logger.info("[select_booking_for_change_flight] Single booking selected")

                selected_booking = (
                    json.loads(selected_booking_str) if isinstance(selected_booking_str, str) else selected_booking_str
                )

                # Determine trip type
                bounds = selected_booking.get("bounds", [])
                trip_type = "One-way"
                if len(bounds) == 2:
                    first_bound = bounds[0]
                    second_bound = bounds[1]
                    if first_bound.get("originLocationCode") == second_bound.get(
                        "destinationLocationCode"
                    ) and first_bound.get("destinationLocationCode") == second_bound.get("originLocationCode"):
                        trip_type = "Round"

                # Generate single booking card widget
                card_widget = card_widgets_service.change_flight_single_booking_card_widget(
                    selected_booking=selected_booking, lastname=lastname, lang=lang
                )

                # Store trip_type in session
                session_data["trip_type_change_flight"] = trip_type
                await set_session(store, thread_id, session_data)

                self.logger.info("[select_booking_for_change_flight] Single booking card created")
                self.logger.info(f"[select_booking_for_change_flight] Single booking card widget: {card_widget}\n\n")

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة تغيير رحلتك."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with changing your flight."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with changing your flight.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call check_eligibility_for_change_flight tool.",
                    "card_widget": card_widget,
                    "trip_type": trip_type,
                    "voice_summary": voice_summary,
                }

        except Exception as e:
            self.logger.error(f"[select_booking_for_change_flight] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while selecting booking for change flight. Please try again."}

    # ==========================================================================
    # CHECK ELIGIBILITY FOR CHANGE FLIGHT
    # ==========================================================================

    async def check_eligibility_for_change_flight(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, trip_type: str, lang: str = "English"
    ) -> dict:
        """
        Check eligibility of a booking for change flight.

        Workflow:
        1. Make GET request to /purchase/order-eligibilities endpoint
        2. Check status code:
           - If 200/201: Eligible - make GET request to fetch full booking, store variables, return next action based on trip type
           - Else: Not eligible - return error message

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url
            pnr: 6 character PNR or booking reference number
            lastname: Last name of the passenger
            trip_type: Trip type (One-way or Round)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and trip_type
        """
        self.logger.info("[check_eligibility_for_change_flight] Checking eligibility")

        try:
            store = get_store()

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            # Log PNR and lastname
            self.logger.info(
                f"[check_eligibility_for_change_flight] 📋 PNR: {pnr}, Last Name: {lastname}, trip_type: {trip_type}"
            )

            # Make GET request to check eligibility
            url = f"{base_url}/purchase/order-eligibilities"
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
            }
            params = {
                "guestOfficeId": "JEDSV08AA",
                "lang": "en",
                "useTest": "true",
                "orderId": pnr,
                "targetAction": "cancelAndRefund",
                "lastName": lastname,
            }

            self.logger.info(f"[check_eligibility_for_change_flight] Making GET request to: {url}")

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                status_code = response.status_code

                self.logger.info(f"[check_eligibility_for_change_flight] API response status: {status_code}")

                if status_code in [200, 201]:
                    # Eligible - fetch full booking details
                    self.logger.info("[check_eligibility_for_change_flight] Booking is eligible")

                    # Fetch full booking
                    booking_url = f"{base_url}/purchase/orders/{pnr}"
                    booking_params = {
                        "lastName": lastname,
                        "showPlusgrade": "false",
                        "showOrderEligibilities": "true",
                        "useTest": "true",
                        "lang": "en-SA",
                    }

                    booking_response = await client.get(booking_url, headers=headers, params=booking_params)

                    if booking_response.status_code in [200, 201]:
                        booking_data = booking_response.json()

                        # Extract and store selected_booking, selected_profiles, total_prices
                        selected_booking = self._extract_current_booking(booking_data)
                        selected_profiles = self._extract_selected_profiles(booking_data)
                        total_prices = (
                            booking_data.get("data", {}).get("air", {}).get("prices", {}).get("totalPrices", [])
                        )

                        # Store in session
                        session_data["selected_booking_change_flight"] = json.dumps(selected_booking)
                        session_data["selected_profiles_change_flight"] = json.dumps(selected_profiles)
                        session_data["total_prices_change_flight"] = json.dumps(total_prices)
                        session_data["pnr_change_flight"] = pnr
                        session_data["trip_type_change_flight"] = trip_type
                        await set_session(store, thread_id, session_data)

                        # Generate next action based on trip type
                        if trip_type.startswith("O"):  # One-way
                            next_action = """[SAY_TO_USER]
You can change the origin city, destination city, or travel date and time for your flight.
At least one of these must be changed to proceed. Just tell me, in your own words, what you'd like to change.

[LLM_NOTE - DO NOT REVEAL]
• After the user provides changes, call: search_alternative_flights_for_change_flight tool.
• Ask the user only for city names, never codes. Convert names to city codes internally.
• Tool input format:
  [
    {
      "leg": "outbound",
      "origin_city_code": "",
      "destination_city_code": "",
      "travel_date_time": "YYYY-MM-DDTHH:MM:SS.sss"
    }
  ]
• Keep all keys. If the user hasn't provided a value, leave it as an empty string. Don't assume them.
• Never copy or assume existing booking values PLEASE PLEASE — only fill fields explicitly provided by the user otherwise keep them empty string.
• Do NOT ask the user to provide JSON. Parse their natural language into the structure above."""
                        else:  # Round-trip
                            next_action = """[SAY_TO_USER]
You can change the time for either the outbound leg or the inbound leg.
Please note that you cannot change both at the same time. Just tell me which leg you would like to update.

[LLM_NOTE - DO NOT REVEAL]
• The user is RESTRICTED to changing the time for ONLY ONE leg (either outbound OR inbound).
• If the user provides times for both, ask them to pick only one leg to change first.
• After the user provides the change for a single leg, call: search_alternative_flights_for_change_flight tool.
• Tool input format:
[
    {
      "leg": "outbound",
      "origin_city_code": "",
      "destination_city_code": "",
      "travel_date_time": "YYYY-MM-DDTHH:MM:SS.sss"
    },
    {
      "leg": "inbound",
      "origin_city_code": "",
      "destination_city_code": "",
      "travel_date_time": "YYYY-MM-DDTHH:MM:SS.sss"
    }
]

• Fill 'travel_date_time' ONLY for the leg the user explicitly chose to change.
• Leave the 'travel_date_time' for the unselected leg as an empty string.
• Keep all 'origin_city_code' and 'destination_city_code' fields as empty strings.
• Never copy or assume existing booking values PLEASE PLEASE — only fill fields explicitly provided by the user otherwise keep them empty string.
• Do NOT ask the user to provide JSON. Parse their natural language into the structure above."""

                        return {"next_action": next_action, "trip_type": trip_type}
                    else:
                        return {"next_action": "Error fetching booking details. Please try again."}
                else:
                    # Not eligible - parse error message
                    response_data = response.json()
                    error_message = response_data.get("details", [{}])[0].get("message", "") or response_data.get(
                        "message", "Error fetching the booking details."
                    )

                    self.logger.error(f"[check_eligibility_for_change_flight] Not eligible: {error_message}")
                    return {
                        "next_action": f"Mention the exact error message to the user. The error message is {error_message}"
                    }

        except Exception as e:
            self.logger.error(f"[check_eligibility_for_change_flight] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while checking eligibility for change flight. Please try again."}

    def _extract_current_booking(self, booking_data: dict) -> dict:
        """Extract current booking data from API response."""
        current_booking = {}

        try:
            if booking_data.get("data"):
                data = booking_data["data"]
                air = data.get("air", {})
                bounds = air.get("bounds", [])

                # Check if there are unflown flights
                has_unflown = any(
                    flight.get("isFlown") == False or "isFlown" not in flight
                    for bound in bounds
                    for flight in bound.get("flights", [])
                )

                if has_unflown:
                    current_booking["id"] = data.get("id")
                    current_booking["bounds"] = bounds
                    current_booking["travelers"] = data.get("travelers", [])
                    current_booking["contacts"] = data.get("contacts", [])
                    current_booking["frequentFlyerCards"] = data.get("frequentFlyerCards", "")
                    current_booking["dictionaries"] = booking_data.get("dictionaries", {})
        except Exception as e:
            self.logger.error(f"[_extract_current_booking] Error: {e}")

        return current_booking

    def _extract_selected_profiles(self, booking_data: dict) -> list:
        """Extract selected profiles from booking data."""
        selected_profiles = []

        try:
            if booking_data.get("data") and booking_data["data"].get("travelers"):
                travelers = booking_data["data"]["travelers"]

                for traveler in travelers:
                    # Extract name
                    names = traveler.get("names", [{}])[0] if traveler.get("names") else {}

                    # Extract passport details
                    regulatory_details = traveler.get("regulatoryDetails", [])
                    passport_data = next(
                        (
                            r
                            for r in regulatory_details
                            if r.get("regulatoryDocument", {}).get("documentType") == "passport"
                        ),
                        None,
                    )
                    passport = passport_data.get("regulatoryDocument", {}) if passport_data else {}

                    # Extract gender
                    gender = passport.get("gender", "") or traveler.get("gender", "")
                    if gender:
                        gender = gender[0].upper()

                    # Extract airline code
                    airline_code = ""
                    if booking_data["data"].get("air", {}).get("bounds"):
                        bounds = booking_data["data"]["air"]["bounds"]
                        if bounds and bounds[0].get("flights"):
                            airline_code = bounds[0]["flights"][0].get("marketingAirlineCode", "")

                    # Extract contacts
                    all_contacts = booking_data["data"].get("contacts", [])

                    def find_contact(contact_type):
                        contact = next(
                            (
                                c
                                for c in all_contacts
                                if c.get("contactType") == contact_type
                                and traveler.get("id") in c.get("travelerIds", [])
                            ),
                            None,
                        )
                        if not contact:
                            contact = next(
                                (
                                    c
                                    for c in all_contacts
                                    if c.get("contactType") == contact_type and not c.get("travelerIds")
                                ),
                                None,
                            )
                        return contact or {}

                    email_obj = find_contact("Email")
                    phone_obj = find_contact("Phone")

                    mobile_phone = ""
                    if phone_obj.get("number"):
                        country_ext = phone_obj.get("countryPhoneExtension", "")
                        mobile_phone = f"+{country_ext}{phone_obj['number']}" if country_ext else phone_obj["number"]

                    profile = {
                        "personalInformation": {
                            "title": names.get("title", ""),
                            "passengerType": traveler.get("passengerTypeCode", ""),
                            "firstName": names.get("firstName", ""),
                            "lastName": names.get("lastName", ""),
                            "dateOfBirth": passport.get("birthDate", ""),
                            "gender": gender,
                            "nationality": passport.get("nationalityCode", ""),
                            "country": passport.get("issuanceCountryCode", ""),
                            "passportNumber": passport.get("number", ""),
                            "expiryDate": passport.get("expiryDate", ""),
                            "issuanceCountryCode": passport.get("issuanceCountryCode", ""),
                        },
                        "contactInformation": {"email": email_obj.get("address", ""), "mobilePhone": mobile_phone},
                        "airlineCode": airline_code,
                        "customerId": "",
                        "accountNumber": "",
                        "isElmVerified": False,
                        "isPassportAvailable": bool(passport.get("number")),
                        "isPassportElmVerfied": bool(passport.get("number")),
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
                                "nearerExpiryDetail": {"expiryAmount": 0, "expiryDate": 0, "expiryCurrencyCode": "SAR"},
                                "isWalletCreated": False,
                                "isWalletBlocked": False,
                                "govGRCorporateCode": None,
                            }
                        },
                    }

                    selected_profiles.append(profile)
        except Exception as e:
            self.logger.error(f"[_extract_selected_profiles] Error: {e}")

        return selected_profiles

    # ==========================================================================
    # SEARCH ALTERNATIVE FLIGHTS FOR CHANGE FLIGHT
    # ==========================================================================

    async def search_alternative_flights_for_change_flight(
        self,
        thread_id: str,
        session_data: dict,
        trip_details: str,
        trip_type: str,
        selected_air_bound_id: str = "",
        lang: str = "English",
    ) -> dict:
        """
        Search alternative flights for change flight.

        Workflow:
        1. Get session variables (access_token, session_id, selected_booking, pnr_change_flight, lastname, base_url, etc.)
        2. Preprocess trip_details to extract outbound/inbound info and determine is_change_bound
        3. Check tripType:
           - If One-way: Create payload, make API call
           - If Round-trip:
             - Check selectedAirBoundId:
               - If empty: Outbound (boundId="1"), make API call
               - If not empty: Inbound (boundId="2"), get air_bound_cart, make API call
        4. Set booking_intent to "manage_booking"
        5. Make POST to /airsearch/search/air-bound-exchanges
        6. If successful (201):
           - Parse response and extract flight options (top 5)
           - Fetch airlines data
           - Generate card widget
           - Set flights in session
           - Return card widget and next action
        7. If failed: Return error message

        Args:
            thread_id: Thread ID
            session_data: Session data
            trip_details: JSON string with trip details array
            trip_type: Trip type (One-way or Round)
            selected_air_bound_id: Selected air bound ID (for round trip inbound)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        self.logger.info("[search_alternative_flights_for_change_flight] Searching alternative flights")
        self.logger.info(
            f"[search_alternative_flights_for_change_flight] trip_type: {trip_type}, selected_air_bound_id: {selected_air_bound_id}"
        )

        try:
            store = get_store()

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            selected_booking_str = session_data.get("selected_booking_change_flight", "")
            pnr = session_data.get("pnr_change_flight", "")
            lastname = session_data.get("lastname", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")
            channel = session_data.get("channel", "web")

            # Parse trip_details
            trip_details_array = json.loads(trip_details) if isinstance(trip_details, str) else trip_details

            # Preprocess trip details to extract outbound/inbound info
            preprocessed_data = self._preprocess_trip_details(trip_details_array, trip_type)
            processed_trip_details = preprocessed_data["trip_details"]
            is_change_bound = preprocessed_data["is_change_bound"]

            self.logger.info(f"[search_alternative_flights_for_change_flight] is_change_bound: {is_change_bound}")

            # Set booking_intent
            session_data["booking_intent"] = "manage_booking"
            await set_session(store, thread_id, session_data)

            # Determine which payload to create based on trip type and selected_air_bound_id
            if trip_type.startswith("O"):  # One-way
                # Create One-way payload
                payload = self._create_oneway_payload(selected_booking_str, trip_details_array, pnr)

                # Make API call
                url = f"{base_url}/airsearch/search/air-bound-exchanges"
                params = {"lastName": lastname, "guestOfficeId": "JEDSV08AA", "language": "en", "useTest": "true"}
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}",
                    "SAA-session-id": session_id,
                    "x-api-version": "2",
                }

                self.logger.info(f"[search_alternative_flights_for_change_flight] Making One-way API call to: {url}")

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(url, headers=headers, params=params, json=json.loads(payload))
                    status_code = response.status_code

                    if status_code == 201:
                        # Store response
                        session_data["air_bounds_response_change_flight"] = response.text
                        await set_session(store, thread_id, session_data)

                        # Process response and generate card widget
                        return await self._process_flight_options(
                            response.text, lang, redirection_base_url, channel, thread_id, session_data, store
                        )
                    else:
                        # Error
                        error_data = response.json()
                        error_message = error_data.get("details", [{}])[0].get("message", "") or error_data.get(
                            "message", "Error fetching the flights in this route."
                        )
                        return {
                            "next_action": f"Mention the exact error message to the user. The error message is {error_message}"
                        }

            else:  # Round-trip
                # Check if selectedAirBoundId is empty
                if not selected_air_bound_id or selected_air_bound_id == "":
                    # Outbound leg
                    payload = self._create_roundtrip_outbound_payload(
                        selected_booking_str, processed_trip_details, pnr, is_change_bound
                    )

                    # Make API call
                    url = f"{base_url}/airsearch/search/air-bound-exchanges"
                    params = {"lastName": lastname, "guestOfficeId": "JEDSV08AA", "language": "en", "useTest": "true"}
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {access_token}",
                        "SAA-session-id": session_id,
                        "x-api-version": "2",
                    }

                    self.logger.info(
                        f"[search_alternative_flights_for_change_flight] Making Round-trip outbound API call to: {url}"
                    )

                    async with httpx.AsyncClient(timeout=30.0) as client:
                        response = await client.post(url, headers=headers, params=params, json=json.loads(payload))
                        status_code = response.status_code

                        if status_code == 201:
                            # Store response
                            session_data["air_bounds_response_change_flight"] = response.text

                            # Process response and generate card widget
                            result = await self._process_flight_options(
                                response.text, lang, redirection_base_url, channel, thread_id, session_data, store
                            )

                            # Set outbound as DONE
                            session_data["outbound_change_flight"] = "DONE"
                            await set_session(store, thread_id, session_data)

                            return result
                        else:
                            # Error
                            error_data = response.json()
                            error_message = error_data.get("details", [{}])[0].get("message", "") or error_data.get(
                                "message", "Error fetching the flights in this route."
                            )
                            return {
                                "next_action": f"Mention the exact error message to the user. The error message is {error_message}"
                            }
                else:
                    # Inbound leg - need air_bound_cart
                    air_bound_cart = session_data.get("air_bound_cart", "")

                    # Parse trip_details differently for inbound
                    trip_details_for_inbound = {"trip_details": trip_details_array}

                    payload = self._create_roundtrip_inbound_payload(
                        selected_booking_str, trip_details_for_inbound, pnr, air_bound_cart
                    )

                    # Make API call
                    url = f"{base_url}/airsearch/search/air-bound-exchanges"
                    params = {"lastName": lastname, "guestOfficeId": "JEDSV08AA", "language": "en", "useTest": "true"}
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {access_token}",
                        "SAA-session-id": session_id,
                        "x-api-version": "2",
                    }

                    self.logger.info(
                        f"[search_alternative_flights_for_change_flight] Making Round-trip inbound API call to: {url}"
                    )

                    async with httpx.AsyncClient(timeout=30.0) as client:
                        response = await client.post(url, headers=headers, params=params, json=json.loads(payload))
                        status_code = response.status_code

                        if status_code == 201:
                            # Store response
                            session_data["air_bounds_response_change_flight"] = response.text
                            await set_session(store, thread_id, session_data)

                            # Process response and generate card widget
                            return await self._process_flight_options(
                                response.text, lang, redirection_base_url, channel, thread_id, session_data, store
                            )
                        else:
                            # Error
                            error_data = response.json()
                            error_message = error_data.get("details", [{}])[0].get("message", "") or error_data.get(
                                "message", "Error fetching the flights in this route."
                            )
                            return {
                                "next_action": f"Mention the exact error message to the user. The error message is {error_message}"
                            }

        except Exception as e:
            self.logger.error(f"[search_alternative_flights_for_change_flight] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while searching alternative flights. Please try again."}

    def _preprocess_trip_details(self, trip_details_array: list, trip_type: str) -> dict:
        """Preprocess trip details to extract outbound/inbound info."""
        try:
            outbound = trip_details_array[0] if len(trip_details_array) > 0 else {}
            inbound = trip_details_array[1] if len(trip_details_array) > 1 else {}

            # Extract and normalize values
            def normalize(v):
                return (v or "").strip().upper()

            oo = normalize(outbound.get("origin_city_code", ""))
            od = normalize(outbound.get("destination_city_code", ""))
            io = normalize(inbound.get("origin_city_code", ""))
            id_code = normalize(inbound.get("destination_city_code", ""))

            # Determine is_change_bound
            is_change_bound = ""
            if outbound.get("travel_date_time"):
                is_change_bound = "1"
            elif inbound.get("travel_date_time"):
                is_change_bound = "2"

            # Build result based on trip type
            if trip_type == "Multi-city":
                connection_point = od or io
                result = {
                    "outbound_origin": oo,
                    "outbound_destination": connection_point,
                    "outbound_date_time": outbound.get("travel_date_time", ""),
                    "inbound_origin": connection_point,
                    "inbound_destination": id_code,
                    "inbound_date_time": inbound.get("travel_date_time", ""),
                }
            else:
                origin = oo or id_code
                destination = od or io
                result = {
                    "outbound_origin": origin,
                    "outbound_destination": destination,
                    "outbound_date_time": outbound.get("travel_date_time", ""),
                    "inbound_origin": destination,
                    "inbound_destination": origin,
                    "inbound_date_time": inbound.get("travel_date_time", ""),
                }

            return {"trip_details": result, "is_change_bound": is_change_bound}
        except Exception as e:
            self.logger.error(f"[_preprocess_trip_details] Error: {e}")
            return {"trip_details": {}, "is_change_bound": ""}

    def _create_oneway_payload(self, selected_booking_str: str, trip_details_array: list, pnr: str) -> str:
        """Create payload for One-way flight search."""
        try:
            selected_booking = json.loads(selected_booking_str) if selected_booking_str else {}
            trip_details = trip_details_array[0] if len(trip_details_array) > 0 else {}

            # Get original booking info
            bounds = selected_booking.get("bounds", [])
            origin_city_code = bounds[0].get("originLocationCode", "") if bounds else ""
            destination_city_code = bounds[0].get("destinationLocationCode", "") if bounds else ""

            # Get original departure time
            first_flight_id = bounds[0].get("flights", [{}])[0].get("id", "") if bounds else ""
            raw_date_time = (
                selected_booking.get("dictionaries", {})
                .get("flight", {})
                .get(first_flight_id, {})
                .get("departure", {})
                .get("dateTime", "")
            )
            original_departure_time = raw_date_time.split("+")[0] if raw_date_time else ""

            # Get cabin class
            cabin_class_map = {"eco": "ATCECO", "business": "ATCBUS", "first": "ATCFIRST"}
            cabin = bounds[0].get("flights", [{}])[0].get("cabin", "eco") if bounds else "eco"
            fare_family_code = cabin_class_map.get(cabin, "ATCECO")

            payload = {
                "region": "KSA",
                "orderId": pnr,
                "commercialFareFamilies": [fare_family_code],
                "itineraries": [
                    {
                        "originLocationCode": trip_details.get("origin_city_code") or origin_city_code,
                        "destinationLocationCode": trip_details.get("destination_city_code") or destination_city_code,
                        "departureDateTime": trip_details.get("travel_date_time") or original_departure_time,
                        "action": "change",
                        "boundId": "1",
                    }
                ],
                "selectedBoundId": "",
                "fromRegion": "KSA",
                "toRegion": "KSA",
                "searchPreferences": {"showSoldOut": False},
            }

            return json.dumps(payload)
        except Exception as e:
            self.logger.error(f"[_create_oneway_payload] Error: {e}")
            return "{}"

    def _create_roundtrip_outbound_payload(
        self, selected_booking_str: str, processed_trip_details: dict, pnr: str, is_change_bound: str
    ) -> str:
        """Create payload for Round-trip outbound flight search."""
        try:
            selected_booking = json.loads(selected_booking_str) if selected_booking_str else {}

            # Get original booking info
            bounds = selected_booking.get("bounds", [])
            origin_city_code = bounds[0].get("originLocationCode", "") if bounds else ""
            destination_city_code = bounds[0].get("destinationLocationCode", "") if bounds else ""

            # Get original departure time
            first_flight_id = bounds[0].get("flights", [{}])[0].get("id", "") if bounds else ""
            raw_date_time = (
                selected_booking.get("dictionaries", {})
                .get("flight", {})
                .get(first_flight_id, {})
                .get("departure", {})
                .get("dateTime", "")
            )
            original_departure_time = raw_date_time.split("+")[0] if raw_date_time else ""

            # Get cabin class
            cabin_class_map = {"eco": "ATCECO", "business": "ATCBUS", "first": "ATCFIRST"}
            cabin = bounds[0].get("flights", [{}])[0].get("cabin", "eco") if bounds else "eco"
            fare_family_code = cabin_class_map.get(cabin, "ATCECO")

            payload = {
                "region": "KSA",
                "orderId": pnr,
                "commercialFareFamilies": [fare_family_code],
                "itineraries": [
                    {
                        "originLocationCode": processed_trip_details.get("outbound_origin") or origin_city_code,
                        "destinationLocationCode": processed_trip_details.get("outbound_destination")
                        or destination_city_code,
                        "departureDateTime": processed_trip_details.get("outbound_date_time")
                        or original_departure_time,
                        "action": "change",
                        "boundId": is_change_bound,
                    }
                ],
                "selectedBoundId": "",
                "fromRegion": "KSA",
                "toRegion": "KSA",
                "searchPreferences": {"showSoldOut": False},
            }

            return json.dumps(payload)
        except Exception as e:
            self.logger.error(f"[_create_roundtrip_outbound_payload] Error: {e}")
            return "{}"

    def _create_roundtrip_inbound_payload(
        self, selected_booking_str: str, trip_details_data: dict, pnr: str, air_bound_cart: str
    ) -> str:
        """Create payload for Round-trip inbound flight search."""
        try:
            selected_booking = json.loads(selected_booking_str) if selected_booking_str else {}
            trip_details_array = trip_details_data.get("trip_details", [])
            trip_details = trip_details_array[0] if len(trip_details_array) > 0 else {}

            # Parse air_bound_cart
            air_bound_cart_data = json.loads(air_bound_cart) if isinstance(air_bound_cart, str) else air_bound_cart
            air_bound_cart_id = (
                air_bound_cart_data[0] if isinstance(air_bound_cart_data, list) and air_bound_cart_data else ""
            )

            # Get original booking info
            bounds = selected_booking.get("bounds", [])
            origin_city_code = bounds[0].get("originLocationCode", "") if bounds else ""
            destination_city_code = bounds[0].get("destinationLocationCode", "") if bounds else ""

            # Get original departure time
            first_flight_id = bounds[0].get("flights", [{}])[0].get("id", "") if bounds else ""
            raw_date_time = (
                selected_booking.get("dictionaries", {})
                .get("flight", {})
                .get(first_flight_id, {})
                .get("departure", {})
                .get("dateTime", "")
            )
            original_departure_time = raw_date_time.split("+")[0] if raw_date_time else ""

            # Get cabin class
            cabin_class_map = {"eco": "ATCECO", "business": "ATCBUS", "first": "ATCFIRST"}
            cabin = bounds[0].get("flights", [{}])[0].get("cabin", "eco") if bounds else "eco"
            fare_family_code = cabin_class_map.get(cabin, "ATCECO")

            payload = {
                "region": "KSA",
                "orderId": pnr,
                "commercialFareFamilies": [fare_family_code],
                "itineraries": [
                    {
                        "originLocationCode": trip_details.get("outbound_origin") or origin_city_code,
                        "destinationLocationCode": trip_details.get("outbound_destination") or destination_city_code,
                        "departureDateTime": trip_details.get("outbound_date_time") or original_departure_time,
                        "action": "change",
                        "boundId": "2",
                    }
                ],
                "selectedBoundId": air_bound_cart_id,
                "fromRegion": "KSA",
                "toRegion": "KSA",
                "searchPreferences": {"showSoldOut": False},
            }

            return json.dumps(payload)
        except Exception as e:
            self.logger.error(f"[_create_roundtrip_inbound_payload] Error: {e}")
            return "{}"

    async def _process_flight_options(
        self,
        response_body: str,
        lang: str,
        redirection_base_url: str,
        channel: str,
        thread_id: str,
        session_data: dict,
        store,
    ) -> dict:
        """Process flight options from API response and generate card widget."""
        try:
            # Parse response
            results = json.loads(response_body)
            data_dict = results.get("dictionaries", {})
            air_bound_groups = results.get("data", {}).get("airBoundExchangeGroups", [])

            # Extract flight options (top 5)
            flight_options = []

            for idx, offer in enumerate(air_bound_groups[:5]):
                selected_flight = offer.get("airBounds", [{}])[0]
                bound_details = offer.get("boundDetails", {})

                total_price_info = selected_flight.get("prices", {}).get("totalPrices", [{}])[0]
                currency_code = total_price_info.get("currencyCode", "SAR")
                currency_meta = data_dict.get("currency", {}).get(currency_code, {"decimalPlaces": 2})

                # Calculate price
                amount = float(total_price_info.get("total", 0)) / (10 ** currency_meta.get("decimalPlaces", 2))

                # Build journey
                journey = {
                    "id": idx + 1,
                    "duration": self._convert_minutes_to_time(bound_details.get("duration", 0)),
                    "priceDetails": {"amount": f"{amount:.2f}", "currency": currency_code},
                    "travelClass": selected_flight.get("availabilityDetails", [{}])[0].get("cabin", ""),
                    "segments": [],
                }

                # Build segments
                for segment in bound_details.get("segments", []):
                    flight_id = segment.get("flightId", "")
                    flight_details = data_dict.get("flight", {}).get(flight_id, {})

                    departure_code = flight_details.get("departure", {}).get("locationCode", "")
                    arrival_code = flight_details.get("arrival", {}).get("locationCode", "")

                    # Parse date times
                    from datetime import datetime

                    dep_dt_str = flight_details.get("departure", {}).get("dateTime", "")
                    arr_dt_str = flight_details.get("arrival", {}).get("dateTime", "")

                    try:
                        dep_dt = datetime.fromisoformat(dep_dt_str.replace("Z", "+00:00"))
                        arr_dt = datetime.fromisoformat(arr_dt_str.replace("Z", "+00:00"))
                    except:
                        dep_dt = datetime.now()
                        arr_dt = datetime.now()

                    segment_info = {
                        "duration": self._convert_minutes_to_time(flight_details.get("duration", 0)),
                        "departureDateTime": dep_dt_str,
                        "arrivalDateTime": arr_dt_str,
                        "departureCityCode": departure_code,
                        "arrivalCityCode": arrival_code,
                        "flightNumber": f"{flight_details.get('marketingAirlineCode', '')}{flight_details.get('marketingFlightNumber', '')}",
                        "departureCityName": data_dict.get("location", {}).get(departure_code, {}).get("cityName", ""),
                        "arrivalCityName": data_dict.get("location", {}).get(arrival_code, {}).get("cityName", ""),
                        "departureAirportName": data_dict.get("location", {})
                        .get(departure_code, {})
                        .get("airportName", ""),
                        "arrivalAirportName": data_dict.get("location", {})
                        .get(arrival_code, {})
                        .get("airportName", ""),
                        "departureAirportTerminal": flight_details.get("departure", {}).get("terminal", "NA"),
                        "arrivalAirportTerminal": flight_details.get("arrival", {}).get("terminal", "NA"),
                        "layoverDuration": segment.get("connectionTime", 0) // 60,
                        "carrierName": data_dict.get("airline", {}).get(
                            flight_details.get("operatingAirlineCode", ""), ""
                        ),
                        "carrierCode": flight_details.get("operatingAirlineCode", ""),
                        "departureDate": dep_dt.strftime("%b %d, %Y"),
                        "departureTime": dep_dt.strftime("%H:%M"),
                        "arrivalDate": arr_dt.strftime("%b %d, %Y"),
                        "arrivalTime": arr_dt.strftime("%H:%M"),
                    }

                    journey["segments"].append(segment_info)

                flight_options.append(journey)

            # Fetch airlines data (same as search_flight_service.py)
            airlines_list = []
            try:
                airlines_url = f"{redirection_base_url}/api/Common/GetAirlines"
                params = {"theme": "Green", "lang": "en-SA"}
                async with httpx.AsyncClient(timeout=30.0) as client:
                    airlines_response = await client.get(airlines_url, params=params)
                    if airlines_response.status_code == 200:
                        airlines_data = airlines_response.json()
                        airlines_list = airlines_data if isinstance(airlines_data, list) else []
                        self.logger.info(f"[_process_flight_options] Fetched {len(airlines_list)} airlines")
                    else:
                        self.logger.error(
                            f"[_process_flight_options] Failed to fetch airlines with status {airlines_response.status_code}"
                        )
            except Exception as e:
                self.logger.warning(f"[_process_flight_options] Failed to fetch airlines data: {e}")
                airlines_list = []

            # Generate card widget and store flights in session
            card_widget = card_widgets_service.change_flight_options_card_widget(
                flight_options=flight_options,
                lang=lang,
                airlines_data=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
            )

            session_data["flights_change_flight"] = card_widget["flights"]
            await set_session(store, thread_id, session_data)

            # Log flight count before returning
            self.logger.info(f"[_process_flight_options] ✈️ Found {len(flight_options)} alternative flight options")

            # Voice summary based on language
            if lang.lower() == "arabic":
                voice_summary = "إليك خيارات الرحلة المتاحة. يرجى اختيار واحدة للمتابعة."
            else:
                voice_summary = "Here are your available flight options. Please select one to proceed."

            return {
                "next_action": "Tell the user ONLY this: 'Here are the available flight options. Please select one to proceed.' Do NOT mention any flight details, routes, dates, times, or prices - the card widget displays all this. Once the user selects a flight, call get_fare_options tool.",
                "card_widget": card_widget["card_widget"],
                "flights": flight_options,
                "voice_summary": voice_summary,
            }

        except Exception as e:
            self.logger.error(f"[_process_flight_options] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while processing flight options. Please try again."}


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
change_flight_service = ChangeFlightService()
