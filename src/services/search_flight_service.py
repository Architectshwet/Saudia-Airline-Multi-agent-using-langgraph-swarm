"""
Search Flight Service - Comprehensive flight search logic for one-way, round-trip, and multi-city trips
This service handles all flight search operations
"""

import json
import traceback
from datetime import datetime

import httpx

from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SearchFlightService:
    """Service class for comprehensive flight search operations."""

    def __init__(self):
        """Initialize the Search Flight service."""
        self.logger = logger

    # ==========================================================================
    # PUBLIC METHOD - MAIN ENTRY POINT
    # ==========================================================================

    async def search_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details: str,
        cabin_class: str,
        lang: str,
        non_stop: str,
        trip_type: str,
        selected_air_bound_id: str,
        travel_plans: str,
    ) -> dict:
        """
        Main service function to search for flights based on trip type.

        This handles ALL conditions from the Search Flights
        - One-way trips
        - Round trips (outbound + return)
        - Multi-city trips

        Args:
            thread_id: Thread/session ID
            session_data: Session data dictionary
            passenger_details: JSON string of selected passengers
            cabin_class: Cabin class (GUEST, BUSINESS, FIRST)
            lang: Language preference (en-US or ar-SA)
            non_stop: Non-stop preference (Yes/No)
            trip_type: Trip type (One-way, Round trip, Multi-city)
            selected_air_bound_id: Air bound ID for return flights (Round trip only)
            travel_plans: JSON string of travel segments

        Returns:
            dict: Dictionary with next_action, card_widget (for final case), trip_type, and flight_options
        """
        try:
            self.logger.info(f"[search_flights] Starting flight search for thread {thread_id}")
            self.logger.info(f"[search_flights] Trip type: {trip_type}, Cabin: {cabin_class}, Lang: {lang}")

            # Step 1: Get session variables
            base_url = session_data.get("base_url")
            redirection_base_url = session_data.get("redirection_base_url")
            access_token = session_data.get("access_token")
            session_id = session_data.get("session_id")
            jwt_token = session_data.get("jwt_token", "")
            channel = session_data.get("channel", "web")
            logged_in = session_data.get("logged_in", False)
            airboundId = session_data.get("airboundId", "")
            profile_details = session_data.get("profile_details", "{}")
            trip_type_session = session_data.get("trip_type", "")
            travel_plans_session = session_data.get("travelPlans", "")

            # Check if user is logged in
            if not logged_in:
                return {"next_action": "Tell the user to login into their AlFursan profile to book flights"}

            # Step 2: Parse and validate inputs
            passenger_details_list = (
                json.loads(passenger_details) if isinstance(passenger_details, str) else passenger_details
            )
            self.logger.info(
                f"[search_flights] Passenger Details Length: {len(passenger_details_list)}, Passenger Details: {passenger_details_list}"
            )

            # Handle travel plans - prioritize session (always has complete travel plans) over parameter
            if travel_plans_session:
                travel_plans_list = (
                    json.loads(travel_plans_session) if isinstance(travel_plans_session, str) else travel_plans_session
                )
            elif travel_plans and travel_plans.strip():
                travel_plans_list = json.loads(travel_plans) if isinstance(travel_plans, str) else travel_plans
            else:
                travel_plans_list = []

            self.logger.info(
                f"[search_flights] Travel Plans Length: {len(travel_plans_list)}, Travel Plans: {travel_plans_list}"
            )

            # Step 3: Get profile details and filter selected profiles based on passenger details
            profile_details_str = session_data.get("profile_details", "")
            if profile_details_str:
                try:
                    # Parse profile details from session
                    profile_details_data = (
                        json.loads(profile_details_str) if isinstance(profile_details_str, str) else profile_details_str
                    )
                    profiles = profile_details_data.get("data", {}).get("profiles", [])

                    # Filter profiles that match passenger details (firstName and lastName)
                    selected_profiles = [
                        profile
                        for profile in profiles
                        if any(
                            profile.get("personalInformation", {}).get("firstName") == pas.get("firstName")
                            and profile.get("personalInformation", {}).get("lastName") == pas.get("lastName")
                            for pas in passenger_details_list
                        )
                    ]

                    # Store selected profiles in session
                    session_data["selected_profiles"] = json.dumps(selected_profiles)

                    self.logger.info(
                        f"[search_flights] Selected Profiles: {len(selected_profiles)} profiles matched from passenger details"
                    )
                except Exception as e:
                    self.logger.warning(f"[search_flights] Failed to process profile details: {e}")
            else:
                # No profile details found - stop and ask user to call get_passenger_details_and_cabin_class
                return {
                    "next_action": "Invoke get_passenger_details_and_cabin_class tool to get passenger details and cabin class"
                }

            # Step 4: Fetch common data required for all trip types
            self.logger.info("[search_flights] Fetching airports list...")
            airports_list = await self._get_airports_list(redirection_base_url)
            if not airports_list:
                return {"next_action": "❌ Unable to fetch airport information. Please try again."}

            self.logger.info("[search_flights] Fetching airlines list...")
            airlines_list = await self._get_airlines_list(redirection_base_url)

            # Step 5: Route to appropriate search flow based on trip type
            trip_type = trip_type_session or trip_type  # Get from session first, then parameter
            trip_type_normalized = trip_type.lower().strip()

            if trip_type_normalized == "one-way":
                self.logger.info("[search_flights] ✈️ Processing ONE-WAY flight search")
                return await self._search_one_way_flights(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )

            elif trip_type_normalized in ["round trip", "roundtrip", "round-trip"]:
                self.logger.info("[search_flights] 🔄 Processing ROUND TRIP flight search")
                # Intelligently get air_bound_id: prioritize session (outbound selection) over parameter
                air_bound_id = airboundId or selected_air_bound_id
                self.logger.info(
                    f"[search_flights] Air Bound ID - Session: '{airboundId}', Parameter: '{selected_air_bound_id}', Using: '{air_bound_id}'"
                )
                return await self._search_round_trip_flights(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    travel_plans_list=travel_plans_list,
                    selected_air_bound_id=air_bound_id,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )

            elif trip_type_normalized in ["multi-city", "multicity", "multi city"]:
                self.logger.info("[search_flights] 🌐 Processing MULTI-CITY flight search")
                # Intelligently get air_bound_id: prioritize session (leg 1 selection) over parameter
                air_bound_id = airboundId or selected_air_bound_id
                self.logger.info(
                    f"[search_flights] Air Bound ID - Session: '{airboundId}', Parameter: '{selected_air_bound_id}', Using: '{air_bound_id}'"
                )
                return await self._search_multicity_flights(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                    selected_air_bound_id=air_bound_id,
                )

            else:
                self.logger.error(f"[search_flights] Invalid trip type: {trip_type}")
                return {
                    "next_action": f"❌ Invalid trip type '{trip_type}'. Please specify 'One-way', 'Round trip', or 'Multi-city'."
                }

        except json.JSONDecodeError as e:
            self.logger.error(f"[search_flights] JSON parsing error: {e}")
            return {"next_action": "❌ Invalid data format. Please check your input and try again."}
        except Exception as e:
            self.logger.error(f"[search_flights] Unexpected error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An unexpected error occurred while searching for flights. Please try again."}

    # ==========================================================================
    # ONE-WAY FLIGHT SEARCH
    # ==========================================================================

    async def _search_one_way_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Handle one-way flight search logic."""
        try:
            # Validate travel plans for one-way
            if len(travel_plans_list) < 1:
                return {
                    "next_action": "Ask the user to provide the following missing information to search flights: origin city, destination city, and travel date."
                }

            first_segment = travel_plans_list[0]
            origin_city = first_segment.get("origin_city_name")
            dest_city = first_segment.get("destination_city_name")
            departure_date = first_segment.get("departure_date")

            missing_info = []
            if not origin_city:
                missing_info.append("origin city")
            if not dest_city:
                missing_info.append("destination city")
            if not departure_date:
                missing_info.append("travel date")

            if missing_info:
                return {
                    "next_action": f"Ask the user to provide the following missing information to search flights: {', '.join(missing_info)}."
                }

            self.logger.info(f"[search_one_way] Searching {origin_city} → {dest_city} on {departure_date}")

            # Step 1: Get guest office ID
            guest_office_id = await self._get_guest_office_id(
                redirection_base_url=redirection_base_url, from_airport=origin_city, to_airport=dest_city
            )

            if not guest_office_id:
                return {
                    "next_action": f"❌ Unable to determine route information for {origin_city} to {dest_city}. Please verify the city names."
                }

            self.logger.info(f"[search_one_way] Guest office ID: {guest_office_id}")

            # Store guest office ID in session
            session_data["guest_office_id"] = guest_office_id

            # Step 2: Build AirBounds payload
            payload_result = self._build_airbounds_payload(
                travel_class=cabin_class,
                passenger_details=passenger_details_list,
                access_token=access_token,
                session_id=session_id,
                non_stop=non_stop,
                airports_list=airports_list,
                travel_plan=first_segment,
                is_direct_flight=True,
            )

            if "error" in payload_result:
                return {"next_action": payload_result["error"]}

            # Step 3: Call AirBounds API
            self.logger.info("[search_one_way] Calling AirBounds API with directFlight: true...")
            airbounds_response = await self._call_airbounds_api(
                base_url=base_url,
                payload=payload_result["payload"],
                access_token=access_token,
                session_id=session_id,
                guest_office_id=guest_office_id,
                lang=lang,
            )

            # Step 3.1: Check status code - if not 201, retry with directFlight: false
            if airbounds_response.get("status_code") != 201:
                self.logger.info("[search_one_way] Status code is not 201, retrying with directFlight: false...")

                # Rebuild payload with directFlight: false
                payload_result_retry = self._build_airbounds_payload(
                    travel_class=cabin_class,
                    passenger_details=passenger_details_list,
                    access_token=access_token,
                    session_id=session_id,
                    non_stop=non_stop,
                    airports_list=airports_list,
                    travel_plan=first_segment,
                    is_direct_flight=False,  # Force directFlight to false
                )

                if "error" in payload_result_retry:
                    return {"next_action": payload_result_retry["error"]}

                # Retry API call
                airbounds_response = await self._call_airbounds_api(
                    base_url=base_url,
                    payload=payload_result_retry["payload"],
                    access_token=access_token,
                    session_id=session_id,
                    guest_office_id=guest_office_id,
                    lang=lang,
                )

                if "error" in airbounds_response:
                    return {"next_action": airbounds_response["error"]}

            # Step 4: Parse flight results
            self.logger.info("[search_one_way] Parsing flight results...")
            flight_options = self._parse_flight_results(
                airbounds_response=airbounds_response,
                travel_class=cabin_class,
                departure_date=departure_date,
                airports_list=airports_list,
            )

            if not flight_options or flight_options.get("totalFlightCount", 0) == 0:
                # Store empty results in session
                await self._store_empty_flight_results(
                    thread_id=thread_id,
                    session_data=session_data,
                    trip_type="One-way",
                    travel_plans=json.dumps(travel_plans_list),
                    cabin_class=cabin_class,
                )
                return {
                    "next_action": f"No flights found for {origin_city} to {dest_city} on {departure_date}. Please try different dates or routes."
                }

            self.logger.info(f"[search_one_way] Found {flight_options['totalFlightCount']} flights")

            # Step 5: Build card widget
            card_widget_result = self._build_flight_card_widget(
                flight_options=flight_options["flights"],
                total_flight_count=flight_options["totalFlightCount"],
                travel_class=cabin_class,
                lang=lang,
                airlines_list=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
                trip_type="One-way",
            )

            # Step 6: Store results in session
            session_data["air_bounds_response"] = airbounds_response
            session_data["flights"] = card_widget_result["flights"]
            session_data["total_flight_count"] = flight_options["totalFlightCount"]
            session_data["trip_type"] = "One-way"
            session_data["travelPlans"] = json.dumps(travel_plans_list)
            session_data["cabin_class"] = cabin_class

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[search_one_way] ✅ One-way flight search completed successfully")

            # Return dictionary with all required keys
            return {
                "next_action": card_widget_result["next_action"],
                "card_widget": card_widget_result["card_widget"],
                "voice_summary": card_widget_result["voice_summary"],
                "trip_type": "One-way",
                "flight_options": flight_options["flights"],
            }

        except Exception as e:
            self.logger.error(f"[search_one_way] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for one-way flights. Please try again."}

    # ==========================================================================
    # ROUND TRIP FLIGHT SEARCH
    # ==========================================================================

    async def _search_round_trip_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        travel_plans_list: list,
        selected_air_bound_id: str,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Handle round trip flight search logic (outbound + return)."""
        try:
            # Validate travel plans for round trip
            if len(travel_plans_list) < 2:
                return {
                    "next_action": "❌ Round trip requires both outbound and return dates. Please provide complete travel information."
                }

            outbound_segment = travel_plans_list[0]
            return_segment = travel_plans_list[1]

            origin_city = outbound_segment.get("origin_city_name")
            dest_city = outbound_segment.get("destination_city_name")
            outbound_date = outbound_segment.get("departure_date")
            return_date = return_segment.get("departure_date")

            if not all([origin_city, dest_city, outbound_date, return_date]):
                return {
                    "next_action": "❌ Missing required information. Please provide origin, destination, outbound date, and return date."
                }

            # Validate round trip logic: return origin should match outbound destination
            return_origin = return_segment.get("origin_city_name")
            return_dest = return_segment.get("destination_city_name")

            if return_origin != dest_city or return_dest != origin_city:
                return {"next_action": "❌ Invalid round trip. Return flight must go back from destination to origin."}

            self.logger.info(f"[search_round_trip] Round trip: {origin_city} ↔ {dest_city}")
            self.logger.info(f"[search_round_trip] Outbound: {outbound_date}, Return: {return_date}")

            # Check if we need to search for outbound or return flights
            # If selected_air_bound_id is provided, user selected outbound, search for return
            if selected_air_bound_id and selected_air_bound_id.strip():
                self.logger.info(
                    f"[search_round_trip] Searching RETURN flights (outbound already selected: {selected_air_bound_id})"
                )
                return await self._search_return_flights(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    outbound_segment=outbound_segment,
                    return_segment=return_segment,
                    selected_outbound_air_bound_id=selected_air_bound_id,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )
            else:
                self.logger.info("[search_round_trip] Searching OUTBOUND flights")
                return await self._search_outbound_flights(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    outbound_segment=outbound_segment,
                    return_segment=return_segment,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )

        except Exception as e:
            self.logger.error(f"[search_round_trip] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for round trip flights. Please try again."}

    async def _search_outbound_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        outbound_segment: dict,
        return_segment: dict,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Search for outbound flights in a round trip."""
        try:
            origin_city = outbound_segment.get("origin_city_name")
            dest_city = outbound_segment.get("destination_city_name")
            departure_date = outbound_segment.get("departure_date")

            self.logger.info(f"[search_outbound] Searching outbound: {origin_city} → {dest_city} on {departure_date}")

            # Get guest office ID
            guest_office_id = await self._get_guest_office_id(
                redirection_base_url=redirection_base_url, from_airport=origin_city, to_airport=dest_city
            )

            if not guest_office_id:
                return {"next_action": f"❌ Unable to determine route information for {origin_city} to {dest_city}."}

            # Store guest office ID in session
            session_data["guest_office_id"] = guest_office_id

            # Build AirBounds payload for round trip outbound (with both legs)
            payload_result = self._build_roundtrip_outbound_payload(
                travel_class=cabin_class,
                passenger_details=passenger_details_list,
                access_token=access_token,
                session_id=session_id,
                non_stop=non_stop,
                airports_list=airports_list,
                outbound_segment=outbound_segment,
                return_segment=return_segment,
                is_direct_flight=True,  # First try with direct flights
            )

            if "error" in payload_result:
                return {"next_action": payload_result["error"]}

            # Call AirBounds API with directFlight: true
            self.logger.info("[search_outbound] Calling AirBounds API with directFlight: true...")
            airbounds_response = await self._call_airbounds_api(
                base_url=base_url,
                payload=payload_result["payload"],
                access_token=access_token,
                session_id=session_id,
                guest_office_id=guest_office_id,
                lang=lang,
            )

            # Check status code - if not 201, retry with directFlight: false
            if airbounds_response.get("status_code") != 201:
                self.logger.info("[search_outbound] Status code is not 201, retrying with directFlight: false...")

                # Rebuild payload with directFlight: false
                payload_result_retry = self._build_roundtrip_outbound_payload(
                    travel_class=cabin_class,
                    passenger_details=passenger_details_list,
                    access_token=access_token,
                    session_id=session_id,
                    non_stop=non_stop,
                    airports_list=airports_list,
                    outbound_segment=outbound_segment,
                    return_segment=return_segment,
                    is_direct_flight=False,  # Force directFlight to false
                )

                if "error" in payload_result_retry:
                    return {"next_action": payload_result_retry["error"]}

                # Retry API call
                airbounds_response = await self._call_airbounds_api(
                    base_url=base_url,
                    payload=payload_result_retry["payload"],
                    access_token=access_token,
                    session_id=session_id,
                    guest_office_id=guest_office_id,
                    lang=lang,
                )

                if "error" in airbounds_response:
                    return {"next_action": airbounds_response["error"]}

            # Parse flight results
            flight_options = self._parse_flight_results(
                airbounds_response=airbounds_response,
                travel_class=cabin_class,
                departure_date=departure_date,
                airports_list=airports_list,
            )

            if not flight_options or flight_options.get("totalFlightCount", 0) == 0:
                await self._store_empty_flight_results(thread_id, session_data, "Round trip")
                return {
                    "next_action": f"No outbound flights found for {origin_city} to {dest_city} on {departure_date}. Please try different dates."
                }

            self.logger.info(f"[search_outbound] Found {flight_options['totalFlightCount']} outbound flights")

            # Build card widget for outbound selection
            card_widget_result = self._build_flight_card_widget(
                flight_options=flight_options["flights"],
                total_flight_count=flight_options["totalFlightCount"],
                travel_class=cabin_class,
                lang=lang,
                airlines_list=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
                trip_type="Round trip",
                is_outbound=True,
            )

            # Store outbound results in session (don't store card_widget)
            session_data["air_bounds_response"] = airbounds_response
            session_data["flights"] = card_widget_result["flights"]
            session_data["total_flight_count"] = flight_options["totalFlightCount"]
            session_data["trip_type"] = "Round trip"
            session_data["travelPlans"] = json.dumps(travel_plans_list)
            session_data["cabin_class"] = cabin_class
            session_data["outbound"] = "DONE"

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[search_outbound] ✅ Outbound flight search completed")

            # Return dictionary with all required keys
            return {
                "next_action": card_widget_result["next_action"],
                "card_widget": card_widget_result["card_widget"],
                "voice_summary": card_widget_result["voice_summary"],
                "trip_type": "Round trip",
                "flight_options": flight_options["flights"],
            }

        except Exception as e:
            self.logger.error(f"[search_outbound] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for outbound flights. Please try again."}

    async def _search_return_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        outbound_segment: dict,
        return_segment: dict,
        selected_outbound_air_bound_id: str,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Search for return flights in a round trip."""
        try:
            origin_city = return_segment.get("origin_city_name")
            dest_city = return_segment.get("destination_city_name")
            departure_date = return_segment.get("departure_date")

            self.logger.info(f"[search_return] Searching return: {origin_city} → {dest_city} on {departure_date}")

            # Get guest office ID
            guest_office_id = await self._get_guest_office_id(
                redirection_base_url=redirection_base_url, from_airport=origin_city, to_airport=dest_city
            )

            if not guest_office_id:
                return {"next_action": "❌ Unable to determine route information for return flight."}

            # Store guest office ID in session
            session_data["guest_office_id"] = guest_office_id

            # Build AirBounds payload for return/inbound flight using the new builder
            payload_result = self._build_roundtrip_inbound_payload(
                travel_class=cabin_class,
                passenger_details=passenger_details_list,
                access_token=access_token,
                session_id=session_id,
                non_stop=non_stop,
                airports_list=airports_list,
                outbound_segment=outbound_segment,
                return_segment=return_segment,
                selected_air_bound_id=selected_outbound_air_bound_id,
            )

            if "error" in payload_result:
                return {"next_action": payload_result["error"]}

            # Call AirBounds API
            airbounds_response = await self._call_airbounds_api(
                base_url=base_url,
                payload=payload_result["payload"],
                access_token=access_token,
                session_id=session_id,
                guest_office_id=guest_office_id,
                lang=lang,
            )

            if "error" in airbounds_response:
                return {"next_action": airbounds_response["error"]}

            # Parse flight results
            flight_options = self._parse_flight_results(
                airbounds_response=airbounds_response,
                travel_class=cabin_class,
                departure_date=departure_date,
                airports_list=airports_list,
            )

            if not flight_options or flight_options.get("totalFlightCount", 0) == 0:
                return {
                    "next_action": f"No return flights found for {origin_city} to {dest_city} on {departure_date}. Please try different dates."
                }

            self.logger.info(f"[search_return] Found {flight_options['totalFlightCount']} return flights")

            # Build card widget for return selection
            card_widget_result = self._build_flight_card_widget(
                flight_options=flight_options["flights"],
                total_flight_count=flight_options["totalFlightCount"],
                travel_class=cabin_class,
                lang=lang,
                airlines_list=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
                trip_type="Round trip",
                is_outbound=False,
            )

            # Store return results in session (also keep outbound data) - don't store card_widget
            session_data["air_bounds_response"] = airbounds_response
            session_data["flights"] = card_widget_result["flights"]
            session_data["total_flight_count"] = flight_options["totalFlightCount"]
            session_data["travelPlans"] = json.dumps(travel_plans_list)
            session_data["cabin_class"] = cabin_class
            session_data["inbound"] = "DONE"

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[search_return] ✅ Return flight search completed")

            # Return dictionary with all required keys
            return {
                "next_action": card_widget_result["next_action"],
                "card_widget": card_widget_result["card_widget"],
                "voice_summary": card_widget_result["voice_summary"],
                "trip_type": "Round trip",
                "flight_options": flight_options["flights"],
            }

        except Exception as e:
            self.logger.error(f"[search_return] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for return flights. Please try again."}

    # ==========================================================================
    # MULTI-CITY FLIGHT SEARCH
    # ==========================================================================

    async def _search_multicity_flights(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
        selected_air_bound_id: str = None,
    ) -> dict:
        """Handle multi-city flight search logic - following round-trip pattern."""
        try:
            # Validate travel plans for multi-city (must have exactly 2 legs)
            if len(travel_plans_list) != 2:
                return {
                    "next_action": "❌ Multi-city trips must have exactly two legs (City A → City B → City C). Please provide both segments."
                }

            first_leg = travel_plans_list[0]
            second_leg = travel_plans_list[1]

            # Validate that second leg starts from first leg's destination
            if first_leg.get("destination_city_name") != second_leg.get("origin_city_name"):
                return {
                    "next_action": "❌ Invalid multi-city route. Second leg must start from the destination of the first leg."
                }

            self.logger.info(
                f"[search_multicity] Multi-city: {first_leg.get('origin_city_name')} → "
                f"{first_leg.get('destination_city_name')} → {second_leg.get('destination_city_name')}"
            )

            # Check if we need to search for leg 1 or leg 2
            # If selected_air_bound_id is provided, user selected leg 1, search for leg 2
            if selected_air_bound_id and selected_air_bound_id.strip():
                self.logger.info(
                    f"[search_multicity] Searching LEG 2 flights (leg 1 already selected: {selected_air_bound_id})"
                )
                return await self._search_multicity_leg2(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    first_leg=first_leg,
                    second_leg=second_leg,
                    selected_leg1_air_bound_id=selected_air_bound_id,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )
            else:
                self.logger.info("[search_multicity] Searching LEG 1 flights")
                return await self._search_multicity_leg1(
                    thread_id=thread_id,
                    session_data=session_data,
                    passenger_details_list=passenger_details_list,
                    cabin_class=cabin_class,
                    lang=lang,
                    non_stop=non_stop,
                    first_leg=first_leg,
                    second_leg=second_leg,
                    travel_plans_list=travel_plans_list,
                    airports_list=airports_list,
                    airlines_list=airlines_list,
                    base_url=base_url,
                    redirection_base_url=redirection_base_url,
                    access_token=access_token,
                    session_id=session_id,
                    channel=channel,
                )

        except Exception as e:
            self.logger.error(f"[search_multicity] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for multi-city flights. Please try again."}

    async def _search_multicity_leg1(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        first_leg: dict,
        second_leg: dict,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Search for leg 1 flights in a multi-city trip (following round-trip outbound pattern)."""
        try:
            origin_city = first_leg.get("origin_city_name")
            dest_city = first_leg.get("destination_city_name")
            departure_date = first_leg.get("departure_date")

            self.logger.info(
                f"[search_multicity_leg1] Searching leg 1: {origin_city} → {dest_city} on {departure_date}"
            )

            # Get guest office ID
            guest_office_id = await self._get_guest_office_id(
                redirection_base_url=redirection_base_url, from_airport=origin_city, to_airport=dest_city
            )

            if not guest_office_id:
                return {"next_action": f"❌ Unable to determine route information for {origin_city} to {dest_city}."}

            # Store guest office ID in session
            session_data["guest_office_id"] = guest_office_id

            # Build AirBounds payload for multi-city leg 1 (with both legs)
            payload_result = self._build_multicity_leg1_payload(
                travel_class=cabin_class,
                passenger_details=passenger_details_list,
                access_token=access_token,
                session_id=session_id,
                airports_list=airports_list,
                first_leg=first_leg,
                second_leg=second_leg,
                is_direct_flight=True,  # First try with direct flights
            )

            if "error" in payload_result:
                return {"next_action": payload_result["error"]}

            # Call AirBounds API with directFlight: true
            self.logger.info("[search_multicity_leg1] Calling AirBounds API with directFlight: true...")
            airbounds_response = await self._call_airbounds_api(
                base_url=base_url,
                payload=payload_result["payload"],
                access_token=access_token,
                session_id=session_id,
                guest_office_id=guest_office_id,
                lang=lang,
            )

            # Check status code - if not 201, retry with directFlight: false
            if airbounds_response.get("status_code") != 201:
                self.logger.info("[search_multicity_leg1] Status code is not 201, retrying with directFlight: false...")

                # Rebuild payload with directFlight: false
                payload_result_retry = self._build_multicity_leg1_payload(
                    travel_class=cabin_class,
                    passenger_details=passenger_details_list,
                    access_token=access_token,
                    session_id=session_id,
                    airports_list=airports_list,
                    first_leg=first_leg,
                    second_leg=second_leg,
                    is_direct_flight=False,  # Force directFlight to false
                )

                if "error" in payload_result_retry:
                    return {"next_action": payload_result_retry["error"]}

                # Retry API call
                airbounds_response = await self._call_airbounds_api(
                    base_url=base_url,
                    payload=payload_result_retry["payload"],
                    access_token=access_token,
                    session_id=session_id,
                    guest_office_id=guest_office_id,
                    lang=lang,
                )

                if "error" in airbounds_response:
                    return {"next_action": airbounds_response["error"]}

            # Parse flight results
            flight_options = self._parse_flight_results(
                airbounds_response=airbounds_response,
                travel_class=cabin_class,
                departure_date=departure_date,
                airports_list=airports_list,
            )

            if not flight_options or flight_options.get("totalFlightCount", 0) == 0:
                await self._store_empty_flight_results(thread_id, session_data, "Multi-city")
                return {
                    "next_action": f"No flights found for leg 1 ({origin_city} to {dest_city}) on {departure_date}. Please try different dates."
                }

            self.logger.info(f"[search_multicity_leg1] Found {flight_options['totalFlightCount']} flights for leg 1")

            # Build card widget for leg 1 selection (same as outbound)
            card_widget_result = self._build_flight_card_widget(
                flight_options=flight_options["flights"],
                total_flight_count=flight_options["totalFlightCount"],
                travel_class=cabin_class,
                lang=lang,
                airlines_list=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
                trip_type="Multi-city",
                is_outbound=True,  # Treat leg 1 as outbound
            )

            # Store leg 1 results in session - SAME as round-trip outbound
            session_data["air_bounds_response"] = airbounds_response
            session_data["flights"] = card_widget_result["flights"]
            session_data["total_flight_count"] = flight_options["totalFlightCount"]
            session_data["trip_type"] = "Multi-city"
            session_data["travelPlans"] = json.dumps(travel_plans_list)
            session_data["cabin_class"] = cabin_class
            session_data["outbound"] = "DONE"  # Use same key as round-trip
            session_data["multi_city_two_leg"] = "true"  # Mark as multi-city 2-leg flow

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[search_multicity_leg1] ✅ Leg 1 flight search completed")

            # Return dictionary with all required keys
            return {
                "next_action": card_widget_result["next_action"],
                "card_widget": card_widget_result["card_widget"],
                "voice_summary": card_widget_result["voice_summary"],
                "trip_type": "Multi-city",
                "flight_options": flight_options["flights"],
            }

        except Exception as e:
            self.logger.error(f"[search_multicity_leg1] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for leg 1 flights. Please try again."}

    async def _search_multicity_leg2(
        self,
        thread_id: str,
        session_data: dict,
        passenger_details_list: list,
        cabin_class: str,
        lang: str,
        non_stop: str,
        first_leg: dict,
        second_leg: dict,
        selected_leg1_air_bound_id: str,
        travel_plans_list: list,
        airports_list: list,
        airlines_list: list,
        base_url: str,
        redirection_base_url: str,
        access_token: str,
        session_id: str,
        channel: str,
    ) -> dict:
        """Search for leg 2 flights in a multi-city trip (following round-trip inbound pattern)."""
        try:
            origin_city = second_leg.get("origin_city_name")
            dest_city = second_leg.get("destination_city_name")
            departure_date = second_leg.get("departure_date")

            self.logger.info(
                f"[search_multicity_leg2] Searching leg 2: {origin_city} → {dest_city} on {departure_date}"
            )

            # Get guest office ID
            guest_office_id = await self._get_guest_office_id(
                redirection_base_url=redirection_base_url, from_airport=origin_city, to_airport=dest_city
            )

            if not guest_office_id:
                return {"next_action": "❌ Unable to determine route information for leg 2."}

            # Store guest office ID in session
            session_data["guest_office_id"] = guest_office_id

            # Build AirBounds payload for leg 2 using the new builder
            payload_result = self._build_multicity_leg2_payload(
                travel_class=cabin_class,
                passenger_details=passenger_details_list,
                access_token=access_token,
                session_id=session_id,
                airports_list=airports_list,
                first_leg=first_leg,
                second_leg=second_leg,
                selected_leg1_air_bound_id=selected_leg1_air_bound_id,
            )

            if "error" in payload_result:
                return {"next_action": payload_result["error"]}

            # Call AirBounds API
            airbounds_response = await self._call_airbounds_api(
                base_url=base_url,
                payload=payload_result["payload"],
                access_token=access_token,
                session_id=session_id,
                guest_office_id=guest_office_id,
                lang=lang,
            )

            if "error" in airbounds_response:
                return {"next_action": airbounds_response["error"]}

            # Parse flight results
            flight_options = self._parse_flight_results(
                airbounds_response=airbounds_response,
                travel_class=cabin_class,
                departure_date=departure_date,
                airports_list=airports_list,
            )

            if not flight_options or flight_options.get("totalFlightCount", 0) == 0:
                return {
                    "next_action": f"No flights found for leg 2 ({origin_city} to {dest_city}) on {departure_date}. Please try different dates."
                }

            self.logger.info(f"[search_multicity_leg2] Found {flight_options['totalFlightCount']} flights for leg 2")

            # Build card widget for leg 2 selection (same as inbound)
            card_widget_result = self._build_flight_card_widget(
                flight_options=flight_options["flights"],
                total_flight_count=flight_options["totalFlightCount"],
                travel_class=cabin_class,
                lang=lang,
                airlines_list=airlines_list,
                redirection_base_url=redirection_base_url,
                channel=channel,
                trip_type="Multi-city",
                is_outbound=False,  # Treat leg 2 as inbound
            )

            # Store leg 2 results in session - SAME as round-trip inbound
            session_data["air_bounds_response"] = airbounds_response
            session_data["flights"] = card_widget_result["flights"]
            session_data["total_flight_count"] = flight_options["totalFlightCount"]
            session_data["travelPlans"] = json.dumps(travel_plans_list)
            session_data["cabin_class"] = cabin_class
            session_data["inbound"] = "DONE"  # Use same key as round-trip

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[search_multicity_leg2] ✅ Leg 2 flight search completed")

            # Return dictionary with all required keys
            return {
                "next_action": card_widget_result["next_action"],
                "card_widget": card_widget_result["card_widget"],
                "voice_summary": card_widget_result["voice_summary"],
                "trip_type": "Multi-city",
                "flight_options": flight_options["flights"],
            }

        except Exception as e:
            self.logger.error(f"[search_multicity_leg2] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while searching for leg 2 flights. Please try again."}

    # ==========================================================================
    # API HELPER METHODS
    # ==========================================================================

    async def _get_airports_list(self, redirection_base_url: str) -> list:
        """Fetch the list of airports from Saudia API."""
        try:
            url = f"{redirection_base_url}/api/common/getairportlist"
            params = {"countryCode": "SA", "theme": "Green", "lang": "en-SA"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)

                if response.status_code == 200:
                    data = response.json()
                    airports = data.get("airportsListModels", [])
                    self.logger.info(f"[get_airports_list] Fetched {len(airports)} airports")
                    return airports
                else:
                    self.logger.error(f"[get_airports_list] Failed with status {response.status_code}")
                    return []

        except Exception as e:
            self.logger.error(f"[get_airports_list] Error: {e}")
            return []

    async def _get_airlines_list(self, redirection_base_url: str) -> list:
        """Fetch the list of airlines from Saudia API."""
        try:
            url = f"{redirection_base_url}/api/Common/GetAirlines"
            params = {
                # "countryCode": "SA",
                "theme": "Green",
                "lang": "en-SA",
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)

                if response.status_code == 200:
                    data = response.json()
                    airlines = data if isinstance(data, list) else []
                    self.logger.info(f"[get_airlines_list] Fetched {len(airlines)} airlines")
                    return airlines
                else:
                    self.logger.error(f"[get_airlines_list] Failed with status {response.status_code}")
                    return []

        except Exception as e:
            self.logger.error(f"[get_airlines_list] Error: {e}")
            return []

    async def _get_guest_office_id(self, redirection_base_url: str, from_airport: str, to_airport: str) -> str:
        """Get guest office ID for the specified route."""
        try:
            url = f"{redirection_base_url}/api/Booking/ConditionalparamWithOfficeId"

            json_request = {
                "Channel": "DESKTOP",
                "Flow": "REVENUE",
                "Origin": from_airport,
                "MarketUnit": "SA",
                "FromAirport": from_airport,
                "ToAirport": to_airport,
                "isnewofficeid": False,
            }

            payload = {"jsonRequest": json.dumps(json_request)}

            headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload, headers=headers)

                if response.status_code == 200:
                    data = response.json()
                    office_id = data.get("data", {}).get("OfficeID", "")
                    self.logger.info(f"[get_guest_office_id] Office ID for {from_airport}→{to_airport}: {office_id}")
                    return office_id
                else:
                    self.logger.error(f"[get_guest_office_id] Failed with status {response.status_code}")
                    return ""

        except Exception as e:
            self.logger.error(f"[get_guest_office_id] Error: {e}")
            return ""

    def _build_airbounds_payload(
        self,
        travel_class: str,
        passenger_details: list,
        access_token: str,
        session_id: str,
        non_stop: str,
        airports_list: list,
        travel_plan: dict,
        is_direct_flight: bool = False,
        selected_air_bound_id: str = "",
    ) -> dict:
        """Build the AirBounds search API payload."""
        try:
            num_passengers = len(passenger_details)

            origin_city_name = travel_plan.get("origin_city_name")
            destination_city_name = travel_plan.get("destination_city_name")
            travel_date = travel_plan.get("departure_date")

            # Find airport codes
            origin_airport = next((a for a in airports_list if a.get("airportName") == origin_city_name), {})
            dest_airport = next((a for a in airports_list if a.get("airportName") == destination_city_name), {})

            origin_city_code = origin_airport.get("airportCode", "")
            destination_city_code = dest_airport.get("airportCode", "")

            if not origin_city_code or not destination_city_code:
                return {"error": f"❌ Could not find airport codes for {origin_city_name} or {destination_city_name}"}

            mapped_origin_region = origin_airport.get("additionalRegion", "")
            mapped_dest_region = dest_airport.get("additionalRegion", "")

            # Fare family mapping
            fare_families = {"GUEST": "NCFFGUESTN", "BUSINESS": "NCFFBUSN", "FIRST": "NCFFFIRSTN"}

            # Build travelers array
            travelers = [{"passengerTypeCode": "ADT"} for _ in range(num_passengers)]

            # Build itinerary
            itinerary = {
                "originLocationCode": origin_city_code,
                "destinationLocationCode": destination_city_code,
                "departureDateTime": travel_date,
                "directFlights": is_direct_flight,
                "isRequestedBound": True,
            }

            # Build request body
            body = {
                "airBoundsSearchInputs": {
                    "travelers": travelers,
                    "itineraries": [itinerary],
                    "commercialFareFamilies": [fare_families.get(travel_class, "NCFFGUESTN")],
                    "searchPreferences": {
                        "showMilesPrice": False,
                        "showUnavailableEntries": False,
                        "includeWaitlist": False,
                        "showSoldOut": False,
                    },
                },
                "promoAvailabilityInputs": {},
                "fromRegion": mapped_origin_region,
                "toRegion": mapped_dest_region,
            }

            # Add selected air bound ID if provided (for round trip return search)
            if selected_air_bound_id:
                body["airBoundsSearchInputs"]["selectedAirBoundIds"] = [selected_air_bound_id]

            self.logger.info(
                f"[build_airbounds_payload] Payload built: {origin_city_code}→{destination_city_code}, "
                f"{num_passengers} pax, {travel_class} class"
            )

            return {
                "payload": json.dumps(body),
                "sessionId": session_id,
                "accessToken": access_token,
                "originCityCode": origin_city_code,
                "destinationCityCode": destination_city_code,
            }

        except Exception as e:
            self.logger.error(f"[build_airbounds_payload] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"error": "❌ Failed to build search request. Please try again."}

    def _build_roundtrip_outbound_payload(
        self,
        travel_class: str,
        passenger_details: list,
        access_token: str,
        session_id: str,
        non_stop: str,
        airports_list: list,
        outbound_segment: dict,
        return_segment: dict,
        is_direct_flight: bool = True,
    ) -> dict:
        """Build the AirBounds search API payload for round trip outbound search."""
        try:
            num_passengers = len(passenger_details)

            # Get outbound segment details
            origin_city_name = outbound_segment.get("origin_city_name")
            destination_city_name = outbound_segment.get("destination_city_name")
            outbound_date = outbound_segment.get("departure_date")

            # Get return segment details
            return_date = return_segment.get("departure_date")

            # Find airport codes
            origin_airport = next((a for a in airports_list if a.get("airportName") == origin_city_name), {})
            dest_airport = next((a for a in airports_list if a.get("airportName") == destination_city_name), {})

            origin_city_code = origin_airport.get("airportCode", "")
            destination_city_code = dest_airport.get("airportCode", "")

            if not origin_city_code or not destination_city_code:
                return {"error": f"❌ Could not find airport codes for {origin_city_name} or {destination_city_name}"}

            mapped_origin_region = origin_airport.get("additionalRegion", "")
            mapped_dest_region = dest_airport.get("additionalRegion", "")

            # Fare family mapping
            fare_families = {"GUEST": "NCFFGUESTN", "BUSINESS": "NCFFBUSN", "FIRST": "NCFFFIRSTN"}

            # Build travelers array
            travelers = [{"passengerTypeCode": "ADT"} for _ in range(num_passengers)]

            # Build itineraries - for round trip outbound, we need BOTH legs
            itineraries = [
                {
                    "originLocationCode": origin_city_code,
                    "destinationLocationCode": destination_city_code,
                    "departureDateTime": outbound_date,
                    "directFlights": is_direct_flight,
                    "isRequestedBound": True,
                },
                {
                    "originLocationCode": destination_city_code,
                    "destinationLocationCode": origin_city_code,
                    "departureDateTime": return_date,
                    "directFlights": non_stop.lower() == "yes",
                    "isRequestedBound": False,
                },
            ]

            # Build request body
            body = {
                "airBoundsSearchInputs": {
                    "travelers": travelers,
                    "itineraries": itineraries,
                    "commercialFareFamilies": [fare_families.get(travel_class, "NCFFGUESTN")],
                    "searchPreferences": {
                        "showMilesPrice": False,
                        "showUnavailableEntries": False,
                        "includeWaitlist": False,
                        "showSoldOut": False,
                    },
                },
                "promoAvailabilityInputs": {},
                "fromRegion": mapped_origin_region,
                "toRegion": mapped_dest_region,
            }

            self.logger.info(
                f"[build_roundtrip_outbound_payload] Payload built: {origin_city_code}↔{destination_city_code}, "
                f"{num_passengers} pax, {travel_class} class, directFlight: {is_direct_flight}"
            )

            return {
                "payload": json.dumps(body),
                "sessionId": session_id,
                "accessToken": access_token,
                "originCityCode": origin_city_code,
                "destinationCityCode": destination_city_code,
            }

        except Exception as e:
            self.logger.error(f"[build_roundtrip_outbound_payload] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"error": "❌ Failed to build search request. Please try again."}

    def _build_roundtrip_inbound_payload(
        self,
        travel_class: str,
        passenger_details: list,
        access_token: str,
        session_id: str,
        non_stop: str,
        airports_list: list,
        outbound_segment: dict,
        return_segment: dict,
        selected_air_bound_id: str,
    ) -> dict:
        """Build the AirBounds search API payload for round trip inbound/return search."""
        try:
            num_passengers = len(passenger_details)

            # Get outbound segment details (first leg in the payload)
            origin_city_name = outbound_segment.get("origin_city_name")
            destination_city_name = outbound_segment.get("destination_city_name")
            outbound_date = outbound_segment.get("departure_date")

            # Get return segment details (second leg in the payload)
            return_date = return_segment.get("departure_date")

            # Find airport codes
            origin_airport = next((a for a in airports_list if a.get("airportName") == origin_city_name), {})
            dest_airport = next((a for a in airports_list if a.get("airportName") == destination_city_name), {})

            origin_city_code = origin_airport.get("airportCode", "")
            destination_city_code = dest_airport.get("airportCode", "")

            if not origin_city_code or not destination_city_code:
                return {"error": f"❌ Could not find airport codes for {origin_city_name} or {destination_city_name}"}

            mapped_origin_region = origin_airport.get("additionalRegion", "")
            mapped_dest_region = dest_airport.get("additionalRegion", "")

            # Fare family mapping
            fare_families = {"GUEST": "NCFFGUESTN", "BUSINESS": "NCFFBUSN", "FIRST": "NCFFFIRSTN"}

            # Build travelers array
            travelers = [{"passengerTypeCode": "ADT"} for _ in range(num_passengers)]

            # Build itineraries - for return/inbound, we need BOTH legs with selectedBoundId
            # First leg: outbound (isRequestedBound: False)
            # Second leg: return (isRequestedBound: True)
            itineraries = [
                {
                    "originLocationCode": origin_city_code,
                    "destinationLocationCode": destination_city_code,
                    "departureDateTime": outbound_date,
                    "directFlights": non_stop.lower() == "yes",
                    "isRequestedBound": False,
                },
                {
                    "originLocationCode": destination_city_code,
                    "destinationLocationCode": origin_city_code,
                    "departureDateTime": return_date,
                    "directFlights": True,
                    "isRequestedBound": True,
                },
            ]

            # Build request body with selectedBoundId
            # Note: fromRegion and toRegion are swapped for return flight
            body = {
                "airBoundsSearchInputs": {
                    "travelers": travelers,
                    "itineraries": itineraries,
                    "commercialFareFamilies": [fare_families.get(travel_class, "NCFFGUESTN")],
                    "selectedBoundId": selected_air_bound_id,
                    "searchPreferences": {
                        "showMilesPrice": False,
                        "showUnavailableEntries": False,
                        "includeWaitlist": False,
                        "showSoldOut": False,
                    },
                },
                "promoAvailabilityInputs": {},
                "fromRegion": mapped_dest_region,
                "toRegion": mapped_origin_region,
            }

            self.logger.info(
                f"[build_roundtrip_inbound_payload] Payload built: {destination_city_code}→{origin_city_code}, "
                f"{num_passengers} pax, {travel_class} class, selectedBoundId: {selected_air_bound_id}"
            )

            return {
                "payload": json.dumps(body),
                "sessionId": session_id,
                "accessToken": access_token,
                "originCityCode": origin_city_code,
                "destinationCityCode": destination_city_code,
            }

        except Exception as e:
            self.logger.error(f"[build_roundtrip_inbound_payload] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"error": "❌ Failed to build search request. Please try again."}

    def _build_multicity_leg1_payload(
        self,
        travel_class: str,
        passenger_details: list,
        access_token: str,
        session_id: str,
        airports_list: list,
        first_leg: dict,
        second_leg: dict,
        is_direct_flight: bool = True,
    ) -> dict:
        """Build the AirBounds search API payload for multi-city leg 1 search."""
        try:
            num_passengers = len(passenger_details)

            # Get first leg details
            origin_city_name_leg1 = first_leg.get("origin_city_name")
            destination_city_name_leg1 = first_leg.get("destination_city_name")
            departure_date_leg1 = first_leg.get("departure_date")

            # Get second leg details
            origin_city_name_leg2 = second_leg.get("origin_city_name")
            destination_city_name_leg2 = second_leg.get("destination_city_name")
            departure_date_leg2 = second_leg.get("departure_date")

            # Find airport codes for both legs
            origin_airport_leg1 = next((a for a in airports_list if a.get("airportName") == origin_city_name_leg1), {})
            dest_airport_leg1 = next(
                (a for a in airports_list if a.get("airportName") == destination_city_name_leg1), {}
            )

            origin_airport_leg2 = next((a for a in airports_list if a.get("airportName") == origin_city_name_leg2), {})
            dest_airport_leg2 = next(
                (a for a in airports_list if a.get("airportName") == destination_city_name_leg2), {}
            )

            origin_city_code_leg1 = origin_airport_leg1.get("airportCode", "")
            destination_city_code_leg1 = dest_airport_leg1.get("airportCode", "")

            origin_city_code_leg2 = origin_airport_leg2.get("airportCode", "")
            destination_city_code_leg2 = dest_airport_leg2.get("airportCode", "")

            if not origin_city_code_leg1 or not destination_city_code_leg1:
                return {
                    "error": f"❌ Could not find airport codes for {origin_city_name_leg1} or {destination_city_name_leg1}"
                }

            if not origin_city_code_leg2 or not destination_city_code_leg2:
                return {
                    "error": f"❌ Could not find airport codes for {origin_city_name_leg2} or {destination_city_name_leg2}"
                }

            mapped_origin_region_leg1 = origin_airport_leg1.get("additionalRegion", "")
            mapped_dest_region_leg2 = dest_airport_leg2.get("additionalRegion", "")

            # Fare family mapping
            fare_families = {"GUEST": "NCFFGUESTN", "BUSINESS": "NCFFBUSN", "FIRST": "NCFFFIRSTN"}

            # Build travelers array
            travelers = [{"passengerTypeCode": "ADT"} for _ in range(num_passengers)]

            # Format dates
            formatted_date_leg1 = (
                departure_date_leg1.split("T")[0] + "T00:00:00.000"
                if "T" in departure_date_leg1
                else departure_date_leg1 + "T00:00:00.000"
            )
            formatted_date_leg2 = (
                departure_date_leg2.split("T")[0] + "T00:00:00.000"
                if "T" in departure_date_leg2
                else departure_date_leg2 + "T00:00:00.000"
            )

            # Build itineraries - for multi-city leg 1, we need BOTH legs
            # Leg 1: isRequestedBound = True (we're searching for this)
            # Leg 2: isRequestedBound = False (placeholder)
            itineraries = [
                {
                    "originLocationCode": origin_city_code_leg1,
                    "destinationLocationCode": destination_city_code_leg1,
                    "departureDateTime": formatted_date_leg1,
                    "directFlights": is_direct_flight,
                    "isRequestedBound": True,
                },
                {
                    "originLocationCode": origin_city_code_leg2,
                    "destinationLocationCode": destination_city_code_leg2,
                    "departureDateTime": formatted_date_leg2,
                    "directFlights": True,
                    "isRequestedBound": False,
                },
            ]

            # Build request body
            # fromRegion is from leg 1 origin, toRegion is from leg 2 destination
            body = {
                "airBoundsSearchInputs": {
                    "travelers": travelers,
                    "itineraries": itineraries,
                    "commercialFareFamilies": [fare_families.get(travel_class, "NCFFGUESTN")],
                    "searchPreferences": {
                        "showMilesPrice": False,
                        "showUnavailableEntries": False,
                        "includeWaitlist": False,
                        "showSoldOut": False,
                    },
                },
                "promoAvailabilityInputs": {},
                "fromRegion": mapped_origin_region_leg1,
                "toRegion": mapped_dest_region_leg2,
            }

            self.logger.info(
                f"[build_multicity_leg1_payload] Payload built: {origin_city_code_leg1}→{destination_city_code_leg1}, "
                f"{num_passengers} pax, {travel_class} class, directFlight: {is_direct_flight}"
            )

            return {
                "payload": json.dumps(body),
                "sessionId": session_id,
                "accessToken": access_token,
                "originCityCode": origin_city_code_leg1,
                "destinationCityCode": destination_city_code_leg1,
            }

        except Exception as e:
            self.logger.error(f"[build_multicity_leg1_payload] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"error": "❌ Failed to build search request. Please try again."}

    def _build_multicity_leg2_payload(
        self,
        travel_class: str,
        passenger_details: list,
        access_token: str,
        session_id: str,
        airports_list: list,
        first_leg: dict,
        second_leg: dict,
        selected_leg1_air_bound_id: str,
    ) -> dict:
        """Build the AirBounds search API payload for multi-city leg 2 search."""
        try:
            num_passengers = len(passenger_details)

            # Get first leg details
            origin_city_name_leg1 = first_leg.get("origin_city_name")
            destination_city_name_leg1 = first_leg.get("destination_city_name")
            departure_date_leg1 = first_leg.get("departure_date")

            # Get second leg details
            origin_city_name_leg2 = second_leg.get("origin_city_name")
            destination_city_name_leg2 = second_leg.get("destination_city_name")
            departure_date_leg2 = second_leg.get("departure_date")

            # Find airport codes for both legs
            origin_airport_leg1 = next((a for a in airports_list if a.get("airportName") == origin_city_name_leg1), {})
            dest_airport_leg1 = next(
                (a for a in airports_list if a.get("airportName") == destination_city_name_leg1), {}
            )

            origin_airport_leg2 = next((a for a in airports_list if a.get("airportName") == origin_city_name_leg2), {})
            dest_airport_leg2 = next(
                (a for a in airports_list if a.get("airportName") == destination_city_name_leg2), {}
            )

            origin_city_code_leg1 = origin_airport_leg1.get("airportCode", "")
            destination_city_code_leg1 = dest_airport_leg1.get("airportCode", "")

            origin_city_code_leg2 = origin_airport_leg2.get("airportCode", "")
            destination_city_code_leg2 = dest_airport_leg2.get("airportCode", "")

            if not origin_city_code_leg1 or not destination_city_code_leg1:
                return {
                    "error": f"❌ Could not find airport codes for {origin_city_name_leg1} or {destination_city_name_leg1}"
                }

            if not origin_city_code_leg2 or not destination_city_code_leg2:
                return {
                    "error": f"❌ Could not find airport codes for {origin_city_name_leg2} or {destination_city_name_leg2}"
                }

            mapped_origin_region_leg1 = origin_airport_leg1.get("additionalRegion", "")
            mapped_dest_region_leg2 = dest_airport_leg2.get("additionalRegion", "")

            # Fare family mapping
            fare_families = {"GUEST": "NCFFGUESTN", "BUSINESS": "NCFFBUSN", "FIRST": "NCFFFIRSTN"}

            # Build travelers array
            travelers = [{"passengerTypeCode": "ADT"} for _ in range(num_passengers)]

            # Format dates
            formatted_date_leg1 = (
                departure_date_leg1.split("T")[0] + "T00:00:00.000"
                if "T" in departure_date_leg1
                else departure_date_leg1 + "T00:00:00.000"
            )
            formatted_date_leg2 = (
                departure_date_leg2.split("T")[0] + "T00:00:00.000"
                if "T" in departure_date_leg2
                else departure_date_leg2 + "T00:00:00.000"
            )

            # Build itineraries - for multi-city leg 2, we need BOTH legs with selectedBoundId
            # Leg 1: isRequestedBound = False (already selected)
            # Leg 2: isRequestedBound = True (we're searching for this)
            itineraries = [
                {
                    "originLocationCode": origin_city_code_leg1,
                    "destinationLocationCode": destination_city_code_leg1,
                    "departureDateTime": formatted_date_leg1,
                    "directFlights": True,
                    "isRequestedBound": False,
                },
                {
                    "originLocationCode": origin_city_code_leg2,
                    "destinationLocationCode": destination_city_code_leg2,
                    "departureDateTime": formatted_date_leg2,
                    "directFlights": True,
                    "isRequestedBound": True,
                },
            ]

            # Build request body with selectedBoundId
            body = {
                "airBoundsSearchInputs": {
                    "travelers": travelers,
                    "itineraries": itineraries,
                    "commercialFareFamilies": [fare_families.get(travel_class, "NCFFGUESTN")],
                    "selectedBoundId": selected_leg1_air_bound_id,
                    "searchPreferences": {
                        "showMilesPrice": False,
                        "showUnavailableEntries": False,
                        "includeWaitlist": False,
                        "showSoldOut": False,
                    },
                },
                "promoAvailabilityInputs": {},
                "fromRegion": mapped_origin_region_leg1,
                "toRegion": mapped_dest_region_leg2,
            }

            self.logger.info(
                f"[build_multicity_leg2_payload] Payload built: {origin_city_code_leg2}→{destination_city_code_leg2}, "
                f"{num_passengers} pax, {travel_class} class, selectedBoundId: {selected_leg1_air_bound_id}"
            )

            return {
                "payload": json.dumps(body),
                "sessionId": session_id,
                "accessToken": access_token,
                "originCityCode": origin_city_code_leg2,
                "destinationCityCode": destination_city_code_leg2,
            }

        except Exception as e:
            self.logger.error(f"[build_multicity_leg2_payload] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"error": "❌ Failed to build search request. Please try again."}

    async def _call_airbounds_api(
        self, base_url: str, payload: str, access_token: str, session_id: str, guest_office_id: str, lang: str
    ) -> dict:
        """Call the AirBounds search API."""
        try:
            url = f"{base_url}/airsearch/search/air-bounds"

            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
            }

            params = {
                "guestOfficeId": guest_office_id,
                # "lang": "ar-SA" if "ar" in lang.lower() else "en-SA"
                "lang": "en-SA",
            }

            self.logger.info(f"[call_airbounds_api] Calling AirBounds API with office ID: {guest_office_id}")

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, content=payload, headers=headers, params=params)

                if response.status_code in [200, 201]:
                    self.logger.info(
                        f"[call_airbounds_api] ✅ AirBounds API call successful with status {response.status_code}"
                    )
                    result = response.json()
                    result["status_code"] = response.status_code
                    return result
                else:
                    self.logger.error(f"[call_airbounds_api] Failed: {response.status_code} - {response.text}")
                    return {
                        "error": "❌ Tell the user that there are no flights in this route.",
                        "status_code": response.status_code,
                    }

        except httpx.TimeoutException:
            self.logger.error("[call_airbounds_api] Request timed out")
            return {"error": "❌ Request timed out. Please try again."}
        except Exception as e:
            self.logger.error(f"[call_airbounds_api] Error: {e}")
            return {"error": "❌ Unable to search for flights. Please try again."}

    # ==========================================================================
    # FLIGHT PARSING AND FILTERING
    # ==========================================================================

    def _parse_flight_results(
        self, airbounds_response: dict, travel_class: str, departure_date: str, airports_list: list
    ) -> dict:
        """Parse flight results from AirBounds API response."""
        try:
            dictionaries = airbounds_response.get("dictionaries", {})
            data = airbounds_response.get("data", {})

            # Find lowest hierarchy for the selected cabin
            cabin_map = {"GUEST": "eco", "BUSINESS": "business", "FIRST": "first"}

            cabin_filter = cabin_map.get(travel_class, "eco")
            fare_families = dictionaries.get("fareFamilyWithServices", {})

            base_fare_category = self._find_lowest_hierarchy(fare_families, cabin_filter)

            if not base_fare_category:
                self.logger.warning(f"[parse_flight_results] No fare category found for {cabin_filter}")
                return {"flights": [], "totalFlightCount": 0}

            self.logger.info(f"[parse_flight_results] Using fare category: {base_fare_category}")

            # Filter air bound groups by fare family
            air_bound_groups = data.get("airBoundGroups", [])
            filtered_groups = []

            for group in air_bound_groups:
                for air_bound in group.get("airBounds", []):
                    if air_bound.get("fareFamilyCode") == base_fare_category:
                        filtered_groups.append({"boundDetails": group["boundDetails"], "airBounds": [air_bound]})
                        break  # Only take first matching air bound per group

            self.logger.info(f"[parse_flight_results] Filtered to {len(filtered_groups)} flight groups")

            # Filter by departure date
            departure_day = departure_date.split("T")[0] if "T" in departure_date else departure_date
            filtered_by_date = self._filter_flights_by_departure_date(filtered_groups, dictionaries, departure_day)

            self.logger.info(f"[parse_flight_results] {len(filtered_by_date)} flights match departure date")

            total_count = len(filtered_by_date)

            # Take top 5 flights
            flight_options = []
            for idx, offer in enumerate(filtered_by_date[:5]):
                flight_option = self._parse_single_flight(offer, idx, dictionaries, airports_list)
                if flight_option:
                    flight_options.append(flight_option)

            self.logger.info(f"[parse_flight_results] Parsed {len(flight_options)} flight options")

            return {"flights": flight_options, "totalFlightCount": total_count}

        except Exception as e:
            self.logger.error(f"[parse_flight_results] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"flights": [], "totalFlightCount": 0}

    def _find_lowest_hierarchy(self, fare_families: dict, cabin_filter: str) -> str:
        """Find the fare family with the lowest hierarchy for the given cabin."""
        filtered = {k: v for k, v in fare_families.items() if v.get("cabin") == cabin_filter}

        if not filtered:
            return ""

        # Find max hierarchy (lowest price tier)
        max_key = max(filtered.keys(), key=lambda k: filtered[k].get("hierarchy", 0))
        return max_key

    def _filter_flights_by_departure_date(self, air_bound_groups: list, dictionaries: dict, target_date: str) -> list:
        """Filter flights by departure date."""
        target_day = target_date  # Already in YYYY-MM-DD format
        filtered = []

        for group in air_bound_groups:
            first_segment_id = group["boundDetails"]["segments"][0]["flightId"]
            first_segment = dictionaries.get("flight", {}).get(first_segment_id)

            if not first_segment:
                continue

            dep_datetime = first_segment.get("departure", {}).get("dateTime", "")
            dep_day = dep_datetime.split("T")[0]

            if dep_day == target_day:
                filtered.append(group)

        return filtered

    def _parse_single_flight(self, offer: dict, idx: int, dictionaries: dict, airports_list: list) -> dict | None:
        """Parse a single flight offer into structured format."""
        try:
            selected_flight = offer["airBounds"][0]
            bound_details = offer["boundDetails"]

            # Extract price information
            total_price_info = selected_flight.get("prices", {}).get("totalPrices", [{}])[0]
            currency_code = total_price_info.get("currencyCode", "SAR")
            currency_meta = dictionaries.get("currency", {}).get(currency_code, {})

            # Calculate price
            total = float(total_price_info.get("total", 0))
            decimal_places = currency_meta.get("decimalPlaces", 2)
            amount = total / (10**decimal_places)

            # Calculate duration
            duration_minutes = bound_details.get("duration", 0)
            hours = duration_minutes // 60
            minutes = duration_minutes % 60
            duration_str = f"{hours}hr {minutes}m"

            # Get air bound ID for later selection
            air_bound_id = selected_flight.get("airBoundId", "")

            journey = {
                "id": idx + 1,
                "airBoundId": air_bound_id,
                "duration": duration_str,
                "priceDetails": {"amount": f"{amount:.2f}", "currency": currency_code},
                "segments": [],
            }

            # Parse segments
            for segment in bound_details.get("segments", []):
                flight_id = segment.get("flightId")
                flight_details = dictionaries.get("flight", {}).get(flight_id, {})

                if not flight_details:
                    continue

                segment_info = self._parse_segment(segment, flight_details, dictionaries)
                if segment_info:
                    journey["segments"].append(segment_info)

            return journey

        except Exception as e:
            self.logger.error(f"[parse_single_flight] Error: {e}")
            return None

    def _parse_segment(self, segment: dict, flight_details: dict, dictionaries: dict) -> dict | None:
        """Parse a single flight segment."""
        try:
            departure = flight_details.get("departure", {})
            arrival = flight_details.get("arrival", {})

            departure_code = departure.get("locationCode", "")
            arrival_code = arrival.get("locationCode", "")

            dep_datetime_str = departure.get("dateTime", "")
            arr_datetime_str = arrival.get("dateTime", "")

            dep_datetime = datetime.fromisoformat(dep_datetime_str.replace("Z", "+00:00"))
            arr_datetime = datetime.fromisoformat(arr_datetime_str.replace("Z", "+00:00"))

            # Calculate duration
            duration_minutes = flight_details.get("duration", 0)
            hours = duration_minutes // 60
            minutes = duration_minutes % 60
            duration_str = f"{hours}hr {minutes}m"

            # Get location details
            locations = dictionaries.get("location", {})
            dep_location = locations.get(departure_code, {})
            arr_location = locations.get(arrival_code, {})

            # Get airline details
            airlines = dictionaries.get("airline", {})
            operating_code = flight_details.get("operatingAirlineCode", "")
            carrier_name = airlines.get(operating_code, operating_code)

            marketing_code = flight_details.get("marketingAirlineCode", "")
            marketing_number = flight_details.get("marketingFlightNumber", "")

            segment_info = {
                "duration": duration_str,
                "departureDateTime": dep_datetime_str,
                "arrivalDateTime": arr_datetime_str,
                "departureCityCode": departure_code,
                "arrivalCityCode": arrival_code,
                "flightNumber": f"{marketing_code}{marketing_number}",
                "departureCityName": dep_location.get("cityName", departure_code),
                "arrivalCityName": arr_location.get("cityName", arrival_code),
                "departureAirportName": dep_location.get("airportName", ""),
                "arrivalAirportName": arr_location.get("airportName", ""),
                "departureAirportTerminal": departure.get("terminal", "NA"),
                "arrivalAirportTerminal": arrival.get("terminal", "NA"),
                "layoverDuration": segment.get("connectionTime", 0) // 60,
                "carrierName": carrier_name,
                "carrierCode": operating_code,
                "departureDate": dep_datetime.strftime("%b %d, %Y"),
                "departureTime": dep_datetime.strftime("%H:%M"),
                "arrivalDate": arr_datetime.strftime("%b %d, %Y"),
                "arrivalTime": arr_datetime.strftime("%H:%M"),
            }

            return segment_info

        except Exception as e:
            self.logger.error(f"[parse_segment] Error: {e}")
            return None

    # ==========================================================================
    # CARD WIDGET BUILDING
    # ==========================================================================

    def _build_flight_card_widget(
        self,
        flight_options: list,
        total_flight_count: int,
        travel_class: str,
        lang: str,
        airlines_list: list,
        redirection_base_url: str,
        channel: str,
        trip_type: str,
        is_outbound: bool = None,
    ) -> dict:
        """Build the flight listing card widget."""
        try:
            # Language mapping
            language_map = {"english": "en-US", "arabic": "ar-SA", "en-us": "en-US", "ar-sa": "ar-SA"}

            lang_key = "english" if "en" in lang.lower() else "arabic"

            labels = {
                "english": {
                    "topHelperText": "Perfect! Now, here are a few options:",
                    "selectFlightPrompt": "Select flight option {{id}}",
                    "selectFlightActionLabel": "Select flight",
                },
                "arabic": {
                    "topHelperText": "رائع! إليك بعض الخيارات:",
                    "selectFlightPrompt": "اختر خيار الرحلة {{id}}",
                    "selectFlightActionLabel": "اختر الرحلة",
                },
            }

            journeys = []

            for flight_option in flight_options:
                segments = flight_option.get("segments", [])

                if not segments:
                    continue

                first_seg = segments[0]
                last_seg = segments[-1]

                # Determine layover type
                layover_type = (
                    "Direct" if len(segments) == 1 else f"{len(segments) - 1} Stop{'s' if len(segments) > 2 else ''}"
                )

                # Build airline info
                airline_info = []
                for seg in segments:
                    carrier_name = seg.get("carrierName", "").capitalize()
                    carrier_code = seg.get("carrierCode", "").upper()
                    logo_url = self._get_airline_logo(airlines_list, carrier_code, redirection_base_url, channel)
                    airline_info.append({carrier_name: logo_url})

                journey = {
                    "id": flight_option.get("id"),
                    "airBoundId": flight_option.get("airBoundId", ""),
                    "flights": [
                        {
                            "departure": {
                                "city": first_seg.get("departureCityName", "").capitalize(),
                                "code": first_seg.get("departureCityCode", ""),
                                "date": first_seg.get("departureDate", ""),
                                "time": first_seg.get("departureTime", ""),
                            },
                            "arrival": {
                                "city": last_seg.get("arrivalCityName", "").capitalize(),
                                "code": last_seg.get("arrivalCityCode", ""),
                                "date": last_seg.get("arrivalDate", ""),
                                "time": last_seg.get("arrivalTime", ""),
                            },
                            "segmentInfo": {
                                "duration": flight_option.get("duration", ""),
                                "type": layover_type,
                                "airline": airline_info,
                                "flightNumber": ", ".join([s.get("flightNumber", "") for s in segments]),
                                "cabin": travel_class.capitalize(),
                            },
                            "priceDetails": flight_option.get("priceDetails", {}),
                        }
                    ],
                }

                journeys.append(journey)

            card_widget = {
                "template": "custom_card",
                "type": "flight_listing",
                "labels": labels[lang_key],
                "payload": {"journeys": journeys, "totalFlightCount": total_flight_count},
                "actions": [
                    {
                        "id": "selectFlight",
                        "type": "prompt",
                        "label": "selectFlightActionLabel",
                        "blob": "",
                        "prompt": "selectFlightPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {
                    "language": language_map.get(lang_key, "en-US"),
                    "vertical": "airline",
                    "customer": "saudia",
                },
            }

            if trip_type == "Round trip" and is_outbound == True:
                voice_summary = "إليك الرحلات المتاحة للرحلة الذهاب. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights for the outbound journey. Please select one from the options below."
                next_action = "Ask the user to select a flight from the available outbound options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."
            elif trip_type == "Round trip" and is_outbound == False:
                voice_summary = "إليك الرحلات المتاحة للرحلة العودة. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights for the inbound journey. Please select one from the options below."
                next_action = "FIRST, briefly summarize the outbound flight that the user previously selected (mention the source city, destination city, and departure date/time). Confirm that the outbound flight has been noted. THEN ask the user to select a flight from the available inbound options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."
            elif trip_type == "Multi-city" and is_outbound == True:
                voice_summary = "إليك الرحلات المتاحة للمرحلة الأولى من رحلتك متعددة المدن. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights for leg 1 of your multi-city trip. Please select one from the options below."
                next_action = "Ask the user to select a flight from the available leg 1 options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."
            elif trip_type == "Multi-city" and is_outbound == False:
                voice_summary = "إليك الرحلات المتاحة للمرحلة الثانية من رحلتك متعددة المدن. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights for leg 2 of your multi-city trip. Please select one from the options below."
                next_action = "FIRST, briefly summarize the leg 1 flight that the user previously selected (mention the source city, destination city, and departure date/time). Confirm that leg 1 has been noted. THEN ask the user to select a flight from the available leg 2 options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."
            elif trip_type == "One-way":
                voice_summary = "إليك الرحلات المتاحة. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights. Please select one from the options below."
                next_action = "Ask the user to select a flight from the available options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."
            else:
                voice_summary = "إليك الرحلات المتاحة. يرجى اختيار واحدة من الخيارات أدناه." if lang.lower() == "arabic" else "Here are your available flights. Please select one from the options below."
                next_action = "Ask the user to select a flight from the available options. If the user explicitly selects a flight, proceed with fare selection using the get_fare_options tool."

            return {
                "card_widget": card_widget,
                "next_action": next_action,
                "voice_summary": voice_summary,
                "flights": journeys
            }

        except Exception as e:
            self.logger.error(f"[build_flight_card_widget] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "card_widget": "{}",
                "next_action": "Unable to display flight results. Please try again.",
                "flights": [],
            }

    def _build_multicity_card_widget(
        self,
        first_leg_flights: list,
        second_leg_flights: list,
        first_leg_count: int,
        second_leg_count: int,
        travel_class: str,
        lang: str,
        airlines_list: list,
        redirection_base_url: str,
        channel: str,
    ) -> dict:
        """Build card widget for multi-city flights."""
        try:
            # For multi-city, we show both legs in a combined view
            # Build separate card widgets for each leg and combine

            language_map = {"english": "en-US", "arabic": "ar-SA"}

            lang_key = "english" if "en" in lang.lower() else "arabic"

            labels = {
                "english": {
                    "topHelperText": "Perfect! Here are flight options for your multi-city trip:",
                    "leg1Label": "Leg 1",
                    "leg2Label": "Leg 2",
                    "selectFlightPrompt": "Select flight option {{id}} for leg {{leg}}",
                    "selectFlightActionLabel": "Select flights",
                },
                "arabic": {
                    "topHelperText": "رائع! إليك خيارات الرحلات لرحلتك متعددة المدن:",
                    "leg1Label": "المرحلة ١",
                    "leg2Label": "المرحلة ٢",
                    "selectFlightPrompt": "اختر خيار الرحلة {{id}} للمرحلة {{leg}}",
                    "selectFlightActionLabel": "اختر الرحلات",
                },
            }

            # Build journeys for leg 1
            leg1_journeys = []
            for flight_option in first_leg_flights[:5]:
                journey = self._build_journey_from_flight(
                    flight_option, airlines_list, redirection_base_url, channel, travel_class
                )
                if journey:
                    leg1_journeys.append(journey)

            # Build journeys for leg 2
            leg2_journeys = []
            for flight_option in second_leg_flights[:5]:
                journey = self._build_journey_from_flight(
                    flight_option, airlines_list, redirection_base_url, channel, travel_class
                )
                if journey:
                    leg2_journeys.append(journey)

            card_widget = {
                "template": "custom_card",
                "type": "multicity_flight_listing",
                "labels": labels[lang_key],
                "payload": {
                    "leg1": {"journeys": leg1_journeys, "totalFlightCount": first_leg_count},
                    "leg2": {"journeys": leg2_journeys, "totalFlightCount": second_leg_count},
                },
                "actions": [
                    {
                        "id": "selectFlights",
                        "type": "prompt",
                        "label": "selectFlightActionLabel",
                        "blob": "",
                        "prompt": "selectFlightPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {
                    "language": language_map.get(lang_key, "en-US"),
                    "vertical": "airline",
                    "customer": "saudia",
                },
            }

            next_action = """
Now STRICTLY follow the below steps:
- Step 1: Ask the user to choose flights for BOTH legs of their multi-city trip.
- Step 2: Once the user selects flights for both legs, proceed with fare selection.

If the user wants to see more flight options, call the show_next_flight_options tool.
"""

            return {"card_widget": card_widget, "next_action": next_action}

        except Exception as e:
            self.logger.error(f"[build_multicity_card_widget] Error: {e}")
            return {
                "card_widget": "{}",
                "next_action": "Unable to display multi-city flight results. Please try again.",
            }

    def _build_journey_from_flight(
        self, flight_option: dict, airlines_list: list, redirection_base_url: str, channel: str, travel_class: str
    ) -> dict | None:
        """Build a journey object from a flight option."""
        try:
            segments = flight_option.get("segments", [])

            if not segments:
                return None

            first_seg = segments[0]
            last_seg = segments[-1]

            # Determine layover type
            layover_type = (
                "Direct" if len(segments) == 1 else f"{len(segments) - 1} Stop{'s' if len(segments) > 2 else ''}"
            )

            # Build airline info
            airline_info = []
            for seg in segments:
                carrier_name = seg.get("carrierName", "").capitalize()
                carrier_code = seg.get("carrierCode", "").upper()
                logo_url = self._get_airline_logo(airlines_list, carrier_code, redirection_base_url, channel)
                airline_info.append({carrier_name: logo_url})

            return {
                "id": flight_option.get("id"),
                "airBoundId": flight_option.get("airBoundId", ""),
                "flights": [
                    {
                        "departure": {
                            "city": first_seg.get("departureCityName", "").capitalize(),
                            "code": first_seg.get("departureCityCode", ""),
                            "date": first_seg.get("departureDate", ""),
                            "time": first_seg.get("departureTime", ""),
                        },
                        "arrival": {
                            "city": last_seg.get("arrivalCityName", "").capitalize(),
                            "code": last_seg.get("arrivalCityCode", ""),
                            "date": last_seg.get("arrivalDate", ""),
                            "time": last_seg.get("arrivalTime", ""),
                        },
                        "segmentInfo": {
                            "duration": flight_option.get("duration", ""),
                            "type": layover_type,
                            "airline": airline_info,
                            "flightNumber": ", ".join([s.get("flightNumber", "") for s in segments]),
                            "cabin": travel_class.capitalize(),
                        },
                        "priceDetails": flight_option.get("priceDetails", {}),
                    }
                ],
            }
        except Exception as e:
            self.logger.error(f"[build_journey_from_flight] Error: {e}")
            return None

    def _get_airline_logo(self, airlines_list: list, carrier_code: str, redirection_base_url: str, channel: str) -> str:
        """Get airline logo URL for the given carrier code."""
        try:
            airline = next((a for a in airlines_list if a.get("airlineCode") == carrier_code), None)

            if airline and airline.get("logo"):
                return f"{redirection_base_url}{airline['logo']}"
            else:
                # Return default logo
                return f"{redirection_base_url}/images/airlines/default.png"

        except Exception as e:
            self.logger.error(f"[get_airline_logo] Error: {e}")
            return ""

    # ==========================================================================
    # SESSION MANAGEMENT
    # ==========================================================================

    async def _store_empty_flight_results(
        self, thread_id: str, session_data: dict, trip_type: str, travel_plans: str = None, cabin_class: str = None
    ) -> None:
        """Store empty flight results in session."""
        try:
            session_data["air_bounds_response"] = {}
            session_data["flights"] = []
            session_data["flight_search_card_widget"] = "{}"
            session_data["total_flight_count"] = 0
            session_data["trip_type"] = trip_type

            # Store travel plans and cabin class if provided
            if travel_plans:
                session_data["travelPlans"] = travel_plans
            if cabin_class:
                session_data["cabin_class"] = cabin_class

            store = get_store()
            await set_session(store, thread_id, session_data)

            self.logger.info("[store_empty_flight_results] Stored empty flight results in session")

        except Exception as e:
            self.logger.error(f"[store_empty_flight_results] Error: {e}")


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
search_flight_service = SearchFlightService()
