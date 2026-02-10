"""
Fare Options Service - Handles fare options retrieval and processing for flight bookings
"""

import json
import random
import string
import traceback

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class FareOptionsService:
    """Service class for fare options operations."""

    def __init__(self):
        """Initialize the Fare Options service."""
        self.logger = logger

    # ==========================================================================
    # PUBLIC METHODS - FARE OPTIONS
    # ==========================================================================

    async def get_fare_options(
        self, thread_id: str, session_data: dict, selected_flight_option: int, trip_type: str, lang: str = "English"
    ) -> dict:
        """
        Get fare options for a selected flight.

        Complete workflow with three different flows:
        1. Normal Flow (new booking)
        2. Multicity Flow (multicity booking)
        3. Manage Booking Flow (modify existing booking)

        Args:
            thread_id: Thread ID
            session_data: Session data
            selected_flight_option: Index of selected flight (1-based)
            trip_type: Trip type (One-way, Round, Multi-city)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action, card_widget, trip_type, and fare_category
        """
        try:
            # Step 1: Get all session variables first
            booking_intent = session_data.get("booking_intent", "")
            multicityRoute = session_data.get("multicityRoute", "false")

            # Step 2: Logging
            self.logger.info("[get_fare_options] Starting fare options retrieval")
            self.logger.info(
                f"[get_fare_options] selected_flight_option: {selected_flight_option}, trip_type: {trip_type}, lang: {lang}"
            )
            self.logger.info(f"[get_fare_options] booking_intent: {booking_intent}, multicityRoute: {multicityRoute}")

            # Step 3: Determine flow
            is_manage_booking = "manage_booking" in booking_intent.lower()
            is_multicity = multicityRoute == "true"

            # Step 4: Route to appropriate flow
            if is_manage_booking:
                self.logger.info("[get_fare_options] Using MANAGE BOOKING flow")
                return await self._handle_manage_booking_flow(
                    thread_id, session_data, selected_flight_option, trip_type, lang
                )
            elif is_multicity:
                self.logger.info("[get_fare_options] Using MULTICITY flow")
                return await self._handle_multicity_flow(
                    thread_id, session_data, selected_flight_option, trip_type, lang
                )
            else:
                self.logger.info("[get_fare_options] Using NORMAL flow")
                return await self._handle_normal_flow(thread_id, session_data, selected_flight_option, trip_type, lang)

        except Exception as e:
            self.logger.error(f"[get_fare_options] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while fetching fare options. Please try again."}

    # ==========================================================================
    # NORMAL FLOW (NEW BOOKING)
    # ==========================================================================

    async def _handle_normal_flow(
        self, thread_id: str, session_data: dict, selected_flight_option: int, trip_type: str, lang: str
    ) -> dict:
        """Handle normal new booking flow."""
        # Get air_bounds_response
        air_bounds_response = session_data.get("air_bounds_response")
        if not air_bounds_response:
            return {"next_action": "Please search for flights first."}

        # Parse response
        parsed_response = self._parse_response(air_bounds_response)
        dictionaries = parsed_response.get("dictionaries", {})

        # Get selected air bound
        air_bound_groups = parsed_response.get("data", {}).get("airBoundGroups", [])
        if selected_flight_option < 1 or selected_flight_option > len(air_bound_groups):
            return {"next_action": f"Invalid flight option. Select between 1 and {len(air_bound_groups)}."}

        selected_air_bound = air_bound_groups[selected_flight_option - 1]

        # Get flights from session and extract selected_flight
        flights = session_data.get("flights", [])
        if isinstance(flights, str):
            try:
                parsed_flights = json.loads(flights)
            except:
                parsed_flights = flights
        else:
            parsed_flights = flights

        if selected_flight_option < 1 or selected_flight_option > len(parsed_flights):
            return {"next_action": "Invalid flight option."}

        selected_flight = parsed_flights[selected_flight_option - 1]

        # Build fare categories
        fare_categories = self._build_fare_categories_normal(selected_air_bound, dictionaries)

        # Build card widget
        card_widget = card_widgets_service.fare_options_card_widget(fare_categories=fare_categories, lang=lang)

        # Store in session
        store = get_store()
        session_data["fare_categories"] = fare_categories
        session_data["selected_air_bound"] = json.dumps(selected_air_bound)
        session_data["selected_flight"] = json.dumps(selected_flight)
        session_data["trip_type"] = trip_type
        session_data["currency_details"] = json.dumps(dictionaries.get("currency", {}))
        await set_session(store, thread_id, session_data)

        self.logger.info("[get_fare_options] Normal flow complete")

        return {
            "next_action": "Ask the user to select one of the fare options from the available choices. Once the user selects a fare, always proceed with adding the flight to the cart using the add_to_cart tool.",
            "voice_summary": "يرجى اختيار تعرفة لرحلتك." if lang.lower() == "arabic" else "Please select a fare for your flight.",
            "card_widget": card_widget,
            "trip_type": trip_type,
            "fare_category": fare_categories,
        }

    # ==========================================================================
    # MULTICITY FLOW
    # ==========================================================================

    async def _handle_multicity_flow(
        self, thread_id: str, session_data: dict, selected_flight_option: int, trip_type: str, lang: str
    ) -> dict:
        """Handle multicity booking flow."""
        # Get flights multicity
        flights = session_data.get("flights")
        if not flights:
            return {"next_action": "Please search for flights first."}

        # Parse flights and get selected flight
        if isinstance(flights, str):
            parsed_flights = json.loads(flights)
        elif isinstance(flights, list) and len(flights) > 0:
            parsed_flights = json.loads(flights[0].get("flights", "[]"))
        else:
            parsed_flights = flights

        if selected_flight_option < 1 or selected_flight_option > len(parsed_flights):
            return {"next_action": "Invalid flight option."}

        selected_flight = parsed_flights[selected_flight_option - 1]

        # Store selected_flight in session
        session_data["selected_flight"] = selected_flight

        # Get air_bounds_response
        air_bounds_response = session_data.get("air_bounds_response")
        if not air_bounds_response:
            return {"next_action": "Flight data not found. Please search again."}

        # Parse response
        parsed_response = self._parse_response(air_bounds_response)
        dictionaries = parsed_response.get("dictionaries", {})

        # Get selected air bound
        air_bound_groups = parsed_response.get("data", {}).get("airBoundGroups", [])
        if selected_flight_option < 1 or selected_flight_option > len(air_bound_groups):
            return {"next_action": "Invalid flight option."}

        selected_air_bound = air_bound_groups[selected_flight_option - 1]

        # Build fare categories
        fare_categories = self._build_fare_categories_normal(selected_air_bound, dictionaries)

        # Build card widget
        card_widget = card_widgets_service.fare_options_card_widget(fare_categories=fare_categories, lang=lang)

        # Store in session
        store = get_store()
        session_data["fare_categories"] = fare_categories
        session_data["selected_air_bound"] = json.dumps(selected_air_bound)
        session_data["trip_type"] = trip_type
        session_data["currency_details"] = json.dumps(dictionaries.get("currency", {}))
        await set_session(store, thread_id, session_data)

        self.logger.info("[get_fare_options] Multicity flow complete")

        return {
            "next_action": "Ask the user to select one of the fare options from the available choices. Once the user selects a fare, always proceed with adding the flight to the cart using the add_to_cart tool.",
            "voice_summary": "يرجى اختيار تعرفة لرحلتك متعددة المدن." if lang.lower() == "arabic" else "Please select a fare for your multicity flight.",
            "card_widget": card_widget,
            "trip_type": trip_type,
            "fare_category": fare_categories,
        }

    # ==========================================================================
    # MANAGE BOOKING FLOW
    # ==========================================================================

    async def _handle_manage_booking_flow(
        self, thread_id: str, session_data: dict, selected_flight_option: int, trip_type: str, lang: str
    ) -> dict:
        """Handle manage/modify booking flow."""
        # Get flights from session (stored as JSON string by PostgreSQL)
        flights_str = session_data.get("flights_change_flight", "")
        if not flights_str:
            return {"next_action": "Please search for flights first."}

        # Parse flights (always stored as JSON string in session)
        try:
            flights = json.loads(flights_str) if isinstance(flights_str, str) else flights_str
        except:
            return {"next_action": "Error parsing flight data. Please search for flights again."}

        # Validate selected flight option
        if selected_flight_option < 1 or selected_flight_option > len(flights):
            return {"next_action": f"Invalid flight option. Please select a number between 1 and {len(flights)}."}

        selected_flight = flights[selected_flight_option - 1]

        # Get air_bound_exchanges_response from session (stored as JSON string)
        air_bound_exchanges_response_str = session_data.get("air_bounds_response_change_flight", "")
        if not air_bound_exchanges_response_str:
            return {"next_action": "Exchange flight data not found. Please try again."}

        # Parse air_bound_exchanges_response (always stored as JSON string in session)
        try:
            air_bound_exchanges_data = (
                json.loads(air_bound_exchanges_response_str)
                if isinstance(air_bound_exchanges_response_str, str)
                else air_bound_exchanges_response_str
            )
        except:
            return {"next_action": "Error parsing exchange flight data. Please try again."}

        dictionaries = air_bound_exchanges_data.get("dictionaries", {})

        # Get selected air bound exchange
        air_bound_exchange_groups = air_bound_exchanges_data.get("data", {}).get("airBoundExchangeGroups", [])
        if selected_flight_option < 1 or selected_flight_option > len(air_bound_exchange_groups):
            return {"next_action": "Invalid flight option."}

        selected_air_bound_exchange = air_bound_exchange_groups[selected_flight_option - 1]

        # Build fare categories with exchange pricing
        fare_categories, air_bound_id_map = self._build_fare_categories_manage_booking(
            selected_air_bound_exchange, dictionaries
        )

        # Build card widget (Note: card widget uses same structure)
        card_widget = card_widgets_service.fare_options_card_widget(fare_categories=fare_categories, lang=lang)

        # Store in session
        store = get_store()
        session_data["fare_categories_change_flight"] = fare_categories
        session_data["selected_air_bound_change_flight"] = json.dumps(selected_air_bound_exchange)
        session_data["selected_flight_change_flight"] = json.dumps(selected_flight)
        session_data["trip_type_change_flight"] = trip_type
        session_data["currency_details_change_flight"] = json.dumps(dictionaries.get("currency", {}))
        session_data["air_bound_id_map_change_flight"] = air_bound_id_map
        await set_session(store, thread_id, session_data)

        self.logger.info("[get_fare_options] Manage booking flow complete")

        return {
            "next_action": "Ask the user to select one of the fare options from the available choices. Note: 'additionalCollection' is the additional amount to be paid, and 'refund' is the refund amount to be credited - only one will be present. Once the user selects a fare, always proceed with adding the flight to the cart using the add_to_cart tool.",
            "voice_summary": "يرجى اختيار تعرفة لرحلتك." if lang.lower() == "arabic" else "Please select a fare for your flight.",
            "card_widget": card_widget,
            "trip_type": trip_type,
            "fare_category": fare_categories,
        }

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    def _parse_response(self, response):
        """Parse response from session."""
        if isinstance(response, str):
            return json.loads(response)
        elif isinstance(response, list) and len(response) > 0:
            return json.loads(response[0].get("air_bounds_response", "{}"))
        return response

    def _generate_random_string(self, length=20):
        """Generate random string for air_bound_id_map keys."""
        return "".join(random.choices(string.ascii_letters, k=length))

    def _build_fare_categories_normal(self, selected_air_bound, dictionaries):
        """Build fare categories for normal/multicity flow."""
        fare_descriptions = {
            "NSAVERE": "Guest Saver",
            "NBASICE": "Guest Basic",
            "NSEMIFLEXE": "Guest Semi Flex",
            "NFLEXE": "Guest Flex",
            "NBASICB": "Business Basic",
            "NSEMIFLEXB": "Business Semi Flex",
            "NFLEXB": "Business Flex",
            "NFLEXF": "First Flex",
        }

        fare_conditions_dict = dictionaries.get("fareConditions", {})
        service_dict = dictionaries.get("service", {})
        static_fare_rules_dict = dictionaries.get("staticFareRules", {})
        currency_dict = dictionaries.get("currency", {})

        fare_categories = []

        for air_bound in selected_air_bound.get("airBounds", []):
            fare_category = {
                "airBoundId": air_bound.get("airBoundId"),
                "fareFamilyCode": air_bound.get("fareFamilyCode"),
                "fareDescription": fare_descriptions.get(air_bound.get("fareFamilyCode"), "Unknown"),
                "totalPrice": self._extract_total_price(air_bound, currency_dict),
                "allowances": {},
            }

            # Extract all allowances
            fare_category["allowances"]["baggage_allowance"] = self._extract_baggage_allowance(air_bound, service_dict)

            fare_category["allowances"] = self._extract_fare_conditions(
                air_bound, fare_conditions_dict, currency_dict, fare_category["allowances"]
            )

            fare_category["allowances"] = self._extract_no_show_fee(
                air_bound, static_fare_rules_dict, fare_category["allowances"]
            )

            fare_categories.append(fare_category)

        return fare_categories

    def _build_fare_categories_manage_booking(self, selected_air_bound_exchange, dictionaries):
        """Build fare categories for manage booking flow with exchange pricing."""
        fare_descriptions = {
            "NSAVERE": "Guest Saver",
            "NBASICE": "Guest Basic",
            "NSEMIFLEXE": "Guest Semi Flex",
            "NFLEXE": "Guest Flex",
            "NBASICB": "Business Basic",
            "NSEMIFLEXB": "Business Semi Flex",
            "NFLEXB": "Business Flex",
            "NFLEXF": "First Flex",
        }

        arabic_label_map = {
            "Guest Saver": "ضيافة توفير",
            "Guest Basic": "ضيافة أساسية",
            "Guest Semi Flex": "ضيافة شبه مرنة",
            "Guest Flex": "ضيافة مرنة",
            "Business Basic": "أعمال أساسية",
            "Business Semi Flex": "أعمال شبه مرنه",
            "Business Flex": "أعمال مرنة",
            "First Flex": "أولى مرنة",
        }

        fare_conditions_dict = dictionaries.get("fareConditions", {})
        service_dict = dictionaries.get("service", {})
        currency_dict = dictionaries.get("currency", {})

        fare_categories = []
        air_bound_id_map = {}

        for air_bound in selected_air_bound_exchange.get("airBounds", []):
            # Generate random key for mapping
            random_key = self._generate_random_string()
            air_bound_id_map[random_key] = air_bound.get("airBoundId")

            fare_description = fare_descriptions.get(air_bound.get("fareFamilyCode"), "Unknown")

            # Extract exchange prices
            exchange_prices = air_bound.get("airOffer", {}).get("prices", {}).get("exchangePrices", {})

            # Additional collection
            additional_collection = {"amount": "0", "currency": "NA"}
            if exchange_prices.get("additionalCollection"):
                ac = exchange_prices["additionalCollection"]
                currency_code = ac.get("currencyCode", "SAR")
                decimal_places = currency_dict.get(currency_code, {}).get("decimalPlaces", 2)
                amount = float(ac.get("value", 0)) / (10**decimal_places)
                additional_collection = {"amount": f"{amount:.2f}", "currency": currency_code}

            # Refund
            refund = {"amount": "0", "currency": "NA"}
            if exchange_prices.get("refund"):
                rf = exchange_prices["refund"]
                currency_code = rf.get("currencyCode", "SAR")
                decimal_places = currency_dict.get(currency_code, {}).get("decimalPlaces", 2)
                amount = float(rf.get("value", 0)) / (10**decimal_places)
                refund = {"amount": f"{amount:.2f}", "currency": currency_code}

            fare_category = {
                "airBoundId": random_key,  # Use random key, not actual airBoundId
                "fareFamilyCode": air_bound.get("fareFamilyCode"),
                "fareDescription": fare_description,
                "fareDescriptionArabic": arabic_label_map.get(fare_description, ""),
                "totalPrice": self._extract_total_price(air_bound, currency_dict),
                "additionalCollection": additional_collection,
                "refund": refund,
                "allowances": {},
            }

            # Extract allowances
            fare_category["allowances"]["baggage_allowance"] = self._extract_baggage_allowance(air_bound, service_dict)

            fare_category["allowances"] = self._extract_fare_conditions_manage(
                air_bound, fare_conditions_dict, currency_dict, fare_category["allowances"]
            )

            fare_categories.append(fare_category)

        return fare_categories, air_bound_id_map

    def _extract_total_price(self, air_bound, currency_dict):
        """Extract and format total price."""
        try:
            total_prices = air_bound.get("prices", {}).get("totalPrices", [])
            if not total_prices:
                return {"amount": "0.00", "currency": "SAR"}

            price_info = total_prices[0]
            currency_code = price_info.get("currencyCode", "SAR")
            total_raw = float(price_info.get("total", 0))
            decimal_places = currency_dict.get(currency_code, {}).get("decimalPlaces", 2)
            amount = total_raw / (10**decimal_places)

            return {"amount": f"{amount:.2f}", "currency": currency_code}
        except Exception as e:
            self.logger.error(f"[get_fare_options] Error extracting price: {e}")
            return {"amount": "0.00", "currency": "SAR"}

    def _extract_baggage_allowance(self, air_bound, service_dict):
        """Extract baggage allowance from services."""
        baggage_allowance = {"quantity": 0, "weight": 0, "unit": "kg"}

        try:
            for service in air_bound.get("services", []):
                service_code = service.get("serviceCode")
                service_details = service_dict.get(service_code, {})

                if service_details.get("serviceType") == "freeCheckedBaggage":
                    baggage_policies = service_details.get("baggagePolicyDescriptions", [])
                    if baggage_policies:
                        baggage_policy = baggage_policies[0]
                        quantity = baggage_policy.get("quantity", 0)

                        if quantity > 0:
                            baggage_allowance["quantity"] = quantity

                            baggage_chars = baggage_policy.get("baggageCharacteristics", [])
                            if baggage_chars:
                                policy_details = baggage_chars[0].get("policyDetails", [])
                                for policy in policy_details:
                                    if policy.get("type") == "weight" and policy.get("unit") == "kilogram":
                                        baggage_allowance["weight"] = policy.get("value", 0)
                                        break
        except Exception as e:
            self.logger.error(f"[get_fare_options] Error extracting baggage: {e}")

        return baggage_allowance

    def _extract_fare_conditions(self, air_bound, fare_conditions_dict, currency_dict, allowances):
        """Extract flight change and cancellation conditions."""
        try:
            currency_code = air_bound.get("prices", {}).get("totalPrices", [{}])[0].get("currencyCode", "SAR")
            decimal_places = currency_dict.get(currency_code, {}).get("decimalPlaces", 2)

            for fare_condition_code in air_bound.get("fareConditionsCodes", []):
                fare_condition = fare_conditions_dict.get(fare_condition_code, {})
                category = fare_condition.get("category")
                details = fare_condition.get("details", [])

                if not details:
                    continue

                detail = details[0]

                # Flight change
                if category == "change" and detail.get("defaultDescription") == "isReIssueAllowed":
                    flight_change = {"is_allowed": detail.get("isAllowed", False)}

                    if flight_change["is_allowed"]:
                        penalty = detail.get("penalty", {}).get("price", {})
                        total_raw = float(penalty.get("total", 0))
                        flight_change["price"] = int(total_raw / (10**decimal_places))
                        flight_change["currency"] = penalty.get("currencyCode", currency_code)

                    allowances["flight_change"] = flight_change

                # Cancellation
                if category == "refund" and detail.get("defaultDescription") == "isReFundAllowed":
                    cancellation = {"is_allowed": detail.get("isAllowed", False)}

                    if cancellation["is_allowed"]:
                        penalty = detail.get("penalty", {}).get("price", {})
                        total_raw = float(penalty.get("total", 0))
                        cancellation["price"] = int(total_raw / (10**decimal_places))
                        cancellation["currency"] = penalty.get("currencyCode", currency_code)

                    allowances["cancellation"] = cancellation

        except Exception as e:
            self.logger.error(f"[get_fare_options] Error extracting fare conditions: {e}")

        return allowances

    def _extract_fare_conditions_manage(self, air_bound, fare_conditions_dict, currency_dict, allowances):
        """Extract fare conditions for manage booking (uses isReissueAllowed, isRefundAllowed)."""
        try:
            currency_code = air_bound.get("prices", {}).get("totalPrices", [{}])[0].get("currencyCode", "SAR")
            decimal_places = currency_dict.get(currency_code, {}).get("decimalPlaces", 2)

            for fare_condition_code in air_bound.get("fareConditionsCodes", []):
                fare_condition = fare_conditions_dict.get(fare_condition_code, {})
                category = fare_condition.get("category")
                details = fare_condition.get("details", [])

                if not details:
                    continue

                detail = details[0]

                # Flight change (note: isReissueAllowed vs isReIssueAllowed)
                if category == "change" and detail.get("defaultDescription") in [
                    "isReissueAllowed",
                    "isReIssueAllowed",
                ]:
                    flight_change = {"is_allowed": detail.get("isAllowed", False)}

                    if flight_change["is_allowed"]:
                        penalty = detail.get("penalty", {}).get("price", {})
                        total_raw = float(penalty.get("total", 0))
                        flight_change["price"] = int(total_raw / (10**decimal_places))
                        flight_change["currency"] = penalty.get("currencyCode", currency_code)

                    allowances["flight_change"] = flight_change

                # Cancellation (note: isRefundAllowed vs isReFundAllowed)
                if category == "refund" and detail.get("defaultDescription") in ["isRefundAllowed", "isReFundAllowed"]:
                    cancellation = {"is_allowed": detail.get("isAllowed", False)}

                    if cancellation["is_allowed"]:
                        penalty = detail.get("penalty", {}).get("price", {})
                        total_raw = float(penalty.get("total", 0))
                        cancellation["price"] = int(total_raw / (10**decimal_places))
                        cancellation["currency"] = penalty.get("currencyCode", currency_code)

                    allowances["cancellation"] = cancellation

        except Exception as e:
            self.logger.error(f"[get_fare_options] Error extracting fare conditions: {e}")

        return allowances

    def _extract_no_show_fee(self, air_bound, static_fare_rules_dict, allowances):
        """Extract no-show fee information."""
        try:
            fare_family_code = air_bound.get("fareFamilyCode")
            static_fare_rules = static_fare_rules_dict.get(fare_family_code, {})
            no_show_details = static_fare_rules.get("noShowFee", {})

            if no_show_details.get("permitted"):
                allowances["no_show"] = {
                    "values": {
                        "amount": no_show_details.get("value", 0),
                        "currency": no_show_details.get("currency", "SAR"),
                    },
                    "isNotPermitted": False,
                    "isFree": no_show_details.get("value", 0) == 0,
                }
            else:
                allowances["no_show"] = {"isNotPermitted": True, "isFree": False}
        except Exception as e:
            self.logger.error(f"[get_fare_options] Error extracting no-show fee: {e}")

        return allowances


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
fare_options_service = FareOptionsService()
