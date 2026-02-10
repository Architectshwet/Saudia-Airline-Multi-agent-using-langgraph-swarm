"""
Add to Cart Service
Handles adding flights to cart for booking and change flight scenarios
"""

import json
import traceback

import httpx

from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AddToCartService:
    """Service for adding flights to cart"""

    async def add_to_cart(self, thread_id: str, session_data: dict, airBoundId: str, tripType: str) -> dict:
        """Add a flight to the cart.

        Workflow:
        1. Get session variables: multicityRoute, air_bound_cart, air_bound_id_map, booking_intent
        2. Add to cart logic:
           - If booking_intent === "manage_booking" AND airBoundId in idMap: use mapped ID
           - Else: use airBoundId directly
           - Remove duplicates
        3. Set air_bound_cart in session
        4. Check if booking_intent is NOT "manage_booking":
           - TRUE: Regular booking flow
           - FALSE: Change flight flow (with "keep" API call)
        5. Return next_action, tripType, airBoundId

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            airBoundId: AirBound ID of the selected flight
            tripType: Trip type (One-way, Round, Multi-city)

        Returns:
            dict: JSON response with next_action, tripType, airBoundId
        """
        try:
            logger.info(f"[add_to_cart] Called with airBoundId: {airBoundId}, tripType: {tripType}")

            store = get_store()

            # Get session variables
            booking_intent = session_data.get("booking_intent", "")

            # Check if booking_intent is NOT "manage_booking"
            if booking_intent != "manage_booking":
                # Regular booking flow
                logger.info("[add_to_cart] Regular booking flow")

                # Get session variables
                air_bound_cart_str = session_data.get("air_bound_cart", "NA")
                multicityRoute = session_data.get("multicityRoute", "false")

                # Parse air_bound_cart
                cart = []
                if air_bound_cart_str and air_bound_cart_str != "NA":
                    try:
                        cart = json.loads(air_bound_cart_str)
                    except:
                        cart = []

                # Add to cart logic
                cart.append(airBoundId)

                # Remove duplicates
                cart = list(set(cart))

                session_data["airboundId"] = airBoundId
                session_data["air_bound_cart"] = json.dumps(cart)

                next_action = "Proceed with reserving the flight ticket, do not ask or say anything."

                # Get additional session variables
                trip_details_str = session_data.get("trip_details", "")
                selected_flight_str = session_data.get("selected_flight", "")
                selected_air_bound_str = session_data.get("selected_air_bound", "")
                outbound = session_data.get("outbound", "")
                inbound = session_data.get("inbound", "")
                multi_city_two_leg = session_data.get("multi_city_two_leg", "")

                # Parse trip_details
                trip_details = {}
                if trip_details_str and trip_details_str != "NA":
                    try:
                        trip_details = json.loads(trip_details_str)
                    except:
                        trip_details = {}

                # Parse selected_air_bound
                selected_air_bound = {}
                if selected_air_bound_str:
                    try:
                        selected_air_bound = json.loads(selected_air_bound_str)
                    except:
                        selected_air_bound = {}

                # Parse selected_flight
                selected_flight = {}
                if selected_flight_str:
                    try:
                        selected_flight = json.loads(selected_flight_str)
                    except:
                        selected_flight = {}

                # Update trip_details with selected air bounds
                if "selected_air_bounds" in trip_details:
                    trip_details["selected_air_bounds"].append(selected_air_bound)
                else:
                    trip_details["selected_air_bounds"] = [selected_air_bound]

                # Update trip_details with flights
                if "journeys" in trip_details:
                    if selected_flight.get("flights"):
                        trip_details["journeys"][0]["flights"].append(selected_flight["flights"][0])
                else:
                    if selected_flight.get("flights"):
                        trip_details["journeys"] = [{"flights": selected_flight["flights"]}]

                # Determine next_action based on outbound and inbound status
                if outbound == "DONE" and inbound != "DONE":
                    # Check if this is multi-city 2-leg or round-trip
                    if multi_city_two_leg == "true":
                        next_action = "****Before presenting leg 2 flight options, you must always summarize the previously selected leg 1 flight. Clearly mention the source city, destination city, and date/time chosen. Confirm to the user that the leg 1 flight details have been noted, and then explicitly state that you are now proceeding to show leg 2 flight options DON'T SKIP THIS STEP OR MISS ANY DETAILS****. IMMEDIATELY call the `search_flights` tool for the leg 2 journey in the multi-city trip."
                    else:
                        next_action = "****Before presenting inbound flight options, you must always summarize the previously selected outbound flight. Clearly mention the source city, destination city, and date/time chosen. Confirm to the user that the outbound flight details have been noted, and then explicitly state that you are now proceeding to show inbound (return) flight options DON'T SKIP THIS STEP OR MISS ANY DETAILS****. IMMEDIATELY call the `search_flights` tool for the inbound journey in the round trip."
                elif outbound == "DONE" and inbound == "DONE":
                    next_action = "ALWAYS proceed with reserving the flight ticket with the `reserve_flight` tool, do not ask or say anything."

                # Set trip_details in session
                session_data["trip_details"] = json.dumps(trip_details)
                await set_session(store, thread_id, session_data)

                # Check multicityRoute
                if multicityRoute == "false":
                    # Check tripType
                    if tripType == "One-way":
                        return {"next_action": next_action, "tripType": tripType, "airBoundId": airBoundId}
                    else:
                        return {"next_action": next_action, "tripType": tripType, "airBoundId": airBoundId}
                else:
                    # Multi-city route
                    return {"next_action": "Proceed with reserving the flight", "airBoundId": airBoundId}

            else:
                # Change flight flow (manage_booking)
                logger.info("[add_to_cart] Change flight flow (manage_booking)")

                # Get session variables
                air_bound_cart_str = session_data.get("air_bound_cart_change_flight", "NA")
                air_bound_id_map_str = session_data.get("air_bound_id_map_change_flight", "{}")

                # Parse air_bound_cart
                cart = []
                if air_bound_cart_str and air_bound_cart_str != "NA":
                    try:
                        cart = json.loads(air_bound_cart_str)
                    except:
                        cart = []

                # Parse air_bound_id_map
                id_map = {}
                if air_bound_id_map_str:
                    try:
                        if isinstance(air_bound_id_map_str, str):
                            id_map = json.loads(air_bound_id_map_str)
                        else:
                            id_map = air_bound_id_map_str
                    except:
                        id_map = {}

                # Add to cart logic
                if airBoundId in id_map:
                    cart.append(id_map[airBoundId])

                # Remove duplicates
                cart = list(set(cart))

                session_data["airboundId_change_flight"] = airBoundId
                session_data["air_bound_cart_change_flight"] = json.dumps(cart)

                next_action = "Proceed with reserving the flight ticket, do not ask or say anything."

                # Get additional session variables (with _change_flight suffix)
                trip_details_str = session_data.get("trip_details_change_flight", "")
                selected_air_bound_exchange_str = session_data.get("selected_air_bound_change_flight", "")
                selected_flight_str = session_data.get("selected_flight_change_flight", "")

                # Parse trip_details
                trip_details = {}
                if trip_details_str and trip_details_str != "NA":
                    try:
                        trip_details = json.loads(trip_details_str)
                    except:
                        trip_details = {}

                # Parse selected_air_bound_exchange
                selected_air_bound = {}
                if selected_air_bound_exchange_str:
                    try:
                        selected_air_bound = json.loads(selected_air_bound_exchange_str)
                    except:
                        selected_air_bound = {}

                # Parse selected_flight
                selected_flight = {}
                if selected_flight_str:
                    try:
                        selected_flight = json.loads(selected_flight_str)
                    except:
                        selected_flight = {}

                # Update trip_details with selected air bounds
                if "selected_air_bounds" in trip_details:
                    trip_details["selected_air_bounds"].append(selected_air_bound)
                else:
                    trip_details["selected_air_bounds"] = [selected_air_bound]

                # Update trip_details with flights
                if "journeys" in trip_details:
                    if selected_flight.get("flights"):
                        trip_details["journeys"][0]["flights"].append(selected_flight["flights"][0])
                else:
                    if selected_flight.get("flights"):
                        trip_details["journeys"] = [{"flights": selected_flight["flights"]}]

                # Set trip_details in session (with _change_flight suffix)
                session_data["trip_details_change_flight"] = json.dumps(trip_details)

                # Check trip type FIRST before any further processing
                if tripType == "One-way":
                    # One-way: Simple flow - just proceed to reserve
                    logger.info("[add_to_cart] One-way change flight - proceeding to reserve")

                    await set_session(store, thread_id, session_data)

                    return {
                        "next_action": "ALWAYS proceed with reserving the flight ticket with the `reserve_flight` tool, do not ask or say anything.",
                        "tripType": tripType,
                        "airBoundId": airBoundId,
                    }
                else:
                    # Round-trip: Need to handle "keep the bound" API call
                    logger.info("[add_to_cart] Round-trip change flight - processing outbound/inbound")

                    # Get round-trip specific session variables (with _change_flight suffix where needed)
                    pnr = session_data.get("pnr_change_flight", "")
                    is_change_bound = session_data.get("is_change_bound", "")
                    access_token = session_data.get("access_token", "")
                    session_id = session_data.get("session_id", "")
                    base_url = session_data.get("base_url", "")
                    lastname = session_data.get("lastname", "")
                    outbound = session_data.get("outbound_change_flight", "")
                    inbound = session_data.get("inbound_change_flight", "")

                    # Prepare "keep the bound" payload
                    air_bound_cart_first = cart[0] if cart else ""

                    # Toggle is_change_bound
                    if is_change_bound == "1":
                        is_change_bound = "2"
                    else:
                        is_change_bound = "1"

                    payload = {
                        "region": "KSA",
                        "orderId": pnr,
                        "commercialFareFamilies": ["ATCECO", "ATCBUS", "ATCFIRST"],
                        "itineraries": [{"action": "keep", "boundId": is_change_bound}],
                        "selectedBoundId": air_bound_cart_first,
                        "fromRegion": "KSA",
                        "toRegion": "KSA",
                        "searchPreferences": {"showSoldOut": False},
                    }

                    # Call API to get air-bound-exchanges with "keep"
                    api_url = f"{base_url}/airsearch/search/air-bound-exchanges"
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {access_token}",
                        "SAA-session-id": session_id,
                        "x-api-version": "2",
                    }
                    params = {"lastName": lastname, "guestOfficeId": "JEDSV08AA", "language": "en", "useTest": "true"}

                    async with httpx.AsyncClient(timeout=60.0) as client:
                        api_response = await client.post(api_url, headers=headers, params=params, json=payload)

                        if api_response.status_code in [200, 201]:
                            # Process response
                            api_data = api_response.json()

                            # Extract airBoundId from response
                            new_air_bound_id = (
                                api_data.get("data", {})
                                .get("airBoundExchangeGroups", [{}])[0]
                                .get("airBounds", [{}])[0]
                                .get("airBoundId", "")
                            )

                            # Add to cart
                            cart.append(new_air_bound_id)

                            # Set air_bound_cart in session (with _change_flight suffix)
                            session_data["air_bound_cart_change_flight"] = json.dumps(cart)

                            # Log session variables before saving (COMPLETE DATA - NO TRUNCATION)
                            logger.info(f"[add_to_cart] {'=' * 80}")
                            logger.info("[add_to_cart] 📝 Session variables for Round-trip manage_booking:")
                            logger.info(f"[add_to_cart] {'=' * 80}")
                            logger.info(
                                f"[add_to_cart] trip_details_change_flight: {session_data.get('trip_details_change_flight', '')}"
                            )
                            logger.info(f"[add_to_cart] {'-' * 80}")
                            logger.info(
                                f"[add_to_cart] air_bound_cart_change_flight: {session_data.get('air_bound_cart_change_flight', '')}"
                            )
                            logger.info(f"[add_to_cart] {'-' * 80}")
                            logger.info(
                                f"[add_to_cart] airboundId_change_flight: {session_data.get('airboundId_change_flight', '')}"
                            )
                            logger.info(f"[add_to_cart] {'-' * 80}")
                            logger.info(
                                f"[add_to_cart] selected_air_bound_change_flight: {session_data.get('selected_air_bound_change_flight', '')}"
                            )
                            logger.info(f"[add_to_cart] {'-' * 80}")
                            logger.info(f"[add_to_cart] outbound_change_flight: {outbound}")
                            logger.info(f"[add_to_cart] {'-' * 80}")
                            logger.info(f"[add_to_cart] inbound_change_flight: {inbound}")
                            logger.info(f"[add_to_cart] {'=' * 80}")

                            # Save session once at the end
                            await set_session(store, thread_id, session_data)

                            # Round-trip: Check if we need to search for inbound or reserve
                            if outbound == "DONE" and inbound != "DONE":
                                # Need to search for inbound flight
                                return {
                                    "next_action": "****Before presenting inbound flight options, you must always summarize the previously selected outbound flight. Clearly mention the source city, destination city, and date/time chosen. Confirm to the user that the outbound flight details have been noted, and then explicitly state that you are now proceeding to show inbound (return) flight options DON'T SKIP THIS STEP OR MISS ANY DETAILS****. IMMEDIATELY call the `search_alternative_flights_for_change_flight` tool for the inbound journey in the round trip.",
                                    "tripType": tripType,
                                    "airBoundId": airBoundId,
                                }
                            elif outbound == "DONE" and inbound == "DONE":
                                # Both done: Proceed to reserve
                                return {
                                    "next_action": "ALWAYS proceed with reserving the flight ticket with the `reserve_flight` tool, do not ask or say anything.",
                                    "tripType": tripType,
                                    "airBoundId": airBoundId,
                                }
                        else:
                            logger.error(f"[add_to_cart] API error: {api_response.status_code}")
                            return {
                                "next_action": "There was an error processing your request. Please try again.",
                                "tripType": tripType,
                                "airBoundId": airBoundId,
                            }

        except httpx.HTTPError as e:
            logger.error(f"[add_to_cart] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "❌ A network error occurred. Please try again.",
                "tripType": tripType,
                "airBoundId": airBoundId,
            }

        except Exception as e:
            logger.error(f"[add_to_cart] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "❌ An error occurred. Please try again.",
                "tripType": tripType,
                "airBoundId": airBoundId,
            }


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
add_to_cart_service = AddToCartService()
