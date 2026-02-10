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


class SpecialAssistanceService:
    """Service class for handling special assistance operations."""

    def __init__(self):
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
            session_id: User session ID
            base_url: Base URL for API calls
            lang: Language code (e.g., "en-SA", "ar-SA")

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
            params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": lang}

            url = f"{base_url}/purchase/orders/{booking_id}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()

                logger.info(
                    f"[select_booking_special_assistance] Successfully fetched booking details for {booking_id}"
                )
                return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(
                f"[select_booking_special_assistance] HTTP error fetching booking details for {booking_id}: {e}"
            )
            logger.error(traceback.format_exc())
            return {}
        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error fetching booking details for {booking_id}: {e}")
            logger.error(traceback.format_exc())
            return {}

    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================

    async def select_booking_special_assistance(
        self, thread_id: str, session_data: dict, lang: str = "English"
    ) -> dict:
        """Select a booking to get available special assistance services.

        This implements the complete workflow:
        1. Check if a booking is already selected (booking_selected == true).
        2. If not, check for recent bookings and fetch full details.
        3. If no recent bookings, check for a previously selected booking.
        4. If no booking data, prompt the user to get a booking first.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(
                f"[select_booking_special_assistance] select_booking_special_assistance called for thread_id: {thread_id}, lang: {lang}"
            )

            selected_booking = session_data.get("selected_booking")
            recent_bookings = session_data.get("recent_bookings")
            booking_selected = session_data.get("booking_selected", False)
            access_token = session_data.get("access_token", "")
            lastname = session_data.get("lastname", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            logger.info(
                f"[select_booking_special_assistance] Session state - booking_selected: {booking_selected}, "
                f"has_recent_bookings: {recent_bookings is not None}, "
                f"has_selected_booking: {selected_booking is not None}"
            )

            # Logic 1: If booking is already selected, show single booking card
            if booking_selected:
                logger.info(
                    "[select_booking_special_assistance] Booking already selected, generating single booking card"
                )

                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                card_widget = card_widgets_service.special_assistance_single_booking_card_widget(
                    selected_booking=selected_booking, lang=lang
                )
                logger.info(f"[select_booking_special_assistance] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة خدمات المساعدة الخاصة."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with special assistance services."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with special assistance services.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call get_special_assistance_services tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:  # booking_selected is false
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[select_booking_special_assistance] Recent bookings found, fetching full details")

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
                        logger.warning(f"[select_booking_special_assistance] Could not sort bookings: {e}")

                    # Filter top 5 bookings
                    filtered_bookings = bookings_data[:5]

                    lang_code = "en-SA"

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
                    #             base_url=base_url,
                    #             lang=lang_code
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
                            lang=lang_code,
                        )
                        if details:
                            return json.dumps(details)
                        return None

                    # Create tasks for parallel execution
                    tasks = [fetch_single_booking(booking) for booking in filtered_bookings]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    detailed_bookings = [r for r in results if r is not None and not isinstance(r, Exception)]

                    card_widget = card_widgets_service.special_assistance_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang
                    )
                    logger.info(f"[select_booking_special_assistance] Multiple bookings card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة خدمات المساعدة الخاصة."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below to proceed with special assistance services."

                    return {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with special assistance services.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call get_special_assistance_services tool.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                else:  # no recent_bookings
                    # Logic 3: If selected_booking exists (but booking_selected is false), show single booking card
                    if selected_booking:
                        logger.info(
                            "[select_booking_special_assistance] Selected booking found, generating single booking card"
                        )

                        if isinstance(selected_booking, str):
                            selected_booking = json.loads(selected_booking)

                        card_widget = card_widgets_service.special_assistance_single_booking_card_widget(
                            selected_booking=selected_booking, lang=lang
                        )
                        logger.info(f"[select_booking_special_assistance] Single booking card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة خدمات المساعدة الخاصة."
                        else:
                            voice_summary = "I have found your booking. Please select it to proceed with special assistance services."

                        return {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with special assistance services.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call get_special_assistance_services tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                    else:  # no selected_booking either
                        # Logic 4: No booking data available, prompt user to get booking first
                        logger.info(
                            "[select_booking_special_assistance] No booking data available, prompting to get booking first"
                        )
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke select_booking_special_assistance tool to select a booking to get available special assistance services."""
                        }

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error in select_booking_special_assistance: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing special assistance. Please try again."}

    async def get_special_assistance_services(
        self, thread_id: str, session_data: dict, pnr: str, last_name: str, lang: str = "English"
    ) -> dict:
        """Get available special assistance services for a booking.

        Workflow:
        1. Get order details from API
        2. Extract lastname and alfursan_id from order
        3. Generate x-v-token using HMAC SHA512
        4. Fetch available services from API
        5. Filter special assistance services (DEAF, FSFA, MAAS, WCHC, WCHR, WCHS)
        6. Filter services matching the first flight ID
        7. Filter services with guaranteed quota or quota > 0
        8. Exclude services already requested
        9. Display card widget with available options

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number (6 characters)
            last_name: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action, card_widget, and options
        """
        try:
            logger.info(
                f"[get_special_assistance_services] get_special_assistance_services called for PNR: {pnr}, lastname: {last_name}, lang: {lang}"
            )

            store = get_store()

            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            # Step 1: Get order details
            logger.info(f"[get_special_assistance_services] Fetching order details for PNR: {pnr}")
            order_details = await self._fetch_order_details(
                pnr=pnr, last_name=last_name, access_token=access_token, session_id=session_id, base_url=base_url
            )

            if not order_details or "data" not in order_details:
                logger.error("[get_special_assistance_services] Failed to fetch order details")
                return {"next_action": "❌ Unable to fetch booking details. Please verify the PNR and last name."}

            # Step 2: Extract lastname and alfursan_id from order
            order_data = order_details.get("data", {})
            lastname = order_data.get("travelers", [{}])[0].get("names", [{}])[0].get("lastName", "")
            alfursan_id = order_data.get("frequentFlyerCards", [{}])[0].get("cardNumber", "")

            logger.info(f"[get_special_assistance_services] Extracted lastname: {lastname}, alfursan_id: {alfursan_id}")

            # Step 3: Generate x-v-token
            x_v_token = self._generate_x_v_token(alfursan_id, lastname)

            # Step 4: Fetch available services
            logger.info("[get_special_assistance_services] Fetching available services")
            services_response = await self._fetch_available_services(
                pnr=pnr, last_name=lastname, access_token=access_token, session_id=session_id, x_v_token=x_v_token
            )

            if not services_response or services_response.get("status_code") != 200:
                logger.error("[get_special_assistance_services] Failed to fetch available services")
                return {"next_action": "❌ Unable to fetch available special assistance services."}

            # Step 5-8: Filter and process services
            filtered_options = self._filter_special_assistance_services(
                order_details=order_details, services_response=services_response
            )

            if not filtered_options:
                logger.info("[get_special_assistance_services] No available services")
                return {
                    "next_action": "Tell the user all available special assistance services have already been requested for this booking."
                }

            # Step 9: Store available services in session (needed for add_special_assistance)
            options = filtered_options.get("options", [])
            session_data["ssr_services"] = json.dumps(filtered_options.get("available_services", []))
            await set_session(store, thread_id, session_data)

            # Generate card widget
            card_widget = card_widgets_service.special_assistance_options_card_widget(options=options, lang=lang)

            # Voice summary based on language
            if lang.lower() == "arabic":
                voice_summary = "يرجى الاختيار من خيارات المساعدة الخاصة المعروضة أدناه."
            else:
                voice_summary = "Please choose from the special assistance options shown below."

            return {
                "next_action": "Tell the user ONLY this: 'Please choose from the special assistance options shown below.' Do NOT mention service IDs or read out the option details - the card widget displays all this. Once the user selects option(s), call add_special_assistance tool.",
                "card_widget": card_widget,
                "voice_summary": voice_summary,
                "options": options,
            }

        except Exception as e:
            logger.error(f"[get_special_assistance_services] Error in get_special_assistance_services: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while fetching special assistance services. Please try again."}

    async def add_special_assistance(
        self, thread_id: str, session_data: dict, selected_service_ids: list, pnr: str, last_name: str
    ) -> dict:
        """Add special assistance services to a booking.

        Workflow:
        1. Get session variables (access_token, session_id, ssr_services, base_url)
        2. Build services payload from selected service IDs
        3. POST to API to add services
        4. Check status code == 201 for success
        5. Return success message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            selected_service_ids: List of selected service IDs
            pnr: Booking reference number
            last_name: Passenger last name

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(
                f"[add_special_assistance] add_special_assistance called for PNR: {pnr}, services: {selected_service_ids}"
            )

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            ssr_services_str = session_data.get("ssr_services", "[]")

            # Parse ssr_services
            ssr_services = json.loads(ssr_services_str) if isinstance(ssr_services_str, str) else ssr_services_str

            logger.info(f"[add_special_assistance] Building payload for {len(selected_service_ids)} services")

            # Build services payload
            services = []
            for service_id in selected_service_ids:
                # Find matching service from ssr_services
                matched_service = next((s for s in ssr_services if s.get("id") == service_id), None)

                if matched_service:
                    services.append(
                        {
                            "serviceId": service_id,
                            "quantity": 1,
                            "travelerId": matched_service.get("travelerIds", [""])[0],
                        }
                    )

            if not services:
                logger.error("[add_special_assistance] No valid services found to add")
                return {"next_action": "❌ No valid services found to add."}

            payload = {"services": services}

            logger.info(f"[add_special_assistance] Posting services to API: {payload}")

            # POST to API
            response = await self._add_services_to_booking(
                pnr=pnr,
                last_name=last_name,
                payload=payload,
                access_token=access_token,
                session_id=session_id,
                base_url=base_url,
            )

            # Check status code
            if response.get("status_code") == 201:
                logger.info("[add_special_assistance] Services added successfully")
                return {"next_action": "Tell the user that the services have been successfully noted."}
            else:
                logger.error(f"[add_special_assistance] Failed to add services, status: {response.get('status_code')}")
                return {"next_action": "❌ Failed to add special assistance services. Please try again."}

        except Exception as e:
            logger.error(f"[add_special_assistance] Error in add_special_assistance: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while adding special assistance services. Please try again."}

    # ==========================================================================
    # PRIVATE HELPER METHODS FOR GET SERVICES
    # ==========================================================================

    async def _fetch_order_details(
        self, pnr: str, last_name: str, access_token: str, session_id: str, base_url: str
    ) -> dict:
        """Fetch order details from API."""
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
                response.raise_for_status()
                return response.json()

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error fetching order details: {e}")
            return {}

    async def _fetch_available_services(
        self, pnr: str, last_name: str, access_token: str, session_id: str, x_v_token: str
    ) -> dict:
        """Fetch available services from API."""
        try:
            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "platform": "quant",
                "x-v-token": x_v_token,
            }
            params = {"orderId": pnr, "lastName": last_name, "guestOfficeId": "JEDSV08AA", "lang": "en-SA"}

            url = "https://dapi-test.dcloud.saudia.com/shopping/services/by-order"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                return {
                    "status_code": response.status_code,
                    "body": response.json() if response.status_code == 200 else {},
                }

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error fetching available services: {e}")
            return {"status_code": 500, "body": {}}

    async def _add_services_to_booking(
        self, pnr: str, last_name: str, payload: dict, access_token: str, session_id: str, base_url: str
    ) -> dict:
        """Add services to booking via API.

        Args:
            pnr: Booking reference number
            last_name: Passenger last name
            payload: Services payload {"services": [...]}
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
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }
            params = {"lastName": last_name}

            url = f"{base_url}/purchase/orders/{pnr}/services"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, params=params, json=payload)
                return {
                    "status_code": response.status_code,
                    "body": response.json() if response.status_code == 201 else {},
                }

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error adding services to booking: {e}")
            logger.error(traceback.format_exc())
            return {"status_code": 500, "body": {}}

    def _generate_x_v_token(self, alfursan_id: str, lastname: str) -> str:
        """Generate x-v-token using HMAC SHA512.

        Args:
            alfursan_id: Alfursan ID
            lastname: Passenger last name

        Returns:
            str: Base64 encoded HMAC SHA512 hash
        """
        try:
            # Capitalize each word in lastname
            lastname_capitalized = " ".join(word.capitalize() for word in lastname.lower().split())

            # Concatenate alfursan_id and lastname
            data = str(alfursan_id) + lastname_capitalized

            # Generate HMAC SHA512
            secret_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"
            hmac_hash = hmac.new(secret_key.encode("utf-8"), data.encode("utf-8"), hashlib.sha512)
            hex_digest = hmac_hash.hexdigest()

            # Base64 encode the hex digest
            x_v_token = base64.b64encode(hex_digest.encode("utf-8")).decode("utf-8")

            return x_v_token

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error generating x-v-token: {e}")
            return ""

    def _filter_special_assistance_services(self, order_details: dict, services_response: dict) -> dict:
        """Filter special assistance services based on criteria.

        Filters:
        1. Only special assistance service codes: DEAF, FSFA, MAAS, WCHC, WCHR, WCHS
        2. Services matching the first flight ID
        3. Services with guaranteed quota or quota > 0
        4. Services not already requested

        Returns:
            dict: {
                "options": [...],  # List of available options for card widget
                "available_services": [...]  # Full service objects
            }
        """
        try:
            special_assistance_codes = ["DEAF", "FSFA", "MAAS", "WCHC", "WCHR", "WCHS"]

            order_data = order_details.get("data", {})
            services_data = services_response.get("body", {}).get("data", [])

            # Get the first flight ID from travel documents
            ssr_flight_id = order_data.get("travelDocuments", [{}])[0].get("flightIds", [""])[0]

            if not services_data or not ssr_flight_id:
                return {"options": [], "available_services": []}

            # Filter services based on criteria
            services = services_data[0].get("services", [])
            filtered_services = []

            for service in services:
                service_code = service.get("descriptions", [{}])[0].get("content", "")
                service_flight_ids = service.get("flightIds", [])
                quota_status = service.get("quotaStatus", "")
                quota = service.get("quota", 0)

                # Check if it's a special assistance service
                if service_code not in special_assistance_codes:
                    continue

                # Check if it matches the flight ID
                if len(service_flight_ids) != 1 or service_flight_ids[0] != ssr_flight_id:
                    continue

                # Check quota status
                if quota_status != "guaranteed" and quota <= 0:
                    continue

                filtered_services.append(service)

            # Get existing services
            existing_services = list(order_data.get("dictionaries", {}).get("specialServiceRequest", {}).keys())

            # Filter out already requested services
            available_services = [
                service
                for service in filtered_services
                if service.get("descriptions", [{}])[0].get("content", "") not in existing_services
            ]

            # Format options for card widget
            options = [
                {
                    "service_id": service.get("id", ""),
                    "service_code": service.get("descriptions", [{}])[0].get("content", ""),
                    "service_name": service.get("descriptions", [{}])[1].get("content", "")
                    if len(service.get("descriptions", [])) > 1
                    else "",
                }
                for service in available_services
            ]

            return {"options": options, "available_services": available_services}

        except Exception as e:
            logger.error(f"[select_booking_special_assistance] Error filtering services: {e}")
            logger.error(traceback.format_exc())
            return {"options": [], "available_services": []}


# Create singleton instance
special_assistance_service = SpecialAssistanceService()
