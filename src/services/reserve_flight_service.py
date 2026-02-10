"""
Reserve Flight Service
Handles the complete flight reservation workflow for both regular booking
and manage booking (order changes) flows.
"""

import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.services.reserve_flight_card_widget_service import reserve_flight_card_widget_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ReserveFlightService:
    """Service for reserving flights"""

    async def reserve_flight(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Reserve the flight selected by the user.

        Two main flows:
        1. REGULAR BOOKING: create cart → ELM → cart extension → travelers → FF cards → contacts → purchase order → card widget
        2. MANAGE BOOKING: create cart → order changes → payment logic

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and other fields
        """
        try:
            logger.info("[reserve_flight] ===== STARTING RESERVE FLIGHT =====")
            logger.info(f"[reserve_flight] Language: {lang}")

            store = get_store()

            # ==================================================================
            # STEP 1: Get all session variables
            # ==================================================================
            logger.info("[reserve_flight] STEP 1: Getting session variables")

            # Core API credentials
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            jwt_token = session_data.get("jwt_token", "")

            # API URLs
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")

            # Office and route info
            guest_office_id = session_data.get("guest_office_id", "JEDSV08BB")
            multicityRoute = session_data.get("multicityRoute", "false")

            # Booking intent and user info
            booking_intent = session_data.get("booking_intent", "")
            pnr = session_data.get("pnr_change_flight", "")
            lastname = session_data.get("lastname", "")
            alfursan_id = session_data.get("alfursanId", "")
            channel = session_data.get("channel", "web")

            # Determine which session variables to use based on booking_intent
            if booking_intent == "manage_booking":
                # Change flight flow - use _change_flight suffix
                currency_details_str = session_data.get("currency_details_change_flight", "")
                air_bound_cart_str = session_data.get("air_bound_cart_change_flight", "")
                trip_details_str = session_data.get("trip_details_change_flight", "")
                selected_profiles_str = session_data.get("selected_profiles_change_flight", "")
            else:
                # Regular booking flow - use standard variables
                currency_details_str = session_data.get("currency_details", "")
                air_bound_cart_str = session_data.get("air_bound_cart", "")
                trip_details_str = session_data.get("trip_details", "")
                selected_profiles_str = session_data.get("selected_profiles", "")

            # Parse JSON strings
            currency_details = json.loads(currency_details_str) if currency_details_str else {}
            air_bound_cart = json.loads(air_bound_cart_str) if air_bound_cart_str else []
            trip_details = json.loads(trip_details_str) if trip_details_str else {}
            selected_profiles = json.loads(selected_profiles_str) if selected_profiles_str else []

            logger.info(
                f"[reserve_flight] booking_intent={booking_intent}, multicityRoute={multicityRoute}, channel={channel}"
            )
            logger.info(
                f"[reserve_flight] Air bound cart items: {len(air_bound_cart)}, Selected profiles: {len(selected_profiles)}"
            )

            # Common headers for all API calls
            common_headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
            }

            # ==================================================================
            # FLOW DECISION: Check booking_intent EARLY
            # ==================================================================
            logger.info(f"[reserve_flight] ===== FLOW DECISION: {booking_intent} =====")

            if booking_intent == "manage_booking":
                # =============================================================
                # FLOW A: MANAGE BOOKING (Order Changes)
                # =============================================================
                logger.info("[reserve_flight] ===== MANAGE BOOKING FLOW =====")
                return await self._handle_manage_booking_flow(
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    common_headers=common_headers,
                    guest_office_id=guest_office_id,
                    multicityRoute=multicityRoute,
                    air_bound_cart=air_bound_cart,
                    pnr=pnr,
                    lastname=lastname,
                    thread_id=thread_id,
                    session_data=session_data,
                    store=store,
                    selected_profiles=selected_profiles,
                    currency_details=currency_details,
                    trip_details=trip_details,
                    channel=channel,
                    lang=lang,
                    session_id=session_id,
                    access_token=access_token,
                    jwt_token=jwt_token,
                )

            else:
                # =============================================================
                # FLOW B: REGULAR BOOKING (Purchase Orders)
                # =============================================================
                logger.info("[reserve_flight] ===== REGULAR BOOKING FLOW =====")
                return await self._handle_regular_booking_flow(
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    common_headers=common_headers,
                    guest_office_id=guest_office_id,
                    multicityRoute=multicityRoute,
                    air_bound_cart=air_bound_cart,
                    selected_profiles=selected_profiles,
                    currency_details=currency_details,
                    trip_details=trip_details,
                    channel=channel,
                    lang=lang,
                    session_id=session_id,
                    access_token=access_token,
                    jwt_token=jwt_token,
                    thread_id=thread_id,
                    session_data=session_data,
                    store=store,
                )

        except httpx.HTTPError as e:
            logger.error(f"[reserve_flight] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while reserving the flight. Please try again."}

        except Exception as e:
            logger.error(f"[reserve_flight] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while reserving the flight. Please try again."}

    # ==========================================================================
    # FLOW A: MANAGE BOOKING (Order Changes)
    # ==========================================================================

    async def _handle_manage_booking_flow(
        self,
        base_url: str,
        redirection_base_url: str,
        common_headers: dict,
        guest_office_id: str,
        multicityRoute: str,
        air_bound_cart: list,
        pnr: str,
        lastname: str,
        thread_id: str,
        session_data: dict,
        store,
        selected_profiles: list,
        currency_details: dict,
        trip_details: dict,
        channel: str,
        lang: str,
        session_id: str,
        access_token: str,
        jwt_token: str,
    ) -> dict:
        """Handle manage booking flow: order changes → payment logic → ELM (if sendMail=1) or confirmation (if sendMail!=1)."""

        async with httpx.AsyncClient(timeout=120.0) as client:
            # ====================================================================
            # STEP 1: Order Changes API
            # ====================================================================
            logger.info("[reserve_flight] STEP 1: Order Changes API")
            order_change_result = await self._create_order_changes(
                client=client,
                base_url=base_url,
                headers=common_headers,
                pnr=pnr,
                lastname=lastname,
                cart_id=air_bound_cart,  # Note: In manage_booking, air_bound_cart is used directly
                jwt_token=jwt_token,
            )

            if "error" in order_change_result:
                await self._clear_change_flight_session_variables(thread_id, session_data)
                return {"next_action": order_change_result["error"]}

            order_change_id = order_change_result["order_change_id"]
            payment_details = order_change_result.get("payment_details", {})

            # ====================================================================
            # STEP 2: Code 22 Logic - Determine sendMail and next_action
            # ====================================================================
            logger.info("[reserve_flight] STEP 2: Code 22 - Determine sendMail")
            payment_type = payment_details.get("type", "")
            payment_amount = payment_details.get("amount", 0)

            send_mail = 1  # Default
            next_action = ""

            if payment_type == "additional_collection":
                if payment_amount:
                    next_action = f"""Now STRICTLY follow the below steps:
- Step 1: Tell the user that the flight has been reserved successfully and an email has been sent for additional payment of {payment_amount} Saudi Riyal.
- Step 2: Ask them to make the payment to confirm their booking."""
                    send_mail = 1
                else:
                    next_action = "Tell the user that the flight has been reserved successfully and no additional amount has to be paid."
                    send_mail = 0
            elif payment_type == "refund":
                next_action = f"Tell the user that the flight has been reserved successfully and a refund of {payment_amount} Saudi Riyal will be credited to their original payment method."
                send_mail = 0
            else:
                next_action = "The flight change has been processed successfully. Your booking has been updated."
                send_mail = 0

            logger.info(f"[reserve_flight] sendMail={send_mail}, payment_type={payment_type}")

            # ====================================================================
            # STEP 3: Conditional Flow based on sendMail
            # ====================================================================
            if send_mail == 1:
                # ================================================================
                # BRANCH A: sendMail = 1 → Get profiles, JWT, ELM, Card Widget
                # ================================================================
                logger.info("[reserve_flight] BRANCH A: sendMail=1 → ELM Flow")

                # Get selected profiles from session (with _change_flight suffix)
                selected_profiles_str = session_data.get("selected_profiles_change_flight", "")
                if selected_profiles_str:
                    try:
                        selected_profiles = json.loads(selected_profiles_str)
                    except:
                        selected_profiles = []

                # Step 3.1: ELM Profile Requests
                elm_result = await self._process_elm_profiles(
                    client=client,
                    base_url=base_url,
                    headers=common_headers,
                    guest_office_id=guest_office_id,
                    selected_profiles=selected_profiles,
                    jwt_token=jwt_token,
                )

                if "error" in elm_result:
                    await self._clear_change_flight_session_variables(thread_id, session_data)
                    return {"next_action": elm_result["error"]}

                elm_profiles = elm_result["elm_profiles"]

                # Step 3.2: Generate card widget for manage booking
                card_widget = card_widgets_service.build_web_card_widget_manage_booking(
                    redirection_base_url=redirection_base_url,
                    session_id=session_id,
                    access_token=access_token,
                    pnr=pnr,
                    lastname=lastname,
                    channel=channel,
                    lang=lang,
                    trip_details=trip_details,
                    currency_details=currency_details,
                    selected_profiles=elm_profiles,
                    order_change_id=order_change_id,
                    payment_amount=payment_amount,
                )

                # Clear all change flight session variables
                await self._clear_change_flight_session_variables(thread_id, session_data)

                logger.info("[reserve_flight] ✅ MANAGE BOOKING FLOW COMPLETED (sendMail=1) - Card widget generated")

                return {"next_action": next_action, "card_widget": card_widget}

            else:
                # ================================================================
                # BRANCH B: sendMail != 1 → Order Change Confirmation API
                # ================================================================
                logger.info("[reserve_flight] BRANCH B: sendMail!=1 → Confirmation Flow")

                # Step 3.1: Get Order Change Confirmation
                confirmation_result = await self._get_order_change_confirmation(
                    client=client,
                    base_url=base_url,
                    headers=common_headers,
                    pnr=pnr,
                    lastname=lastname,
                    order_change_id=order_change_id,
                )

                if "error" in confirmation_result:
                    await self._clear_change_flight_session_variables(thread_id, session_data)
                    return {"next_action": confirmation_result["error"]}

                # Clear all change flight session variables
                await self._clear_change_flight_session_variables(thread_id, session_data)

                logger.info(f"[reserve_flight] ✅ MANAGE BOOKING FLOW COMPLETED (sendMail={send_mail})")

                return {"next_action": next_action}

    # ==========================================================================
    # FLOW B: REGULAR BOOKING (Purchase Orders)
    # ==========================================================================

    async def _handle_regular_booking_flow(
        self,
        base_url: str,
        redirection_base_url: str,
        common_headers: dict,
        guest_office_id: str,
        multicityRoute: str,
        air_bound_cart: list,
        selected_profiles: list,
        currency_details: dict,
        trip_details: dict,
        channel: str,
        lang: str,
        session_id: str,
        access_token: str,
        jwt_token: str,
        thread_id: str,
        session_data: dict,
        store,
    ) -> dict:
        """Handle regular booking flow: create cart → ELM → cart extension → travelers → FF cards → contacts → purchase order."""

        async with httpx.AsyncClient(timeout=120.0) as client:
            # Step 1: Create Cart
            cart_result = await self._create_cart(
                client=client,
                base_url=base_url,
                headers=common_headers,
                multicityRoute=multicityRoute,
                air_bound_cart=air_bound_cart,
            )

            if "error" in cart_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": cart_result["error"]}

            cart_id = cart_result["cart_id"]
            cart_travelers = cart_result["cart_travelers"]
            cart_ff_cards = cart_result["cart_ff_cards"]

            # Store cart_id in session
            session_data["cart_id"] = cart_id

            # Step 2: ELM Profile Requests
            elm_result = await self._process_elm_profiles(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                selected_profiles=selected_profiles,
                jwt_token=jwt_token,
            )

            if "error" in elm_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": elm_result["error"]}

            elm_profiles = elm_result["elm_profiles"]
            # Extract just the ELM responses for cart extensions
            elm_responses = [{"sealedStatus": p.get("elmSealedStatus", "")} for p in elm_profiles]

            # Step 3: Cart Extensions
            ext_result = await self._process_cart_extensions(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                cart_id=cart_id,
                cart_travelers=cart_travelers,
                elm_responses=elm_responses,
            )

            if "error" in ext_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": ext_result["error"]}

            # Step 4: Travelers API
            travelers_result = await self._update_travelers(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                cart_id=cart_id,
                cart_travelers=cart_travelers,
                selected_profiles=selected_profiles,
            )

            if "error" in travelers_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": travelers_result["error"]}

            # Step 5: FF Cards API
            ff_result = await self._add_ff_cards(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                cart_id=cart_id,
                cart_ff_cards=cart_ff_cards,
                cart_travelers=cart_travelers,
                selected_profiles=selected_profiles,
            )

            # FF cards is optional - don't return error

            # Step 6: Contacts API
            contacts_result = await self._add_contacts(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                cart_id=cart_id,
                cart_travelers=cart_travelers,
                selected_profiles=selected_profiles,
            )

            # Check for contacts error - if failed, stop the flow
            if "error" in contacts_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": contacts_result["error"]}

            # Step 7: Purchase Orders API
            purchase_result = await self._create_purchase_order(
                client=client,
                base_url=base_url,
                headers=common_headers,
                guest_office_id=guest_office_id,
                cart_id=cart_id,
                selected_profiles=selected_profiles,
            )

            if "error" in purchase_result:
                await self._clear_regular_booking_session_variables(thread_id, session_data)
                return {"next_action": purchase_result["error"]}

            purchase_data = purchase_result["purchase_data"]

            # Step 8: Get Countries List
            countries = await self._get_countries_list(client, redirection_base_url)

            # Step 9: Build Card Widget
            pnr_from_order, last_name_from_order = self._extract_pnr_and_lastname(purchase_data)

            logger.info(f"[reserve_flight] PNR: {pnr_from_order}, Last name: {last_name_from_order}")

            if channel.lower() == "mobile":
                card_widget = reserve_flight_card_widget_service.build_mobile_card_widget(
                    lang=lang,
                    profiles=selected_profiles,
                    air_bound_cart=air_bound_cart,
                    currency_details=currency_details,
                    trip_details=trip_details,
                    countries=countries,
                    purchase_data=purchase_data,
                    session_id=session_id,
                    access_token=access_token,
                    jwt_token=jwt_token,
                    guest_office_id=guest_office_id,
                )
            else:
                card_widget_result = reserve_flight_card_widget_service.build_web_card_widget(
                    lang=lang,
                    profiles=selected_profiles,
                    air_bound_cart=air_bound_cart,
                    currency_details=currency_details,
                    trip_details=trip_details,
                    countries=countries,
                    purchase_data=purchase_data,
                    session_id=session_id,
                    access_token=access_token,
                    jwt_token=jwt_token,
                    guest_office_id=guest_office_id,
                    channel=channel,
                )
                card_widget = card_widget_result["card_widget"]

            # Clear all regular booking session variables
            await self._clear_regular_booking_session_variables(thread_id, session_data)

            logger.info("[reserve_flight] ✅ REGULAR BOOKING FLOW COMPLETED")

            return {
                "next_action": "Tell the user to continue their payment for reserving their flight. If the user responds with 'Flight booking payment FAILED', inform them that their booking was not confirmed due to the payment failure. If the user's message indicates successful payment (e.g., 'I want to manage booking for last name'), then proceed to call the manage_booking tool.",
                "card_widget": card_widget,
            }

    # ==========================================================================
    # HELPER FUNCTIONS FOR API CALLS
    # ==========================================================================

    # ==========================================================================
    # SESSION CLEANUP FUNCTIONS
    # ==========================================================================

    async def _clear_regular_booking_session_variables(self, thread_id: str, session_data: dict) -> None:
        """Clear all regular booking session variables (get_passenger → search_flight → fare_options → add_to_cart)."""
        logger.info("[reserve_flight] 🧹 Clearing REGULAR BOOKING session variables")

        # ============================================================================
        # REGULAR BOOKING FLOW - Search Flight Variables
        # ============================================================================
        session_data["inbound"] = ""
        session_data["outbound"] = ""
        session_data["trip_type"] = ""
        session_data["travelPlans"] = ""
        session_data["air_bounds_response"] = ""
        session_data["flights"] = ""
        session_data["multi_city_two_leg"] = ""

        # ============================================================================
        # REGULAR BOOKING FLOW - Fare Options Variables
        # ============================================================================
        session_data["fare_categories"] = ""
        session_data["selected_air_bound"] = ""
        session_data["selected_flight"] = ""
        session_data["currency_details"] = ""

        # ============================================================================
        # REGULAR BOOKING FLOW - Add to Cart Variables
        # ============================================================================
        session_data["trip_details"] = ""
        session_data["air_bound_cart"] = ""
        session_data["airboundId"] = ""
        session_data["cart_id"] = ""

        store = get_store()
        await set_session(store, thread_id, session_data)
        logger.info("[reserve_flight] ✅ Regular booking session variables cleared")

    async def _clear_change_flight_session_variables(self, thread_id: str, session_data: dict) -> None:
        """Clear all change flight session variables (check_eligibility → search_alternative → fare_options → add_to_cart)."""
        logger.info("[reserve_flight] 🧹 Clearing CHANGE FLIGHT session variables")

        # ============================================================================
        # CHANGE FLIGHT FLOW - Search Alternative Flights Variables
        # ============================================================================
        session_data["inbound_change_flight"] = ""
        session_data["outbound_change_flight"] = ""
        session_data["trip_type_change_flight"] = ""
        session_data["travelPlans_change_flight"] = ""
        session_data["air_bounds_response_change_flight"] = ""
        session_data["flights_change_flight"] = ""
        session_data["selected_booking_change_flight"] = ""
        session_data["selected_profiles_change_flight"] = ""
        session_data["total_prices_change_flight"] = ""
        session_data["pnr_change_flight"] = ""
        session_data["booking_intent"] = ""

        # ============================================================================
        # CHANGE FLIGHT FLOW - Fare Options Variables (Manage Booking)
        # ============================================================================
        session_data["fare_categories_change_flight"] = ""
        session_data["selected_air_bound_change_flight"] = ""
        session_data["selected_flight_change_flight"] = ""
        session_data["currency_details_change_flight"] = ""
        session_data["air_bound_id_map_change_flight"] = ""

        # ============================================================================
        # CHANGE FLIGHT FLOW - Add to Cart Variables (Manage Booking)
        # ============================================================================
        session_data["trip_details_change_flight"] = ""
        session_data["air_bound_cart_change_flight"] = ""
        session_data["airboundId_change_flight"] = ""
        session_data["cart_id_change_flight"] = ""

        store = get_store()
        await set_session(store, thread_id, session_data)
        logger.info("[reserve_flight] ✅ Change flight session variables cleared")

    async def _create_cart(
        self, client: httpx.AsyncClient, base_url: str, headers: dict, multicityRoute: str, air_bound_cart: list
    ) -> dict:
        """Create cart - common for both flows."""
        logger.info("[reserve_flight_api] Creating cart")

        # Build cart payload
        if multicityRoute == "true":
            cart_payload = {"airOfferId": air_bound_cart[0] if air_bound_cart else ""}
        else:
            cart_payload = {"airBoundIds": air_bound_cart}
        logger.info(f"[reserve_flight_api] Cart payload: {cart_payload}")

        cart_url = f"{base_url}/shopping/carts"
        cart_params = {"lang": "en-SA"}

        try:
            cart_response = await client.post(cart_url, headers=headers, params=cart_params, json=cart_payload)

            if cart_response.status_code != 201:
                logger.error(f"[reserve_flight_api] Cart creation failed: {cart_response.status_code}")
                logger.error(f"[reserve_flight_api] Cart response: {cart_response.text}")
                return {
                    "error": "Notify the user that there seems to be some issue with the backend API. Offer to transfer to a human agent"
                }

            cart_data = cart_response.json()
            cart_id = cart_data.get("data", {}).get("id", "")
            cart_travelers = cart_data.get("data", {}).get("travelers", [])
            cart_ff_cards = cart_data.get("data", {}).get("frequentFlyerCards", [])

            logger.info(
                f"[reserve_flight_api] ✅ Cart created: {cart_id}, travelers: {len(cart_travelers)}, FF cards: {len(cart_ff_cards)}"
            )

            return {"cart_id": cart_id, "cart_travelers": cart_travelers, "cart_ff_cards": cart_ff_cards}

        except Exception as e:
            logger.error(f"[reserve_flight_api] Cart creation error: {e}")
            return {"error": "Failed to create cart due to a technical error. Please try again."}

    async def _create_order_changes(
        self, client: httpx.AsyncClient, base_url: str, headers: dict, pnr: str, lastname: str, cart_id: list, jwt_token: str = ""
    ) -> dict:
        """Create order changes for manage booking flow and extract payment details."""
        logger.info("[reserve_flight_api] Creating order changes")

        order_changes_url = f"{base_url}/purchase/orders/{pnr}/order-changes"
        order_changes_params = {"lastName": lastname}
        order_changes_payload = {"airBoundIds": cart_id}
        
        # Add idtoken header for order changes endpoint
        order_changes_headers = headers.copy()
        if jwt_token:
            order_changes_headers["idtoken"] = jwt_token

        logger.info(f"[reserve_flight_api] Order changes payload: {order_changes_payload}")
        logger.info(f"[reserve_flight_api] Order changes params: {order_changes_params}")
        try:
            order_changes_response = await client.post(
                order_changes_url, headers=order_changes_headers, params=order_changes_params, json=order_changes_payload
            )

            if order_changes_response.status_code not in [200, 201]:
                logger.error(f"[reserve_flight_api] Order changes failed: {order_changes_response.status_code}")
                error_data = order_changes_response.json()
                logger.error(f"[reserve_flight_api] Order changes response: {error_data}")
                error_message = error_data.get("details", [{}])[0].get("message", "") or error_data.get(
                    "message", "Error creating the order change request."
                )
                return {"error": f"Mention the exact error message to the user. The error message is {error_message}"}

            order_change_data = order_changes_response.json()
            order_change_id = order_change_data.get("data", {}).get("id", "")
            dictionaries = order_change_data.get("dictionaries", {})

            # Extract payment details (following YAML "Get Order Change ID and payment details")
            additional_collection_info = (
                order_change_data.get("data", {})
                .get("air", {})
                .get("prices", {})
                .get("exchangePrices", {})
                .get("additionalCollection", {})
            )
            refund_info = (
                order_change_data.get("data", {})
                .get("air", {})
                .get("prices", {})
                .get("exchangePrices", {})
                .get("refund", {})
            )

            payment_details = {}

            # Helper function to format amount
            def format_amount(value, currency_code):
                decimal_places = dictionaries.get("currency", {}).get(currency_code, {}).get("decimalPlaces", 2)
                return round(float(value) / (10**decimal_places), 2)

            if refund_info.get("value"):
                payment_details = {
                    "type": "refund",
                    "amount": format_amount(refund_info["value"], refund_info["currencyCode"]),
                }
            else:
                payment_details = {
                    "type": "additional_collection",
                    "amount": format_amount(
                        additional_collection_info.get("value", 0),
                        additional_collection_info.get("currencyCode", "SAR"),
                    ),
                }

            logger.info(
                f"[reserve_flight_api] ✅ Order change created: {order_change_id}, payment_details: {payment_details}"
            )

            return {"order_change_id": order_change_id, "payment_details": payment_details}

        except Exception as e:
            logger.error(f"[reserve_flight_api] Order changes error: {e}")
            return {"error": "Failed to create order changes. Please try again."}

    async def _get_order_change_confirmation(
        self, client: httpx.AsyncClient, base_url: str, headers: dict, pnr: str, lastname: str, order_change_id: str
    ) -> dict:
        """Get order change confirmation."""
        logger.info("[reserve_flight_api] Getting order change confirmation")

        confirm_url = f"{base_url}/purchase/orders/{pnr}/order-changes/{order_change_id}"
        confirm_params = {"lastName": lastname}

        try:
            confirm_response = await client.get(confirm_url, headers=headers, params=confirm_params)

            if confirm_response.status_code not in [200, 201]:
                logger.error(f"[reserve_flight_api] Order change confirmation failed: {confirm_response.status_code}")
                return {"error": "Tell the user that there was an error retrieving the order change confirmation."}

            confirm_data = confirm_response.json()
            payment_details = confirm_data.get("data", {}).get("paymentDetails", {})

            logger.info(
                f"[reserve_flight_api] ✅ Order change confirmed, payment type: {payment_details.get('type', '')}"
            )

            return {"payment_details": payment_details}

        except Exception as e:
            logger.error(f"[reserve_flight_api] Order change confirmation error: {e}")
            return {"error": "Failed to get order change confirmation. Please try again."}

    async def _process_elm_profiles(
        self, client: httpx.AsyncClient, base_url: str, headers: dict, guest_office_id: str, selected_profiles: list, jwt_token: str = ""
    ) -> dict:
        """Process ELM profile requests for all travelers."""
        logger.info("[reserve_flight_api] Processing ELM profiles")

        elm_responses = []

        for idx, profile in enumerate(selected_profiles):
            logger.info(f"[reserve_flight_api] ELM request {idx + 1}/{len(selected_profiles)}")

            elm_payload = {
                "documentType": "P",
                "documentNumber": profile.get("personalInformation", {}).get("passportNumber", ""),
                "nationality": profile.get("personalInformation", {}).get("nationality", ""),
                "dateOfBirth": profile.get("personalInformation", {}).get("dateOfBirth", ""),
            }

            elm_url = f"{base_url}/security/elm-profiles/status-verification"
            elm_params = {"guestOfficeId": guest_office_id, "lang": "en-SA"}

            try:
                elm_response = await client.post(elm_url, headers=headers, params=elm_params, json=elm_payload)

                if elm_response.status_code in [200, 201]:
                    elm_data = elm_response.json()
                    elm_responses.append(elm_data.get("data", {}))
                    logger.info(f"[reserve_flight_api] ✅ ELM {idx + 1} successful")
                else:
                    logger.warning(f"[reserve_flight_api] ELM {idx + 1} failed: {elm_response.status_code}")
                    elm_responses.append({})

            except Exception as e:
                logger.error(f"[reserve_flight_api] ELM {idx + 1} error: {e}")
                elm_responses.append({})

        logger.info(f"[reserve_flight_api] ✅ Completed {len(elm_responses)} ELM requests")

        # Build elm_profiles by combining selected_profiles with ELM responses
        elm_profiles = []
        for idx, profile in enumerate(selected_profiles):
            elm_profile = profile.copy() if isinstance(profile, dict) else {}
            # Add ELM sealed status if available
            if idx < len(elm_responses) and elm_responses[idx]:
                elm_profile["elmSealedStatus"] = elm_responses[idx].get("sealedStatus", "")
            elm_profiles.append(elm_profile)

        return {"elm_profiles": elm_profiles}

    async def _process_cart_extensions(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        headers: dict,
        guest_office_id: str,
        cart_id: str,
        cart_travelers: list,
        elm_responses: list,
    ) -> dict:
        """Process cart extensions with ELM sealed status."""
        logger.info("[reserve_flight_api] Processing cart extensions")

        for idx, traveler in enumerate(cart_travelers):
            logger.info(f"[reserve_flight_api] Cart extension {idx + 1}/{len(cart_travelers)}")

            # Get sealed status from ELM response
            sealed_status = ""
            if idx < len(elm_responses):
                sealed_status = elm_responses[idx].get("sealedStatus", "")

            # Payload must be an array with single object
            extension_payload = [
                {
                    "content": sealed_status,
                    "travelerId": traveler.get("id", ""),
                    "extensionType": "TextExtension",
                    "name": "YQENSTATUS",
                }
            ]

            ext_url = f"{base_url}/shopping/carts/{cart_id}/extensions"

            # Create headers with guestOfficeId (not params)
            ext_headers = {**headers, "guestOfficeId": guest_office_id}

            try:
                ext_response = await client.post(ext_url, headers=ext_headers, json=extension_payload)

                if ext_response.status_code in [200, 201, 204]:
                    logger.info(f"[reserve_flight_api] ✅ Cart extension {idx + 1} successful")
                else:
                    logger.error(f"[reserve_flight_api] ❌ Cart extension {idx + 1} failed: {ext_response.status_code}")
                    logger.error(f"[reserve_flight_api] Response: {ext_response.text}")
                    return {
                        "error": "Inform the user that we were unable to apply the required security verification due to a backend issue. Please try again or contact our support team for assistance."
                    }

            except Exception as e:
                logger.error(f"[reserve_flight_api] Cart extension {idx + 1} error: {e}")
                return {
                    "error": "Inform the user that we were unable to apply the required security verification due to a backend issue. Please try again or contact our support team for assistance."
                }

        logger.info(f"[reserve_flight_api] ✅ Completed {len(cart_travelers)} cart extensions")

        return {"success": True}

    async def _update_travelers(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        headers: dict,
        guest_office_id: str,
        cart_id: str,
        cart_travelers: list,
        selected_profiles: list,
    ) -> dict:
        """Update travelers with profile information."""
        logger.info("[reserve_flight_api] Updating travelers")

        travelers_payload = []

        # Gender mapping from M/F to male/female
        gender_mapping = {"M": "male", "F": "female"}

        for idx, profile in enumerate(selected_profiles):
            personal_info = profile.get("personalInformation", {})
            traveler = cart_travelers[idx] if idx < len(cart_travelers) else {}

            # Get gender from profile (M/F) and convert to male/female
            profile_gender = personal_info.get("gender", "M")
            gender = gender_mapping.get(profile_gender, "male")

            # Build regulatory document - only include fields that have values
            regulatory_document = {
                "nationalityCode": personal_info.get("nationality", ""),
                "documentType": "passport",
                "birthDate": personal_info.get("dateOfBirth", ""),
                "gender": gender,
                "name": {
                    "firstName": personal_info.get("firstName", ""),
                    "lastName": personal_info.get("lastName", ""),
                    "middleName": "",
                },
            }

            # Only add passport fields if they have values (to avoid validation errors)
            passport_number = personal_info.get("passportNumber", "")
            if passport_number:
                regulatory_document["number"] = passport_number

            passport_expiry = personal_info.get("passportExpiryDate", "")
            if passport_expiry:
                regulatory_document["expiryDate"] = passport_expiry

            passport_issuing_country = personal_info.get("passportIssuingCountry", "")
            if passport_issuing_country:
                regulatory_document["issuanceCountryCode"] = passport_issuing_country

            traveler_payload = {
                "passengerTypeCode": traveler.get("passengerTypeCode", "ADT"),
                "id": traveler.get("id", ""),
                "tid": traveler.get("tid", ""),
                "names": [
                    {
                        "firstName": personal_info.get("firstName", ""),
                        "lastName": personal_info.get("lastName", ""),
                        "title": personal_info.get("title", "Mr"),
                        "nameType": "universal",
                    }
                ],
                "dateOfBirth": personal_info.get("dateOfBirth", ""),
                "gender": gender,
                "regulatoryDetails": [
                    {"regulatoryApisType": "ApisDetailRegulatoryDocument", "regulatoryDocument": regulatory_document}
                ],
            }
            travelers_payload.append(traveler_payload)

        travelers_url = f"{base_url}/shopping/carts/{cart_id}/travelers"
        travelers_params = {"guestOfficeId": guest_office_id, "lang": "en-SA"}

        try:
            travelers_response = await client.patch(
                travelers_url, headers=headers, params=travelers_params, json=travelers_payload
            )

            if travelers_response.status_code in [200, 201, 204]:
                logger.info("[reserve_flight_api] ✅ Travelers updated successfully")
                return {"success": True}
            else:
                logger.error(f"[reserve_flight_api] Travelers update failed: {travelers_response.status_code}")
                logger.error(f"[reserve_flight_api] Response body: {travelers_response.text}")
                # Don't fail entire flow - travelers API can be optional
                return {"success": True}

        except Exception as e:
            logger.error(f"[reserve_flight_api] Travelers update error: {e}")
            return {"success": True}

    async def _add_ff_cards(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        headers: dict,
        guest_office_id: str,
        cart_id: str,
        cart_ff_cards: list,
        cart_travelers: list,
        selected_profiles: list,
    ) -> dict:
        """Add frequent flyer cards."""
        logger.info("[reserve_flight_api] Adding FF cards")

        ff_cards_payload = []

        if cart_ff_cards and len(cart_ff_cards) > 0:
            for ff_card in cart_ff_cards:
                ff_cards_payload.append(
                    {
                        "cardNumber": ff_card.get("cardNumber", ""),
                        "companyCode": ff_card.get("companyCode", ""),
                        "travelerId": ff_card.get("travelerId", ""),
                    }
                )
        else:
            for idx, profile in enumerate(selected_profiles):
                account_number = profile.get("accountNumber", "")
                if account_number:
                    traveler_id = cart_travelers[idx].get("id", "") if idx < len(cart_travelers) else ""
                    ff_cards_payload.append(
                        {
                            "cardNumber": account_number,
                            "companyCode": profile.get("airlineCode", "SV"),
                            "travelerId": traveler_id,
                        }
                    )

        if ff_cards_payload:
            ff_url = f"{base_url}/shopping/carts/{cart_id}/frequent-flyer-cards"
            ff_params = {"guestOfficeId": guest_office_id, "lang": "en-SA"}

            try:
                ff_response = await client.post(ff_url, headers=headers, params=ff_params, json=ff_cards_payload)

                if ff_response.status_code in [200, 201, 204]:
                    logger.info("[reserve_flight_api] ✅ FF cards added")
                else:
                    logger.warning(f"[reserve_flight_api] FF cards failed: {ff_response.status_code}")

            except Exception as e:
                logger.warning(f"[reserve_flight_api] FF cards error: {e}")
        else:
            logger.info("[reserve_flight_api] No FF cards to add")

        return {"success": True}

    async def _add_contacts(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        headers: dict,
        guest_office_id: str,
        cart_id: str,
        cart_travelers: list,
        selected_profiles: list,
    ) -> dict:
        """Add contact information."""
        logger.info("[reserve_flight_api] Adding contacts")

        if not selected_profiles:
            logger.error("[reserve_flight_api] No profiles for contacts")
            return {"error": "Unable to add contact information due to missing profile data."}

        first_profile = selected_profiles[0]
        contact_info = first_profile.get("contactInformation", {})

        # Get first traveler ID (as per JavaScript code)
        first_traveler_id = cart_travelers[0].get("id", "") if cart_travelers else ""

        email_address = contact_info.get("email", "")
        mobile_phone = contact_info.get("mobilePhone", "")

        # Remove '+' from phone number
        mobile_phone_cleaned = mobile_phone.replace("+", "") if mobile_phone else ""

        # Build contacts payload exactly as JavaScript code
        contacts_payload = []

        if email_address:
            # Email with travelerIds and notification purpose
            contacts_payload.append(
                {
                    "address": email_address,
                    "category": "personal",
                    "contactType": "Email",
                    "purpose": "notification",
                    "lang": "en",
                    "travelerIds": [first_traveler_id],
                }
            )
            # Email without travelerIds and standard purpose
            contacts_payload.append(
                {"address": email_address, "category": "personal", "contactType": "Email", "purpose": "standard"}
            )

        if mobile_phone_cleaned:
            # Phone with travelerIds and notification purpose
            contacts_payload.append(
                {
                    "category": "personal",
                    "contactType": "Phone",
                    "number": mobile_phone_cleaned,
                    "deviceType": "mobile",
                    "purpose": "notification",
                    "lang": "en",
                    "travelerIds": [first_traveler_id],
                }
            )
            # Phone without travelerIds and standard purpose
            contacts_payload.append(
                {
                    "category": "personal",
                    "contactType": "Phone",
                    "number": mobile_phone_cleaned,
                    "deviceType": "mobile",
                    "purpose": "standard",
                }
            )

        if not contacts_payload:
            logger.error("[reserve_flight_api] No contact info to add")
            return {"error": "Unable to add contact information due to missing email/phone data."}

        contacts_url = f"{base_url}/shopping/carts/{cart_id}/contacts"
        contacts_params = {"guestOfficeId": guest_office_id, "lang": "en-SA"}

        try:
            contacts_response = await client.post(
                contacts_url, headers=headers, params=contacts_params, json=contacts_payload
            )

            if contacts_response.status_code in [200, 201, 204]:
                logger.info("[reserve_flight_api] ✅ Contacts added successfully")
                return {"success": True}
            else:
                logger.error(f"[reserve_flight_api] ❌ Contacts failed: {contacts_response.status_code}")
                logger.error(f"[reserve_flight_api] Response: {contacts_response.text}")
                return {
                    "error": "Notify the user that there seems to be some issue with the backend API. Offer to transfer to a human agent"
                }

        except Exception as e:
            logger.error(f"[reserve_flight_api] Contacts error: {e}")
            return {
                "error": "Notify the user that there seems to be some issue with the backend API. Offer to transfer to a human agent"
            }

    async def _create_purchase_order(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        headers: dict,
        guest_office_id: str,
        cart_id: str,
        selected_profiles: list,
    ) -> dict:
        """Create purchase order."""
        logger.info("[reserve_flight_api] Creating purchase order")

        primary_email = ""
        primary_mobile = ""
        if selected_profiles:
            contact_info = selected_profiles[0].get("contactInformation", {})
            primary_email = contact_info.get("email", "")
            primary_mobile = contact_info.get("mobilePhone", "")

        # Clean mobile number (remove +)
        primary_mobile_cleaned = primary_mobile.replace("+", "") if primary_mobile else ""

        # Encode email as per API requirements
        # @ -> //, - -> ./, ._ -> ..
        encoded_email = primary_email.replace("@", "//").replace("-", "./").replace("._", "..") if primary_email else ""

        # Build purchase payload - NO cartId in body!
        purchase_payload = {
            "postOrderRequest": {
                "specialServiceRequests": [
                    {"airlineCode": "YY", "code": "CTCM", "freetext": f"{primary_mobile_cleaned}/EN"},
                    {"airlineCode": "YY", "code": "CTCE", "freetext": f"{encoded_email}/EN"},
                ],
                "remarks": [],
            }
        }

        purchase_url = f"{base_url}/purchase/orders"
        # cartId goes in PARAMS, not body!
        purchase_params = {"guestOfficeId": guest_office_id, "lang": "en-SA", "cartId": cart_id}

        try:
            purchase_response = await client.post(
                purchase_url, headers=headers, params=purchase_params, json=purchase_payload
            )

            if purchase_response.status_code not in [200, 201]:
                logger.error(f"[reserve_flight_api] Purchase order failed: {purchase_response.status_code}")
                logger.error(f"[reserve_flight_api] Response body: {purchase_response.text}")
                return {
                    "error": "Notify the user that there seems to be some issue with the backend API because of some change in fares last minute. Offer to tranfer to a human agent"
                }

            purchase_data = purchase_response.json()
            logger.info("[reserve_flight_api] ✅ Purchase order created")

            return {"purchase_data": purchase_data}

        except Exception as e:
            logger.error(f"[reserve_flight_api] Purchase order error: {e}")
            return {"error": "Failed to create purchase order. Please try again."}

    async def _get_countries_list(self, client: httpx.AsyncClient, redirection_base_url: str) -> list:
        """Get countries list for card widget."""
        logger.info("[reserve_flight_api] Fetching countries list")

        countries_url = f"{redirection_base_url}/api/Common/GetCountriesList"

        try:
            countries_response = await client.get(countries_url)
            if countries_response.status_code == 200:
                countries = countries_response.json()
                logger.info(f"[reserve_flight_api] ✅ Fetched {len(countries)} countries")
                return countries
        except Exception as e:
            logger.warning(f"[reserve_flight_api] Failed to fetch countries: {e}")

        return []

    def _extract_pnr_and_lastname(self, purchase_data: dict) -> tuple:
        """Extract PNR and lastname from purchase data."""
        pnr = ""
        lastname = ""

        if "data" in purchase_data and len(purchase_data["data"]) > 0:
            pnr = purchase_data["data"][0].get("id", "")
            travelers = purchase_data["data"][0].get("travelers", [])
            if travelers and len(travelers) > 0:
                names = travelers[0].get("names", [])
                if names and len(names) > 0:
                    lastname = names[0].get("lastName", "")

        return pnr, lastname

    # ==========================================================================
    # CARD WIDGET BUILDERS - Now handled by reserve_flight_card_widget_service
    # ==========================================================================


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
reserve_flight_service = ReserveFlightService()
