import asyncio
import base64
import hashlib
import hmac
import json
import traceback
from datetime import datetime

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MealService:
    """Service class for handling meal selection operations."""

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

                logger.info(f"[select_booking_meal] Successfully fetched booking details for {booking_id}")
                return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(f"[select_booking_meal] HTTP error fetching booking details for {booking_id}: {e}")
            logger.error(traceback.format_exc())
            return {}
        except Exception as e:
            logger.error(f"[select_booking_meal] Error fetching booking details for {booking_id}: {e}")
            logger.error(traceback.format_exc())
            return {}

    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================

    async def select_booking_meal(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Process meal selection booking request.

        Workflow:
        1. Check if booking_selected == "true"
        2. If yes, display single booking card with "Choose a meal" action
        3. Else, check if recent_bookings exists
        4. If yes, fetch full details and display multiple bookings
        5. Else, check if selected_booking exists
        6. If yes, display single booking card
        7. Else, prompt to get bookings first

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(f"[select_booking_meal] select_booking_meal called for thread_id: {thread_id}, lang: {lang}")

            booking_selected = session_data.get("booking_selected", False)
            selected_booking = session_data.get("selected_booking")
            recent_bookings = session_data.get("recent_bookings")
            access_token = session_data.get("access_token", "")
            lastname = session_data.get("lastname", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            logger.info(
                f"[select_booking_meal] Session state - "
                f"booking_selected: {booking_selected}, "
                f"has_selected_booking: {selected_booking is not None}, "
                f"has_recent_bookings: {recent_bookings is not None}"
            )

            # Logic 1: If booking_selected == "true", show single booking card
            if booking_selected:
                logger.info("[select_booking_meal] Booking selected is true, generating single booking card")

                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                card_widget = card_widgets_service.choose_meal_single_booking_card_widget(
                    selected_booking=selected_booking, lang=lang
                )
                logger.info(f"[select_booking_meal] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة اختيار الوجبة."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with meal selection."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with meal selection.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call get_meal_options tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:  # booking_selected != "true"
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[select_booking_meal] Recent bookings found, fetching full details")

                    if isinstance(recent_bookings, str):
                        recent_bookings = json.loads(recent_bookings)

                    bookings_data = (
                        recent_bookings.get("data", []) if isinstance(recent_bookings, dict) else recent_bookings
                    )

                    # Sort by departure date
                    try:
                        bookings_data.sort(
                            key=lambda b: datetime.fromisoformat(
                                b.get("flights", [{}])[0]
                                .get("departure", {})
                                .get("dateTime", "")
                                .replace("Z", "+00:00")
                            )
                        )
                    except Exception as e:
                        logger.warning(f"[select_booking_meal] Could not sort bookings: {e}")

                    # Filter top 5 bookings
                    filtered_bookings = bookings_data[:5]

                    # Old sequential code (commented out as backup):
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

                    # Parallel fetch implementation (75-80% faster)
                    async def fetch_single_booking(booking):
                        """Helper to fetch a single booking's details."""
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

                    # Create tasks for parallel execution
                    tasks = [fetch_single_booking(booking) for booking in filtered_bookings]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    detailed_bookings = [r for r in results if r is not None and not isinstance(r, Exception)]

                    card_widget = card_widgets_service.choose_meal_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang
                    )
                    logger.info(f"[select_booking_meal] Multiple bookings card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة اختيار الوجبة."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below to proceed with meal selection."

                    return {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with meal selection.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call get_meal_options tool.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                else:  # no recent_bookings
                    # Logic 3: If selected_booking exists, display single booking card
                    if selected_booking:
                        logger.info("[select_booking_meal] Selected booking found, generating single booking card")

                        if isinstance(selected_booking, str):
                            selected_booking = json.loads(selected_booking)

                        card_widget = card_widgets_service.choose_meal_single_booking_card_widget(
                            selected_booking=selected_booking, lang=lang
                        )
                        logger.info(f"[select_booking_meal] Single booking card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة اختيار الوجبة."
                        else:
                            voice_summary = "I have found your booking. Please select it to proceed with meal selection."

                        return {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with meal selection.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call get_meal_options tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                    else:  # no selected_booking
                        # Logic 4: No booking data available, prompt user to get booking first
                        logger.info("[select_booking_meal] No booking data available, prompting to get booking first")
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke select_booking_meal tool to select a booking to get available meal options."""
                        }

        except Exception as e:
            logger.error(f"[select_booking_meal] Error in select_booking_meal: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing meal selection. Please try again."}

    async def get_meal_options(
        self, thread_id: str, session_data: dict, pnr: str, last_name: str, lang: str = "English"
    ) -> dict:
        """Get available meal options for a booking.

        Workflow:
        1. Get order details via API
        2. Check if status_code == 200
        3. If yes, extract lastname and alfursan_id from order
        4. Generate x-v-token using HMAC SHA512
        5. Check flight eligibility (duration >= 10800 seconds AND different countries)
        6. If eligible, fetch meal services via API
        7. Filter meal services by flight ID and quota status
        8. Display card widget with meal options

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            last_name: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            store = get_store()

            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            # Step 1: Get order details
            order_response = await self._fetch_order_details(
                pnr=pnr, last_name=last_name, access_token=access_token, session_id=session_id, base_url=base_url
            )

            if order_response.get("status_code") != 200:
                logger.error(
                    f"[get_meal_options] Failed to fetch order details, status: {order_response.get('status_code')}"
                )
                return {"next_action": "❌ Unable to fetch booking details. Please verify the PNR and last name."}

            order = order_response.get("body", {})

            # Step 2: Extract lastname and alfursan_id from order
            order_data = order.get("data", {})
            lastname = order_data.get("travelers", [{}])[0].get("names", [{}])[0].get("lastName", "")
            alfursan_id = order_data.get("frequentFlyerCards", [{}])[0].get("cardNumber", "")

            # Step 3: Check meal eligibility (duration >= 10800 seconds AND different countries)
            air_data = order_data.get("air", {})
            bounds = air_data.get("bounds", [])

            first_bound = bounds[0]
            duration = first_bound.get("duration", 0)
            from_location = first_bound.get("originLocationCode", "")
            to_location = first_bound.get("destinationLocationCode", "")

            travel_documents = order_data.get("travelDocuments", [])
            selected_flight_id = travel_documents[0].get("flightIds", [""])[0]

            # Get country codes
            dictionaries = order.get("dictionaries", {})
            location_dict = dictionaries.get("location", {})
            from_country = location_dict.get(from_location, {}).get("countryCode", "")
            to_country = location_dict.get(to_location, {}).get("countryCode", "")

            is_not_same_country = from_country != to_country

            # Check eligibility: duration >= 10800 AND different countries
            if duration < 10800 or not is_not_same_country:
                logger.info(
                    f"[get_meal_options] Flight not eligible for meals. Duration: {duration}, DifferentCountries: {is_not_same_country}"
                )
                return {"next_action": "Tell the user that there are no meal options available for this flight."}

            lastname = lastname.title()
            logger.info(f"[get_meal_options] Lastname for x-v-token: {lastname}")
            # Step 4: Generate x-v-token
            x_v_token = self._generate_x_v_token(alfursan_id, lastname)

            # Step 5: Fetch meal services
            services_response = await self._fetch_meal_services(
                pnr=pnr, lastname=lastname, access_token=access_token, session_id=session_id, x_v_token=x_v_token
            )

            if services_response.get("status_code") != 200:
                logger.error(
                    f"[get_meal_options] Failed to fetch meal services, status: {services_response.get('status_code')}"
                )
                return {"next_action": "❌ Unable to fetch meal services."}

            services_data = services_response.get("body", {})

            # Step 6: Filter meal services
            filtered_options = self._filter_meal_services(
                services_data=services_data, selected_flight_id=selected_flight_id
            )

            if not filtered_options.get("options"):
                logger.info("[get_meal_options] No meal options available")
                return {"next_action": "Tell the user that there are no meal options available for this flight."}

            # Step 7: Store meal services and order details in session (needed for add_meal)
            session_data["meal_services"] = filtered_options.get("available_services", "[]")
            session_data["order_details"] = json.dumps(order)
            await set_session(store, thread_id, session_data)

            # Generate card widget
            card_widget = card_widgets_service.meal_options_card_widget(
                options=filtered_options.get("options", []), lang=lang
            )

            # Voice summary based on language
            if lang.lower() == "arabic":
                voice_summary = "يرجى اختيار خيار الوجبة من الخيارات المعروضة أدناه."
            else:
                voice_summary = "Please select a meal option from the choices shown below."

            return {
                "next_action": "Tell the user ONLY this: 'Please select a meal option from the choices shown below.' Do NOT mention service IDs or read out the meal details - the card widget displays all this. Once the user selects an option, call add_meal tool.",
                "card_widget": card_widget,
                "voice_summary": voice_summary,
                "options": filtered_options.get("options", []),
            }

        except Exception as e:
            logger.error(f"[get_meal_options] Error in get_meal_options: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while fetching meal options. Please try again."}

    # ==========================================================================
    # PRIVATE HELPER METHODS FOR GET MEAL OPTIONS
    # ==========================================================================

    async def _fetch_order_details(
        self, pnr: str, last_name: str, access_token: str, session_id: str, base_url: str
    ) -> dict:
        """Fetch order details from API.

        Args:
            pnr: Booking reference number
            last_name: Passenger last name
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            dict: {"status_code": int, "body": dict}
        """
        try:
            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
            }
            params = {"lastName": last_name, "guestOfficeId": "JEDSV08AA", "lang": "en-SA"}

            url = f"{base_url}/purchase/orders/{pnr}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                return {
                    "status_code": response.status_code,
                    "body": response.json() if response.status_code == 200 else {},
                }

        except Exception as e:
            logger.error(f"[select_booking_meal] Error fetching order details: {e}")
            logger.error(traceback.format_exc())
            return {"status_code": 500, "body": {}}

    async def _fetch_meal_services(
        self, pnr: str, lastname: str, access_token: str, session_id: str, x_v_token: str
    ) -> dict:
        """Fetch meal services from API.

        Args:
            pnr: Booking reference number
            lastname: Passenger last name
            access_token: API authorization token
            session_id: User session ID
            x_v_token: Generated x-v-token for authentication

        Returns:
            dict: {"status_code": int, "body": dict}
        """
        try:
            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "platform": "quant",
                "x-v-token": x_v_token,
            }
            params = {"orderId": pnr, "lastName": lastname, "guestOfficeId": "JEDSV08AA", "lang": "en-SA"}

            url = "https://dapi-test.dcloud.saudia.com/shopping/services/by-order"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                return {
                    "status_code": response.status_code,
                    "body": response.json() if response.status_code == 200 else {},
                }

        except Exception as e:
            logger.error(f"[select_booking_meal] Error fetching meal services: {e}")
            logger.error(traceback.format_exc())
            return {"status_code": 500, "body": {}}

    def _generate_x_v_token(self, alfursan_id: str, lastname: str) -> str:
        """Generate x-v-token using HMAC SHA512.

        Args:
            alfursan_id: AlFursan ID from order
            lastname: Passenger last name

        Returns:
            str: Base64 encoded HMAC SHA512 hash
        """
        try:
            data = str(alfursan_id) + lastname

            # Generate HMAC SHA512
            secret_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"
            hmac_hash = hmac.new(secret_key.encode(), data.encode(), hashlib.sha512).hexdigest()

            # Base64 encode
            x_v_token = base64.b64encode(hmac_hash.encode()).decode()

            logger.info("[select_booking_meal] Generated x-v-token successfully")
            return x_v_token

        except Exception as e:
            logger.error(f"[select_booking_meal] Error generating x-v-token: {e}")
            return ""

    def _filter_meal_services(self, services_data: dict, selected_flight_id: str) -> dict:
        """Filter meal services based on flight ID and quota status.

        Args:
            services_data: Services response from API
            selected_flight_id: Flight ID to filter by

        Returns:
            dict: {"options": list, "available_services": str}
        """
        try:
            # Meal service codes
            meal_services = [
                "SHML",
                "CNML",
                "AVML",
                "AUML",
                "BBML",
                "SPML",
                "BLML",
                "BDML",
                "CHML",
                "DBML",
                "FZML",
                "FPML",
                "GFML",
                "HNML",
                "VLML",
                "LQML",
                "LCML",
                "LFML",
                "LSML",
                "NSML",
                "STRD",
                "VGML",
            ]

            data = services_data.get("data", [])
            if not data:
                return {"options": [], "available_services": "[]"}

            all_services = data[0].get("services", [])

            # Filter services
            filtered_services = []
            for service in all_services:
                descriptions = service.get("descriptions", [])
                if not descriptions:
                    continue

                service_code = descriptions[0].get("content", "")

                # Check if it's a meal service
                if service_code not in meal_services:
                    continue

                # Check flight ID
                flight_ids = service.get("flightIds", [])
                if len(flight_ids) != 1 or flight_ids[0] != selected_flight_id:
                    continue

                # Check quota status
                quota_status = service.get("quotaStatus", "")
                if quota_status != "guaranteed":
                    continue

                filtered_services.append(service)

            # Build options
            options = []
            for service in filtered_services:
                descriptions = service.get("descriptions", [])
                if len(descriptions) >= 2:
                    options.append(
                        {
                            "service_id": service.get("id", ""),
                            "service_code": descriptions[0].get("content", ""),
                            "service_name": descriptions[1].get("content", ""),
                        }
                    )

            logger.info(f"[select_booking_meal] Filtered {len(options)} meal options")

            return {"options": options, "available_services": json.dumps(filtered_services)}

        except Exception as e:
            logger.error(f"[select_booking_meal] Error filtering meal services: {e}")
            logger.error(traceback.format_exc())
            return {"options": [], "available_services": "[]"}

    async def add_meal(
        self, thread_id: str, session_data: dict, selected_meal_service_id: str, pnr: str, last_name: str
    ) -> dict:
        """Add meal service to booking.

        This method:
        1. Retrieves session variables (access_token, session_id, meal_services, order_details, base_url)
        2. Checks if existing meal service exists in the order
        3. If exists: Deletes the existing meal service, then adds the new meal service
        4. If not exists: Adds the new meal service directly

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            selected_meal_service_id: Service ID of selected meal
            pnr: Booking reference
            last_name: Passenger last name

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(f"[add_meal] Starting add_meal for PNR: {pnr} , last_name: {last_name} and selected_meal_service_id: {selected_meal_service_id}")

            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            meal_services_str = session_data.get("meal_services", "[]")
            order_details_str = session_data.get("order_details", "{}")
            base_url = session_data.get("base_url", "")
            # Parse meal_services and order_details
            try:
                meal_services = json.loads(meal_services_str)
                order_details = json.loads(order_details_str)
            except json.JSONDecodeError as e:
                logger.error(f"[add_meal] JSON decode error: {e}")
                return {"next_action": "❌ Error parsing session data. Please try again."}

            # Remove spaces from PNR
            pnr_clean = pnr.replace(" ", "")

            # Check if existing meal service exists in order
            check_meal_exist, existing_service_id = self._check_existing_meal(order_details)

            logger.info(f"[add_meal] check_meal_exist: {check_meal_exist}, existing_service_id: {existing_service_id}")

            # Build services payload
            services_payload = self._build_add_meal_payload(selected_meal_service_id, meal_services)

            if not services_payload:
                return {"next_action": "❌ Unable to build meal service payload. Please try again."}

            # If existing meal exists, delete it first
            if check_meal_exist == 1 and existing_service_id:
                logger.info(f"[add_meal] Deleting existing meal service: {existing_service_id}")
                delete_success = await self._delete_meal_service(
                    pnr=pnr_clean,
                    last_name=last_name,
                    service_id=existing_service_id,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )

                if not delete_success:
                    return {"next_action": "❌ Unable to remove existing meal service. Please try again."}

            # Add new meal service
            logger.info("[add_meal] Adding new meal service")
            add_success = await self._add_meal_service(
                pnr=pnr_clean,
                last_name=last_name,
                services_payload=services_payload,
                access_token=access_token,
                session_id=session_id,
                base_url=base_url,
            )

            if add_success:
                return {"next_action": "Tell the user that the meal has been successfully noted."}
            else:
                return {"next_action": "❌ Unable to add meal service. Please try again."}

        except Exception as e:
            logger.error(f"[add_meal] Error in add_meal: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while adding meal. Please try again."}

    def _check_existing_meal(self, order_details: dict) -> tuple:
        """Check if existing meal service exists in order.

        Args:
            order_details: Order details from session

        Returns:
            tuple: (check_meal_exist: int, service_id: str)
        """
        try:
            # Meal service codes
            meal_services = [
                "SHML",
                "CNML",
                "AVML",
                "AUML",
                "BBML",
                "SPML",
                "BLML",
                "BDML",
                "CHML",
                "DBML",
                "FZML",
                "FPML",
                "GFML",
                "HNML",
                "VLML",
                "LQML",
                "LCML",
                "LFML",
                "LSML",
                "NSML",
                "STRD",
                "VGML",
            ]

            # Get existing services from order
            existing_services = order_details.get("data", {}).get("services", [])

            # Find existing meal services
            existing_meal_services = []
            for service in existing_services:
                descriptions = service.get("descriptions", [])
                if descriptions and len(descriptions) > 0:
                    service_code = descriptions[0].get("content", "")
                    if service_code in meal_services:
                        existing_meal_services.append(service)

            # If meal service exists, return check=1 and service_id
            if len(existing_meal_services) > 0:
                return (1, existing_meal_services[0].get("id", ""))
            else:
                return (0, "")

        except Exception as e:
            logger.error(f"[add_meal] Error checking existing meal: {e}")
            return (0, "")

    def _build_add_meal_payload(self, selected_meal_service_id: str, meal_services: list) -> str:
        """Build services payload for adding meal.

        Args:
            selected_meal_service_id: Service ID of selected meal
            meal_services: List of available meal services

        Returns:
            str: JSON string of services payload
        """
        try:
            # Find matched service
            matched_service = None
            for service in meal_services:
                if service.get("id") == selected_meal_service_id:
                    matched_service = service
                    break

            # Build services request
            traveler_id = None
            if matched_service:
                traveler_ids = matched_service.get("travelerIds", [])
                if traveler_ids and len(traveler_ids) > 0:
                    traveler_id = traveler_ids[0]

            services_request = {
                "services": [{"serviceId": selected_meal_service_id, "quantity": 1, "travelerId": traveler_id}]
            }

            return json.dumps(services_request)

        except Exception as e:
            logger.error(f"[add_meal] Error building add meal payload: {e}")
            return ""

    async def _delete_meal_service(
        self, pnr: str, last_name: str, service_id: str, access_token: str, session_id: str, base_url: str
    ) -> bool:
        """Delete existing meal service from booking.

        Args:
            pnr: Booking reference
            last_name: Passenger last name
            service_id: Service ID to delete
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            url = f"{base_url}/purchase/orders/{pnr}/services"

            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }

            params = {"lastName": last_name, "serviceIds": service_id}

            async with httpx.AsyncClient() as client:
                response = await client.delete(url, headers=headers, params=params, timeout=30.0)

                logger.info(f"[select_booking_meal] Delete meal service response status: {response.status_code}")

                if response.status_code == 200:
                    return True
                else:
                    logger.error(f"[select_booking_meal] Delete meal service failed: {response.text}")
                    return False

        except Exception as e:
            logger.error(f"[select_booking_meal] Error deleting meal service: {e}")
            logger.error(traceback.format_exc())
            return False

    async def _add_meal_service(
        self, pnr: str, last_name: str, services_payload: str, access_token: str, session_id: str, base_url: str
    ) -> bool:
        """Add meal service to booking.

        Args:
            pnr: Booking reference
            last_name: Passenger last name
            services_payload: JSON string of services payload
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"[add_meal_service] Services payload: {services_payload}")

            url = f"{base_url}/purchase/orders/{pnr}/services"

            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }

            params = {"lastName": last_name}

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url, headers=headers, params=params, content=services_payload, timeout=30.0
                )

                logger.info(f"[select_booking_meal] Add meal service response status: {response.status_code}")

                if response.status_code == 201:
                    return True
                else:
                    logger.error(f"[select_booking_meal] Add meal service failed: {response.text}")
                    return False

        except Exception as e:
            logger.error(f"[select_booking_meal] Error adding meal service: {e}")
            logger.error(traceback.format_exc())
            return False


# Create singleton instance
meal_service = MealService()
