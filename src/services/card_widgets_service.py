"""
Card Widgets Service - Centralized card widget building functions
All card widget generation functions are consolidated here as a class for better organization.
"""

import json
import traceback
from datetime import datetime

from src.utils.logger import get_logger

logger = get_logger(__name__)


class CardWidgetsService:
    """Service class for building card widgets used across different tools."""
    
    def __init__(self):
        """Initialize the card widgets service."""
        self.logger = logger
    
    # ==========================================================================
    # BOOKING NOT FOUND CARD
    # Used by: get_booking_by_lastname_pnr
    # ==========================================================================
    
    def booking_not_found_card_widget(self, lang: str) -> dict:
        """Build card widget for booking not found scenario.
        
        Used by:
            - get_booking_by_lastname_pnr tool
        
        Args:
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "I am sorry! I cannot seem to find any trip with the booking reference that you have provided",
                "tryAgainButtonLabel": "Try again",
                "tryAgainButtonPrompt": "Try again",
                "chatWithAgentButtonLabel": "Chat with agent",
                "chatWithAgentButtonPrompt": "Chat with agent",
            },
            "arabic": {
                "topHelperText": "عذراً! لا يمكنني العثور على أي رحلة باستخدام الرقم المرجعي للحجز الذي قدمته",
                "tryAgainButtonLabel": "حاول مرة أخرى",
                "tryAgainButtonPrompt": "حاول مرة أخرى",
                "chatWithAgentButtonLabel": "الدردشة مع الوكيل",
                "chatWithAgentButtonPrompt": "الدردشة مع الوكيل",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "booking_not_found",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "tryAgain",
                    "type": "prompt",
                    "label": "tryAgainButtonLabel",
                    "prompt": "tryAgainButtonPrompt",
                    "variant": "primary",
                },
                {
                    "id": "chatWithAgent",
                    "type": "prompt",
                    "label": "chatWithAgentButtonLabel",
                    "prompt": "chatWithAgentButtonPrompt",
                    "variant": "primary",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # PNR AND LASTNAME INPUT CARD
    # Used by: get_bookings, get_booking_by_lastname_pnr, select_booking_to_upgrade_cabin_class
    # ==========================================================================
    
    def lastname_pnr_input_card_widget(self, lang: str) -> dict:
        """Build card widget for asking PNR and last name.
        
        Used by:
            - get_bookings tool (when user not logged in)
            - get_booking_by_lastname_pnr tool
            - select_booking_to_upgrade_cabin_class tool
        
        Args:
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Please enter booking reference number and passenger's last name",
                "submitActionLabel": "Submit",
                "submitActionPrompt": "Booking reference number is {{referenceNo}} and last name is {{lastName}}",
                "referenceNoPlaceholder": "Booking reference number",
                "referenceNoRequiredRuleLabel": "Booking reference number is required.",
                "lastNamePlaceholder": "Last name",
                "lastNameRequiredRuleLabel": "Last name is required.",
            },
            "arabic": {
                "topHelperText": "الرجاء إدخال رقم الحجز واسم العائلة للراكب.",
                "submitActionLabel": "إرسال",
                "submitActionPrompt": "رقم الحجز هو {{referenceNo}} واسم العائلة هو {{lastName}}",
                "referenceNoPlaceholder": "رقم الحجز",
                "referenceNoRequiredRuleLabel": "رقم الحجز مطلوب.",
                "lastNamePlaceholder": "اسم العائلة",
                "lastNameRequiredRuleLabel": "اسم العائلة مطلوب.",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "flight_booking_lookup",
            "labels": labels[lang.lower()],
            "payload": {
                "fields": [
                    {
                        "label": "",
                        "key": "referenceNo",
                        "placeholder": "referenceNoPlaceholder",
                        "type": "text",
                        "required": True,
                        "rules": [{"name": "required", "label": "referenceNoRequiredRuleLabel"}],
                        "value": "",
                    },
                    {
                        "label": "",
                        "key": "lastName",
                        "placeholder": "lastNamePlaceholder",
                        "type": "text",
                        "required": True,
                        "rules": [{"name": "required", "label": "lastNameRequiredRuleLabel"}],
                        "value": "",
                    },
                ]
            },
            "actions": [
                {
                    "id": "submit",
                    "type": "prompt",
                    "label": "submitActionLabel",
                    "prompt": "submitActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # SINGLE BOOKING UPGRADE CARD
    # Used by: select_booking_to_upgrade_cabin_class
    # ==========================================================================
    
    def upgrade_cabin_class_single_booking_card_widget(
        self, selected_booking: str, lastname: str, lang: str, redirection_base_url: str
    ) -> dict:
        """Build card widget for single booking cabin upgrade selection.
        
        Used by:
            - select_booking_to_upgrade_cabin_class tool
        
        Args:
            selected_booking: JSON string of selected booking
            lastname: Passenger last name
            lang: Language (english/arabic)
            redirection_base_url: Base URL for redirects
        
        Returns:
            Card widget dictionary with single journey
        """
        # Parse selected_booking
        booking_data = json.loads(selected_booking) if isinstance(selected_booking, str) else selected_booking
        
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Got it! Here are the upcoming flights I found associated with your account👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"upgrade cabin class for pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "فهمت! إليك الرحلات القادمة التي وجدتها مرتبطة بحسابك👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "اختر رحلة",
                "selectFlightActionPrompt": f"ترقية فئة الكابينة لرقم الحجز {{{{pnr}}}} واسم العائلة {lastname}",
            },
        }
        
        # Build journey from selected_booking
        journey = self._build_journey_from_booking(booking_data)
        
        card_widget = {
            "template": "custom_card",
            "type": "upgrade_cabin_flight_list",
            "labels": labels[lang.lower()],
            "payload": {"journeys": [journey]},
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # MULTIPLE BOOKINGS UPGRADE CARD
    # Used by: select_booking_to_upgrade_cabin_class
    # ==========================================================================
    
    def upgrade_cabin_class_multiple_bookings_card_widget(
        self, current_bookings_list: list, lastname: str, lang: str
    ) -> dict:
        """Build card widget for multiple bookings cabin upgrade selection.
        
        Used by:
            - select_booking_to_upgrade_cabin_class tool
        
        Args:
            current_bookings_list: List of booking dictionaries
            lastname: Passenger last name
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary with multiple journeys
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Got it! Here are the upcoming flights I found associated with your account👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"upgrade cabin class for pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "فهمت! إليك الرحلات القادمة التي وجدتها مرتبطة بحسابك👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "اختر رحلة",
                "selectFlightActionPrompt": f"ترقية فئة الكابينة لرقم الحجز {{{{pnr}}}} واسم العائلة {lastname}",
            },
        }
        
        journeys = []
        
        for booking in current_bookings_list:
            # Check if booking is ticketed
            if not (booking.get("data") and booking["data"].get("orderEligibilities", {}).get("isTicketed") == True):
                continue
            
            journey = self._build_journey_from_full_booking(booking)
            journeys.append(journey)
        
        card_widget = {
            "template": "custom_card",
            "type": "upgrade_cabin_flight_list",
            "labels": labels[lang.lower()],
            "payload": {"journeys": journeys},
            "actions": [
                {
                    "id": "selectFlight",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "redirectUrl": "url_to_redirect",
                    "blob": "",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # UPGRADE ELIGIBLE CARD
    # Used by: upgrade_cabin_class
    # ==========================================================================
    
    def upgrade_cabin_class_eligible_card_widget(self, offer_url: str, lang: str) -> dict:
        """Build card widget for eligible cabin upgrade.
        
        Used by:
            - upgrade_cabin_class tool
        
        Args:
            offer_url: URL to redirect for upgrade
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary with upgrade offer
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "You're eligible to upgrade your class for an even better experience. Tap below to upgrade now.👇",
                "actionLabel": "Upgrade cabin class",
            },
            "arabic": {
                "topHelperText": "أنت مؤهل لترقية فئتك لتحسين تجربتك . اضغط أدناه للترقية الآن.👇",
                "actionLabel": "ترقية فئة الكابينة",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "labeled_action",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "upgradeCabinClass",
                    "label": "actionLabel",
                    "type": "redirect",
                    "redirectUrl": offer_url,
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # UPGRADE NOT ELIGIBLE CARD
    # Used by: upgrade_cabin_class
    # ==========================================================================
    
    def upgrade_cabin_class_not_eligible_card_widget(self, lang: str, redirection_base_url: str) -> dict:
        """Build card widget for not eligible cabin upgrade.
        
        Used by:
            - upgrade_cabin_class tool
        
        Args:
            lang: Language (english/arabic)
            redirection_base_url: Base URL for redirects
        
        Returns:
            Card widget dictionary with manage booking option
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "We're sorry! It seems you are not eligible to upgrade your class at the moment.",
                "actionLabel": "Manage booking",
            },
            "arabic": {
                "topHelperText": "نأسف! يبدو أنك غير مؤهل لترقية فئة السفر في الوقت الحالي.",
                "actionLabel": "إدارة الحجز",
            },
        }
        
        link_lang = language[lang.lower()]
        
        card_widget = {
            "template": "custom_card",
            "type": "non_upgradable_booking",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "upgradeBooking",
                    "label": "actionLabel",
                    "type": "redirect",
                    "redirectUrl": f"{redirection_base_url}/{link_lang}/managemybooking",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================
    
    @staticmethod
    def _get_travel_class(booking_class: str) -> str:
        """Get travel class from booking class code."""
        booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        for key, value in booking_class_map.items():
            if booking_class in key:
                return value
        return "Unknown"
    
    @staticmethod
    def _get_layover_type(no_of_segments: int) -> str:
        """Get layover type based on number of segments."""
        if no_of_segments == 1:
            return "Non-stop"
        elif no_of_segments == 2:
            return "1 Stop"
        else:
            return f"{no_of_segments - 1} Stops"
    
    @staticmethod
    def _convert_minutes_to_time(total_seconds: int) -> str:
        """Convert seconds to hours and minutes format."""
        total_duration = total_seconds // 60
        hours = total_duration // 60
        minutes = total_duration % 60
        return f"{hours}hr {minutes}m"
    
    @staticmethod
    def _convert_seconds_to_hours_minutes(seconds: int) -> str:
        """Convert seconds to 'Xh Ymin' format."""
        hours = seconds // 3600
        remaining_seconds = seconds % 3600
        minutes = remaining_seconds // 60
        
        if minutes == 0:
            return f"{hours}h"
        return f"{hours}h {minutes}min"
    
    @staticmethod
    def _format_date_for_timezone(input_date: str, timezone: str) -> str:
        """Format date for timezone (e.g., 'MAR 15 2025')."""
        try:
            date_obj = datetime.fromisoformat(input_date.replace("Z", "+00:00"))
            return date_obj.strftime("%b %d %Y").upper()
        except:
            return input_date
    
    @staticmethod
    def _format_time_for_timezone(input_datetime: str, timezone: str) -> str:
        """Format time for timezone (e.g., '10:30')."""
        try:
            date_obj = datetime.fromisoformat(input_datetime.replace("Z", "+00:00"))
            return date_obj.strftime("%H:%M")
        except:
            return input_datetime
    
    @staticmethod
    def _parse_date_str(date_str: str) -> str:
        """Parse date string and return in 'MMM DD, YYYY' format."""
        try:
            date_obj = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return date_obj.strftime("%b %d, %Y")
        except:
            return date_str
    
    @staticmethod
    def _parse_time_str(date_str: str) -> str:
        """Parse date string and return time in 'HH:MM' format."""
        try:
            date_obj = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return date_obj.strftime("%H:%M")
        except:
            return date_str
    
    def _build_journey_from_booking(self, booking_data: dict) -> dict:
        """Build journey object from booking data (for selected booking)."""
        dictionaries = booking_data.get("dictionaries", {})
        
        journey = {
            "pnr": booking_data.get("id", ""),
            "passengers": [
                {
                    "title": traveler.get("names", [{}])[0].get("title", ""),
                    "firstName": traveler.get("names", [{}])[0].get("firstName", ""),
                    "lastName": traveler.get("names", [{}])[0].get("lastName", ""),
                }
                for traveler in booking_data.get("travelers", [])
            ],
        }

        booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        
        flights = []
        for bound in booking_data.get("bounds", []):
            departure_flight = dictionaries.get("flight", {}).get(bound.get("flights", [{}])[0].get("id", ""), {})
            arrival_flight = dictionaries.get("flight", {}).get(bound.get("flights", [{}])[-1].get("id", ""), {})
            
            departure_location = dictionaries.get("location", {}).get(bound.get("originLocationCode", ""), {})
            arrival_location = dictionaries.get("location", {}).get(bound.get("destinationLocationCode", ""), {})
            
            departure_dt = datetime.fromisoformat(
                departure_flight.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
            )
            arrival_dt = datetime.fromisoformat(
                arrival_flight.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
            )
            
            flight = {
                "departure": {
                    "city": (departure_location.get("cityName") or departure_location.get("cityCode", "")).upper(),
                    "code": bound.get("originLocationCode", ""),
                    "date": departure_dt.strftime("%b %d, %Y"),
                    "time": departure_dt.strftime("%H:%M"),
                },
                "arrival": {
                    "city": (arrival_location.get("cityName") or arrival_location.get("cityCode", "")).upper(),
                    "code": bound.get("destinationLocationCode", ""),
                    "date": arrival_dt.strftime("%b %d, %Y"),
                    "time": arrival_dt.strftime("%H:%M"),
                },
                "segmentInfo": {
                    "duration": self._convert_minutes_to_time(bound.get("duration", 0)),
                    "type": self._get_layover_type(len(bound.get("flights", []))),
                    "flightNumber": ", ".join(
                        [
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingAirlineCode', '')}{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingFlightNumber', '')}"
                        for f in bound.get("flights", [])
                        ]
                    ),
                    "bookingClass": self._get_travel_class(
                        bound.get("flights", [{}])[0].get("bookingClass", ""), booking_class_map
                    ),
                },
            }
            flights.append(flight)
        
        journey["flights"] = flights
        return journey
    
    def _build_journey_from_full_booking(self, booking: dict) -> dict:
        """Build journey object from full booking data (for multiple bookings)."""
        dictionaries = booking.get("dictionaries", {})
        booking_data = booking.get("data", {})
        
        journey = {"pnr": booking_data.get("id", "")}
        
        journey["passengers"] = [
            {
                "title": traveler.get("names", [{}])[0].get("title", ""),
                "firstName": traveler.get("names", [{}])[0].get("firstName", ""),
                "lastName": traveler.get("names", [{}])[0].get("lastName", ""),
            }
            for traveler in booking_data.get("travelers", [])
        ]
        booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        
        flights = []
        for bound in booking_data.get("air", {}).get("bounds", []):
            departure_flight = dictionaries.get("flight", {}).get(bound.get("flights", [{}])[0].get("id", ""), {})
            arrival_flight = dictionaries.get("flight", {}).get(bound.get("flights", [{}])[-1].get("id", ""), {})
            
            departure_location = dictionaries.get("location", {}).get(bound.get("originLocationCode", ""), {})
            arrival_location = dictionaries.get("location", {}).get(bound.get("destinationLocationCode", ""), {})
            
            departure_dt = datetime.fromisoformat(
                departure_flight.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
            )
            arrival_dt = datetime.fromisoformat(
                arrival_flight.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
            )
            
            flight = {
                "departure": {
                    "city": (departure_location.get("cityName") or departure_location.get("cityCode", "")).title(),
                    "code": bound.get("originLocationCode", ""),
                    "date": departure_dt.strftime("%b %d, %Y"),
                    "time": departure_dt.strftime("%H:%M"),
                },
                "arrival": {
                    "city": (arrival_location.get("cityName") or arrival_location.get("cityCode", "")).title(),
                    "code": bound.get("destinationLocationCode", ""),
                    "date": arrival_dt.strftime("%b %d, %Y"),
                    "time": arrival_dt.strftime("%H:%M"),
                },
                "segmentInfo": {
                    "duration": self._convert_minutes_to_time(bound.get("duration", 0)),
                    "type": self._get_layover_type(len(bound.get("flights", []))),
                    "flightNumber": ", ".join(
                        [
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingAirlineCode', '')}{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingFlightNumber', '')}"
                        for f in bound.get("flights", [])
                        ]
                    ),
                    "bookingClass": self._get_travel_class(
                        bound.get("flights", [{}])[0].get("bookingClass", ""), booking_class_map
                    ),
                },
            }
            flights.append(flight)
        
        journey["flights"] = flights
        return journey
    
    # ==========================================================================
    # ADD BAGGAGE CARD WIDGETS
    # Tool: add_baggage
    # ==========================================================================
    
    def add_baggage_single_booking_card_widget(
        self, selected_booking: dict, lang: str, lastname: str, redirection_base_url: str
    ) -> str:
        """Build card widget for single booking - add baggage.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English or Arabic)
            lastname: Passenger last name
            redirection_base_url: Base URL for redirection
        
        Returns:
            str: JSON string of card widget
        """
        try:
            # Determine language code
            lang_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"
            lang_key = lang.lower()
            
            # Build journey from selected booking
            journey = self._build_journey_from_booking(selected_booking)
            
            # Build redirection URL
            pnr = selected_booking.get("id", "")
            saudia_add_baggage_url = f"{redirection_base_url}/{lang_code}/managemybooking/addMoreTripSummaryPage?authenticated=true&pnr={pnr}&lastname={lastname}"
            journey["redirectionUrl"] = saudia_add_baggage_url
            
            # Labels for add baggage
            labels = {
                "english": {
                    "topHelperText": "Here are the details of the flight that you asked for",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "Add baggage",
                },
                "arabic": {
                    "topHelperText": "إليك تفاصيل الرحلة التي طلبتها",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "إضافة أمتعة",
                },
            }
            
            # Actions for add baggage
            actions = [
                {
                    "id": "changeSeat",
                    "type": "redirect",
                    "label": "addBaggageActionLabel",
                    "redirectUrl": saudia_add_baggage_url,
                    "variant": "primary",
                }
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang_key],
                "payload": {"journeys": [journey]},
                "config": {"language": lang_code, "vertical": "airline", "customer": "saudia"},
                "actions": actions,
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building add baggage single booking card: {e}")
            return {}
    
    def add_baggage_multiple_bookings_card_widget(
        self, bookings_list: list, lang: str, redirection_base_url: str
    ) -> str:
        """Build card widget for multiple bookings - add baggage.
        
        Args:
            bookings_list: List of booking JSON strings
            lang: Language (English or Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            str: JSON string of card widget
        """
        try:
            # Determine language code
            lang_code = "ar-SA" if lang.lower() == "arabic" else "en-US"
            lang_key = lang.lower()
            
            # Parse bookings
            journeys = []
            for booking_str in bookings_list:
                booking = json.loads(booking_str) if isinstance(booking_str, str) else booking_str
                
                # Filter only ticketed bookings
                if booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") != True:
                    continue
                
                # Build journey
                journey = self._build_journey_from_full_booking(booking)
                
                # Build redirection URL
                pnr = booking.get("data", {}).get("id", "")
                lastname = booking.get("data", {}).get("travelers", [{}])[0].get("names", [{}])[0].get("lastName", "")
                journey["redirectionUrl"] = (
                    f"{redirection_base_url}/{lang_code}/managemybooking/addMoreTripSummaryPage?authenticated=true&pnr={pnr}&lastname={lastname}"
                )
                
                journeys.append(journey)
            
            # Sort journeys by earliest departure date
            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                    f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
            
            # Labels for add baggage
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which flight would you like to add extra baggage to?",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "Add baggage",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي رحلة ترغب في إضافة أمتعة إضافية إليها؟",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "إضافة أمتعة",
                },
            }
            
            # Actions for add baggage
            actions = [
                {
                    "id": "changeSeat",
                    "type": "redirect",
                    "label": "addBaggageActionLabel",
                    "redirectUrl": "",
                    "variant": "primary",
                }
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang_key],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": lang_code, "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building add baggage multiple bookings card: {e}")
            return {}
    
    # ==========================================================================
    # CHECK-IN CARD WIDGETS
    # Tool: check_in
    # ==========================================================================
    
    def check_in_single_booking_card_widget(self, selected_booking: dict, lang: str, redirection_base_url: str) -> str:
        """Build card widget for single booking - check-in.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English or Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            str: JSON string of card widget
        """
        try:
            # Determine language code
            lang_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"
            lang_key = lang.lower()
            
            # Build journey from selected booking
            journey = self._build_journey_from_booking(selected_booking)
            
            # Labels for check-in
            labels = {
                "english": {
                    "topHelperText": "I found your booking",
                    "bottomHelperText": "",
                    "checkInActionLabel": "Quick check-in",
                    "checkInActionPrompt": "eligibility check for check in for pnr {{pnr}} and lastname {{lastName}}",
                    "checkInWithSeatSelectionActionLabel": "Check-in with seat selection",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي رحلة ترغب في تسجيل الوصول لها؟",
                    "bottomHelperText": "",
                    "checkInActionLabel": "تسجيل وصول سريع",
                    "checkInActionPrompt": "التحقق من الأهلية لتسجيل الوصول لـ pnr {{pnr}} والاسم الأخير {{lastName}}",
                    "checkInWithSeatSelectionActionLabel": "تسجيل الوصول مع اختيار المقعد",
                },
            }
            
            # Build redirection URL for seat selection
            saudia_seat_select_url = f"{redirection_base_url}/{lang_code}/checkIn/checkInoverview"
            
            # Actions for check-in
            actions = [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "checkInActionLabel",
                    "prompt": "checkInActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "",
                    "type": "redirect",
                    "label": "checkInWithSeatSelectionActionLabel",
                    "redirectUrl": saudia_seat_select_url,
                    "blob": "",
                    "variant": "primary",
                },
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "ticket_lookup_result",
                "labels": labels[lang_key],
                "payload": {"journeys": [journey]},
                "actions": actions,
                "config": {"language": lang_code, "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building check-in single booking card: {e}")
            return {}

    def check_in_multiple_bookings_card_widget(self, bookings_list: list, lang: str, redirection_base_url: str) -> str:
        """Build card widget for multiple bookings - check-in.
        
        Args:
            bookings_list: List of booking JSON strings
            lang: Language (English or Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            str: JSON string of card widget
        """
        try:
            # Determine language code
            lang_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"
            lang_key = lang.lower()
            
            # Parse bookings
            journeys = []
            for booking_str in bookings_list:
                booking = json.loads(booking_str) if isinstance(booking_str, str) else booking_str
                
                # Filter only ticketed bookings
                if booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") != True:
                    continue
                
                # Build journey
                journey = self._build_journey_from_full_booking(booking)
                
                journeys.append(journey)
            
            # Sort journeys by earliest departure date
            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                    f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
            
            # Labels for check-in
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which flight would you like to check-in with?",
                    "bottomHelperText": "",
                    "checkInActionLabel": "Quick check-in",
                    "checkInActionPrompt": "check-in eligibility pnr {{pnr}} and lastname {{lastName}}",
                    "checkInWithSeatSelectionActionLabel": "Check-in with seat selection",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي رحلة ترغب في تسجيل الوصول لها؟",
                    "bottomHelperText": "",
                    "checkInActionLabel": "تسجيل وصول سريع",
                    "checkInActionPrompt": "تسجيالتحقق من الأهلية لتسجيل الوصول لـ pnr {{pnr}} والاسم الأخير {{lastName}}",
                    "checkInWithSeatSelectionActionLabel": "تسجيل الوصول مع اختيار المقعد",
                },
            }
            
            # Build redirection URL
            saudia_seat_select_url = f"{redirection_base_url}/{lang_code}/checkIn/checkInoverview"
            
            # Actions for check-in
            actions = [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "checkInActionLabel",
                    "prompt": "checkInActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "",
                    "type": "redirect",
                    "label": "checkInWithSeatSelectionActionLabel",
                    "redirectUrl": saudia_seat_select_url,
                    "blob": "",
                    "variant": "primary",
                },
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "flight_checkin_search_result",
                "labels": labels[lang_key],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": lang_code, "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building check-in multiple bookings card: {e}")
            return {}

    # ==========================================================================
    # SPECIAL ASSISTANCE CARD WIDGETS
    # ==========================================================================

    def special_assistance_single_booking_card_widget(self, selected_booking: dict, lang: str) -> dict:
        """
        Builds a card widget for a single selected booking for special assistance.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            # Build journey from selected booking
            journey = self._build_journey_from_booking(selected_booking)
            
            pnr = selected_booking.get("id", "")
            lastname = selected_booking.get("travelers", [{}])[0].get("names", [{}])[0].get("lastName", "")
            
            labels = {
                "english": {
                    "topHelperText": "I found your booking based on your booking reference number and last name",
                    "bottomHelperText": "",
                    "addSpecialAssistanceActionLabel": "Add special assistance",
                    "addSpecialAssistancePrompt": f"Add special assistance for the booking with PNR {pnr} and last name {lastname}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت حجزك بناءً على رقم مرجع الحجز واسم العائلة الخاص بك.",
                    "bottomHelperText": "",
                    "addSpecialAssistanceActionLabel": "إضافة مساعدة خاصة",
                    "addSpecialAssistancePrompt": f"إضافة مساعدة خاصة للحجز برقم الحجز {pnr} واسم العائلة {lastname}",
                },
            }
            
            actions = [
                {
                    "id": "addSpecialAssistance",
                    "type": "prompt",
                    "label": "addSpecialAssistanceActionLabel",
                    "prompt": "addSpecialAssistancePrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building special assistance single booking card: {e}")
            return {}

    def special_assistance_multiple_bookings_card_widget(self, bookings_list: list, lang: str) -> dict:
        """
        Builds a card widget for multiple bookings for special assistance.
        
        Args:
            bookings_list: List of booking JSON strings
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            journeys = []
            for booking_str in bookings_list:
                booking = json.loads(booking_str)
                
                # Filter only ticketed bookings
                if (
                    booking.get("data")
                    and booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                ):
                    journey = self._build_journey_from_full_booking(booking)
                    journeys.append(journey)
            
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which booking would you like to add special assistance services for?",
                    "bottomHelperText": "",
                    "addSpecialAssistanceActionLabel": "Add special assistance",
                    "addSpecialAssistancePrompt": "Add special assistance for the booking with PNR {{pnr}} and last name {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي حجز ترغب في إضافة خدمات المساعدة الخاصة له؟",
                    "bottomHelperText": "",
                    "addSpecialAssistanceActionLabel": "إضافة مساعدة خاصة",
                    "addSpecialAssistancePrompt": "إضافة مساعدة خاصة للحجز برقم الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            actions = [
                {
                    "id": "addSpecialAssistance",
                    "type": "prompt",
                    "label": "addSpecialAssistanceActionLabel",
                    "prompt": "addSpecialAssistancePrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building special assistance multiple bookings card: {e}")
            return {}

    def special_assistance_options_card_widget(self, options: list, lang: str) -> dict:
        """
        Builds a card widget for special assistance service options.
        
        Args:
            options: List of service options [{"service_id": "...", "service_code": "...", "service_name": "..."}]
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            # SSR service translations
            ssr_options_map = {
                "english": {
                    "DEAF": "DEAF PASSENGER INFORMATION",
                    "FSFA": "FEMALE SEATS",
                    "MAAS": "MEET AND ASSIST REQUEST",
                    "WCHC": "WHEELCHAIR TO SEAT REQUEST",
                    "WCHR": "WHEELCHAIR TO AIRCRAFT DOOR REQUEST",
                    "WCHS": "WHEELCHAIR UP/DOWN STAIRS REQUEST",
                },
                "arabic": {
                    "DEAF": "معلومات عن راكب من ذوي الإعاقة السمعية",
                    "FSFA": "مقاعد للإناث",
                    "MAAS": "طلب مرافقة ومساعدة",
                    "WCHC": "طلب كرسي متحرك حتى المقعد",
                    "WCHR": "طلب كرسي متحرك حتى باب الطائرة",
                    "WCHS": "طلب كرسي متحرك للصعود والنزول عبر السلالم",
                },
            }
            
            labels = {
                "english": {
                    "topHelperText": "Alright! We can provide you with the following special assistance services:",
                    "submitActionLabel": "Submit",
                    "submitActionPrompt": "Add these services: {{selectedServices}}",
                },
                "arabic": {
                    "topHelperText": "حسنًا! يمكننا تزويدك بخدمات المساعدة الخاصة التالية:",
                    "submitActionLabel": "إرسال",
                    "submitActionPrompt": "إضافة هذه الخدمات: {{selectedServices}}",
                },
            }
            
            lang_key = lang.lower()
            
            # Map options to translated labels
            translated_options = [
                ssr_options_map[lang_key].get(opt.get("service_code", ""), opt.get("service_name", ""))
                for opt in options
            ]
            
            actions = [
                {
                    "id": "submit",
                    "type": "prompt",
                    "label": "submitActionLabel",
                    "prompt": "submitActionPrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "special_assistance_options",
                "labels": labels[lang_key],
                "payload": {"options": translated_options},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building special assistance options card: {e}")
            return {}

    # ==========================================================================
    # CANCEL FLIGHT CARD WIDGETS
    # ==========================================================================

    def cancel_flight_single_booking_card_widget(
        self, selected_booking: dict, lang: str, redirection_base_url: str
    ) -> dict:
        """
        Builds a card widget for a single selected booking for cancellation.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English/Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            dict: Card widget JSON
        """
        try:
            # Build journey from selected booking
            journey = self._build_journey_from_booking(selected_booking)
            
            lang_code = "en-SA" if lang.lower() == "english" else "ar-SA"
            
            labels = {
                "english": {
                    "topHelperText": "I found your booking based on your reference number",
                    "bottomHelperText": "",
                    "changeOrCancelActionLabel": "Cancel or change flight",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت حجوزات متعددة على حسابك. أي رحلة ترغب في إلغائها؟",
                    "bottomHelperText": "",
                    "changeOrCancelActionLabel": "إلغاء أو تغيير الرحلة",
                },
            }
            
            redirect_url = f"{redirection_base_url}/{lang_code}/managemybooking"
            
            actions = [
                {
                    "id": "",
                    "type": "redirect",
                    "label": "changeOrCancelActionLabel",
                    "redirectUrl": redirect_url,
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "ticket_lookup_result",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building cancel flight single booking card: {e}")
            return {}

    def cancel_flight_multiple_bookings_card_widget(
        self, bookings_list: list, lang: str, redirection_base_url: str
    ) -> dict:
        """
        Builds a card widget for multiple bookings for cancellation.
        
        Args:
            bookings_list: List of booking JSON strings
            lang: Language (English/Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            dict: Card widget JSON
        """
        try:
            journeys = []
            for booking_str in bookings_list:
                booking = json.loads(booking_str)
                
                # Filter only ticketed bookings
                if (
                    booking.get("data")
                    and booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                ):
                    journey = self._build_journey_from_full_booking(booking)
                    journeys.append(journey)
            
            # Sort journeys by earliest departure date
            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                        f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
            
            lang_code = "en-SA" if lang.lower() == "english" else "ar-SA"
            
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which flight would you like to cancel?",
                    "bottomHelperText": "",
                    "changeOrCancelActionLabel": "Cancel or change flight",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت حجوزات متعددة على حسابك. أي رحلة ترغب في إلغائها؟",
                    "bottomHelperText": "",
                    "changeOrCancelActionLabel": "إلغاء أو تغيير الرحلة",
                },
            }
            
            redirect_url = f"{redirection_base_url}/{lang_code}/managemybooking"
            
            actions = [
                {
                    "id": "",
                    "type": "redirect",
                    "label": "changeOrCancelActionLabel",
                    "redirectUrl": redirect_url,
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "flight_booking_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building cancel flight multiple bookings card: {e}")
            return {}

    # ==========================================================================
    # CHOOSE MEAL CARD WIDGETS
    # ==========================================================================

    def choose_meal_single_booking_card_widget(self, selected_booking: dict, lang: str) -> dict:
        """
        Builds a card widget for a single selected booking for meal selection.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            # Build journey from selected booking
            journey = self._build_journey_from_booking(selected_booking)
            
            labels = {
                "english": {
                    "topHelperText": "I found your booking based on your booking reference number and last name",
                    "bottomHelperText": "",
                    "addMealActionLabel": "Choose a meal",
                    "addMealPrompt": "Choose a meal for the booking with PNR {{pnr}} and last name {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت حجزك بناءً على رقم مرجع الحجز واسم العائلة الخاص بك.",
                    "bottomHelperText": "",
                    "addMealActionLabel": "اختر وجبة",
                    "addMealPrompt": "اختر وجبة للحجز برقم الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            actions = [
                {
                    "id": "addMeal",
                    "type": "prompt",
                    "label": "addMealActionLabel",
                    "prompt": "addMealPrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building choose meal single booking card: {e}")
            return {}

    def choose_meal_multiple_bookings_card_widget(self, bookings_list: list, lang: str) -> dict:
        """
        Builds a card widget for multiple bookings for meal selection.
        
        Args:
            bookings_list: List of booking JSON strings
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            journeys = []
            for booking_str in bookings_list:
                booking = json.loads(booking_str)
                
                # Filter only ticketed bookings
                if (
                    booking.get("data")
                    and booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                ):
                    journey = self._build_journey_from_full_booking(booking)
                    journeys.append(journey)
            
            # Sort journeys by departure date

            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                        f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
            
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which booking would you like to choose meal for?",
                    "bottomHelperText": "",
                    "addMealActionLabel": "Choose a meal",
                    "addMealPrompt": "Choose a meal for the booking with PNR {{pnr}} and last name {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي حجز ترغب في اختيار وجبة له؟",
                    "bottomHelperText": "",
                    "addMealActionLabel": "اختر وجبة",
                    "addMealPrompt": "اختر وجبة للحجز برقم الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            actions = [
                {
                    "id": "addMeal",
                    "type": "prompt",
                    "label": "addMealActionLabel",
                    "prompt": "addMealPrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building choose meal multiple bookings card: {e}")
            return {}

    def meal_options_card_widget(self, options: list, lang: str) -> dict:
        """
        Builds a card widget for meal options selection.
        
        Args:
            options: List of meal options with service_id, service_code, service_name
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            # Meal option translations
            meal_options_english = {
                "SHML": "SPORTS MEAL",
                "CNML": "CHICKEN MEAL",
                "AVML": "VEGETARIAN HINDU MEAL",
                "AUML": "AUTISTIC MEAL",
                "BBML": "BABY MEAL REQUEST",
                "SPML": "Special Meal Request",
                "BLML": "BLAND MEAL REQUEST",
                "BDML": "DIABETIC MEAL",
                "CHML": "Child Meal Request",
                "DBML": "Diabetic Meal Request",
                "FZML": "FASTING MEAL",
                "FPML": "FRUIT PLATTER MEAL REQUEST",
                "GFML": "GLUTEN INTOLERANT MEAL REQUEST",
                "HNML": "Hindu Meal Request",
                "VLML": "VEGETARIAN LACTO-OVO MEAL REQUEST",
                "LQML": "FLUID MEAL FOR FOR SWALLOWING PROBLEMS",
                "LCML": "Low Calorie Meal Request",
                "LFML": "LOW FAT MEAL REQUEST",
                "LSML": "LOW SALT MEAL REQUEST",
                "NSML": "NO SALT MEALVTSSR/BI/DBML/SV/NSML/SV",
                "STRD": "No Special Meal Request",
                "VGML": "VEGETARIAN VEGAN MEAL REQUEST",
            }
            
            meal_options_arabic = {
                "SHML": "وجبة رياضية",
                "CNML": "وجبة دجاج",
                "AVML": "وجبة نباتية هندية",
                "AUML": "وجبة لمرضى التوحد",
                "BBML": "طلب وجبة للأطفال الرضع",
                "SPML": "طلب وجبة خاصة",
                "BLML": "طلب وجبة خفيفة",
                "BDML": "وجبة لمرضى السكري",
                "CHML": "طلب وجبة للأطفال",
                "DBML": "طلب وجبة لمرضى السكري",
                "FZML": "وجبة للصائمين",
                "FPML": "طلب وجبة فواكه",
                "GFML": "طلب وجبة خالية من الغلوتين",
                "HNML": "طلب وجبة هندوسية",
                "VLML": "طلب وجبة نباتية لاكتو-أوفو",
                "LQML": "وجبة سائلة لمن يعانون من مشاكل البلع",
                "LCML": "طلب وجبة منخفضة السعرات الحرارية",
                "LFML": "طلب وجبة قليلة الدسم",
                "LSML": "طلب وجبة قليلة الملح",
                "NSML": "وجبة بدون ملح",
                "STRD": "لا يوجد طلب وجبة خاصة",
                "VGML": "طلب وجبة نباتية بالكامل (فيغان)",
            }
            
            labels = {
                "english": {
                    "topHelperText": "Check this out! We have a wide selection of meals for you to enjoy on your flight.\nPlease choose your preferred meal from the options below:",
                    "chooseMealLabel": "Choose a meal",
                    "submitActionLabel": "Submit",
                    "submitActionPrompt": "Choose meal - {{selectedMeal}}",
                },
                "arabic": {
                    "topHelperText": "ألقِ نظرة! لدينا مجموعة واسعة من الوجبات لتستمتع بها خلال رحلتك.\nيرجى اختيار وجبتك المفضلة من الخيارات أدناه:",
                    "chooseMealLabel": "اختر وجبة",
                    "submitActionLabel": "إرسال",
                    "submitActionPrompt": "اختر وجبة - {{selectedMeal}}",
                },
            }
            
            lang_key = lang.lower()
            meal_translations = meal_options_english if lang_key == "english" else meal_options_arabic
            
            # Build options for dropdown
            dropdown_options = []
            for option in options:
                service_code = option.get("service_code", "")
                service_name = option.get("service_name", "")
                dropdown_options.append(
                    {
                    "label": meal_translations.get(service_code, service_name),
                        "value": service_name.lower().replace(" ", "_"),
                    }
                )
            
            card_widget = {
                "template": "custom_card",
                "type": "choose_meal",
                "payload": {
                    "field": {
                        "name": "chooseMeal",
                        "label": labels[lang_key]["chooseMealLabel"],
                        "type": "select",
                        "currentValue": "",
                        "placeholder": "",
                        "options": dropdown_options,
                    }
                },
                "labels": labels[lang_key],
                "actions": [
                    {
                        "id": "submit",
                        "type": "prompt",
                        "label": "submitActionLabel",
                        "prompt": "submitActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building meal options card: {e}")
            return {}
    
    # ==========================================================================
    # SEAT CHANGE CARD WIDGETS
    # ==========================================================================
    
    def seat_change_single_booking_card_widget(
        self, booking: dict, lang: str, lastname: str, redirection_base_url: str
    ) -> str:
        """Build card widget for single booking seat change.
        
        Args:
            booking: Booking details dictionary
            lang: Language (English/Arabic)
            lastname: Passenger last name
            redirection_base_url: Base URL for redirection
        
        Returns:
            dict: Card widget JSON
        """
        try:
            logger.info("[CardWidgetsService] Building seat change single booking card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            
            # Build journey using the common helper
            journey = self._build_journey_from_booking(booking)
            
            # Build redirection URL
            pnr = booking.get("id", "")
            url_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"
            redirection_url = f"{redirection_base_url}/{url_code}/managemybooking/addMoreTripSummaryPage?authenticated=true&pnr={pnr}&lastname={lastname}"
            journey["redirectionUrl"] = redirection_url
            
            # Labels
            labels = {
                "english": {
                    "topHelperText": "Here are the details of the flight that you asked for",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "Change Seat",
                },
                "arabic": {
                    "topHelperText": "إليك تفاصيل الرحلة التي طلبتها",
                    "bottomHelperText": "",
                    "addBaggageActionLabel": "تغيير المقعد",
                },
            }
            
            # Actions
            actions = [
                {
                    "id": "changeSeat",
                    "type": "redirect",
                    "label": "addBaggageActionLabel",
                    "redirectUrl": redirection_url,
                    "variant": "primary",
                }
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
                "actions": actions,
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building seat change single booking card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def seat_change_multiple_bookings_card_widget(
        self, bookings_list: list, lang: str, redirection_base_url: str
    ) -> str:
        """Build card widget for multiple bookings seat change.
        
        Args:
            bookings_list: List of booking details dictionaries
            lang: Language (English/Arabic)
            redirection_base_url: Base URL for redirection
        
        Returns:
            str: JSON string of card widget
        """
        try:
            logger.info(
                f"[CardWidgetsService] Building seat change multiple bookings card with {len(bookings_list)} bookings"
            )
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            
            journeys = []
            
            # Filter ticketed bookings
            filtered_bookings = [
                booking
                for booking in bookings_list
                if booking.get("data")
                and booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
            ]
            
            for booking in filtered_bookings:
                dictionaries = booking.get("dictionaries", {})
                data = booking.get("data", {})
                pnr = data.get("id", "")
                bounds = data.get("air", {}).get("bounds", [])
                travelers = data.get("travelers", [])
                
                # Build journey
                url_code = "ar-SA" if lang.lower() == "arabic" else "en-SA"
                lastname = travelers[0].get("names", [{}])[0].get("lastName", "") if travelers else ""
                redirection_url = f"{redirection_base_url}/{url_code}/managemybooking/addMoreTripSummaryPage?authenticated=true&pnr={pnr}&lastname={lastname}"
                
                journey = {
                    "pnr": pnr,
                    "redirectionUrl": redirection_url,
                    "passengers": [
                        {
                            "title": traveler.get("names", [{}])[0].get("title", ""),
                            "firstName": traveler.get("names", [{}])[0].get("firstName", ""),
                            "lastName": traveler.get("names", [{}])[0].get("lastName", ""),
                        }
                        for traveler in travelers
                    ],
                    "flights": [],
                }
                
                # Build flights (similar to single booking)
                for bound in bounds:
                    origin_code = bound.get("originLocationCode", "")
                    dest_code = bound.get("destinationLocationCode", "")
                    flights_list = bound.get("flights", [])
                    
                    if not flights_list:
                        continue
                    
                    first_flight_id = flights_list[0].get("id", "")
                    last_flight_id = flights_list[-1].get("id", "")
                    
                    first_flight = dictionaries.get("flight", {}).get(first_flight_id, {})
                    last_flight = dictionaries.get("flight", {}).get(last_flight_id, {})
                    
                    departure_dt = first_flight.get("departure", {}).get("dateTime", "")
                    arrival_dt = last_flight.get("arrival", {}).get("dateTime", "")
                    
                    # Parse dates
                    try:
                        dep_date = datetime.fromisoformat(departure_dt.replace("Z", "+00:00"))
                        arr_date = datetime.fromisoformat(arrival_dt.replace("Z", "+00:00"))
                        
                        dep_date_str = dep_date.strftime("%b %d, %Y")
                        dep_time_str = dep_date.strftime("%H:%M")
                        arr_date_str = arr_date.strftime("%b %d, %Y")
                        arr_time_str = arr_date.strftime("%H:%M")
                    except Exception:
                        dep_date_str, dep_time_str = "", ""
                        arr_date_str, arr_time_str = "", ""
                    
                    # Get city names
                    origin_location = dictionaries.get("location", {}).get(origin_code, {})
                    dest_location = dictionaries.get("location", {}).get(dest_code, {})
                    
                    origin_city = (
                        (origin_location.get("cityName") or origin_location.get("cityCode", "")).lower().title()
                    )
                    dest_city = (dest_location.get("cityName") or dest_location.get("cityCode", "")).lower().title()
                    
                    # Duration
                    duration_seconds = bound.get("duration", 0)
                    duration_minutes = duration_seconds // 60
                    hours = duration_minutes // 60
                    minutes = duration_minutes % 60
                    duration_str = f"{hours}hr {minutes}m"
                    
                    # Layover
                    num_segments = len(flights_list)
                    layover_type = (
                        "Non-stop"
                        if num_segments == 1
                        else f"{num_segments - 1} Stop"
                        if num_segments == 2
                        else f"{num_segments - 1} Stops"
                    )
                    
                    # Flight numbers
                    flight_numbers = []
                    for flight in flights_list:
                        flight_id = flight.get("id", "")
                        flight_info = dictionaries.get("flight", {}).get(flight_id, {})
                        airline_code = flight_info.get("marketingAirlineCode", "")
                        flight_num = flight_info.get("marketingFlightNumber", "")
                        flight_numbers.append(f"{airline_code}{flight_num}")
                    flight_number_str = ", ".join(flight_numbers)
                    
                    # Booking class
                    booking_class = flights_list[0].get("bookingClass", "")
                    booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
                    travel_class = "Unknown"
                    for key, value in booking_class_map.items():
                        if booking_class in key:
                            travel_class = value
                            break
                    
                    flight = {
                        "departure": {
                            "city": origin_city,
                            "code": origin_code,
                            "date": dep_date_str,
                            "time": dep_time_str,
                        },
                        "arrival": {"city": dest_city, "code": dest_code, "date": arr_date_str, "time": arr_time_str},
                        "segmentInfo": {
                            "duration": duration_str,
                            "type": layover_type,
                            "flightNumber": flight_number_str,
                            "bookingClass": travel_class,
                        },
                    }
                    journey["flights"].append(flight)
                
                journeys.append(journey)
            
            # Sort journeys by departure date
            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                        f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                    if j.get("flights")
                    else datetime.min
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Error sorting journeys: {e}")
            
            # Labels
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which flight would you like to change seat for?",
                    "bottomHelperText": "",
                    "changeSeatActionLabel": "Change Seat",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات على حسابك. أي رحلة ترغب في تغيير المقعد لها؟",
                    "bottomHelperText": "",
                    "changeSeatActionLabel": "تغيير المقعد",
                },
            }
            
            # Actions
            actions = [
                {
                    "id": "changeSeat",
                    "type": "redirect",
                    "label": "changeSeatActionLabel",
                    "redirectUrl": "",
                    "variant": "primary",
                }
            ]
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building seat change multiple bookings card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # DISRUPTION MANAGEMENT CARD WIDGETS
    # ==========================================================================
    
    def disruption_management_single_booking_card_widget(self, booking: dict, lang: str) -> str:
        """Build card widget for single booking disruption check.
        
        Args:
            booking: Booking details dictionary
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            logger.info("[CardWidgetsService] Building disruption management single booking card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            
            # Build journey using the common helper
            journey = self._build_journey_from_booking(booking)
            
            # Get PNR and last name for the prompt
            pnr = booking.get("id", "")
            travelers = booking.get("travelers", [])
            lastname = travelers[0].get("names", [{}])[0].get("lastName", "") if travelers else ""
            
            labels = {
                "english": {
                    "topHelperText": "Here is your booking I found",
                    "bottomHelperText": "",
                    "selectFlightLabel": "Select Flight",
                    "dmActionPrompt": f"Check disruption for flight for PNR {pnr} and lastname {lastname}",
                },
                "arabic": {
                    "topHelperText": "ها هو حجزك الذي وجدته",
                    "bottomHelperText": "",
                    "selectFlightLabel": "اختر الرحلة",
                    "dmActionPrompt": f"تحقق من الانقطاعات للرحلة برمز الحجز {pnr} واسم العائلة {lastname}",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "selectFlightLabel",
                        "prompt": "dmActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building disruption single booking card: {e}")
            logger.error(traceback.format_exc())
            return {}

    def disruption_management_multiple_bookings_card_widget(self, bookings_list: list, lang: str) -> str:
        """Build card widget for multiple bookings disruption check.
        
        Args:
            bookings_list: List of booking details dictionaries
            lang: Language (English/Arabic)
        
        Returns:
            str: JSON string of card widget
        """
        try:
            logger.info("[CardWidgetsService] Building disruption multiple bookings card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            journeys = []
            
            for booking in bookings_list:
                dictionaries = booking.get("dictionaries", {})
                data = booking.get("data", {})
                pnr = data.get("id", "")
                bounds = data.get("air", {}).get("bounds", [])
                travelers = data.get("travelers", [])
                
                journey = {
                    "pnr": pnr,
                    "passengers": [
                        {
                            "title": t.get("names", [{}])[0].get("title", ""),
                            "firstName": t.get("names", [{}])[0].get("firstName", ""),
                            "lastName": t.get("names", [{}])[0].get("lastName", ""),
                        }
                        for t in travelers
                    ],
                    "flights": [],
                }
                
                for bound in bounds:
                    flights_list = bound.get("flights", [])
                    if not flights_list:
                        continue
                    
                    first_flight = dictionaries.get("flight", {}).get(flights_list[0].get("id", ""), {})
                    last_flight = dictionaries.get("flight", {}).get(flights_list[-1].get("id", ""), {})
                    
                    try:
                        dep_dt = datetime.fromisoformat(
                            first_flight.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        arr_dt = datetime.fromisoformat(
                            last_flight.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        dep_date_str = dep_dt.strftime("%b %d, %Y")
                        dep_time_str = dep_dt.strftime("%H:%M")
                        arr_date_str = arr_dt.strftime("%b %d, %Y")
                        arr_time_str = arr_dt.strftime("%H:%M")
                    except:
                        dep_date_str, dep_time_str = "", ""
                        arr_date_str, arr_time_str = "", ""
                    
                    origin_code = bound.get("originLocationCode", "")
                    dest_code = bound.get("destinationLocationCode", "")
                    origin_city = (
                        dictionaries.get("location", {}).get(origin_code, {}).get("cityName", origin_code).title()
                    )
                    dest_city = dictionaries.get("location", {}).get(dest_code, {}).get("cityName", dest_code).title()
                    
                    duration_seconds = bound.get("duration", 0)
                    hours = (duration_seconds // 60) // 60
                    minutes = (duration_seconds // 60) % 60
                    duration_str = f"{hours}hr {minutes}m"
                    
                    num_segments = len(flights_list)
                    layover_type = (
                        "Non-stop"
                        if num_segments == 1
                        else f"{num_segments - 1} Stop"
                        if num_segments == 2
                        else f"{num_segments - 1} Stops"
                    )
                    
                    flight_numbers = [
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingAirlineCode', '')}"
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingFlightNumber', '')}"
                        for f in flights_list
                    ]
                    
                    booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
                    booking_class = flights_list[0].get("bookingClass", "")
                    travel_class = next((v for k, v in booking_class_map.items() if booking_class in k), "Unknown")
                    
                    journey["flights"].append(
                        {
                            "departure": {
                                "city": origin_city,
                                "code": origin_code,
                                "date": dep_date_str,
                                "time": dep_time_str,
                            },
                            "arrival": {
                                "city": dest_city,
                                "code": dest_code,
                                "date": arr_date_str,
                                "time": arr_time_str,
                            },
                        "segmentInfo": {
                            "duration": duration_str,
                            "type": layover_type,
                            "flightNumber": ", ".join(flight_numbers),
                                "bookingClass": travel_class,
                            },
                        }
                    )
                
                journeys.append(journey)
            
            # Sort by departure date
            try:
                journeys.sort(
                    key=lambda j: datetime.strptime(
                        f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                    if j.get("flights")
                    else datetime.min
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Error sorting journeys: {e}")
            
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which flight would you like to check the status for?",
                    "bottomHelperText": "",
                    "selectFlightLabel": "Select Flight",
                    "dmActionPrompt": "Check disruption for flight for PNR {{pnr}} and lastname {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات على حسابك. أي رحلة ترغب في التحقق من حالتها؟",
                    "bottomHelperText": "",
                    "selectFlightLabel": "اختر الرحلة",
                    "dmActionPrompt": "تحقق من الانقطاعات للرحلة برمز الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "selectFlightLabel",
                        "prompt": "dmActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building disruption multiple bookings card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # CHECK DISRUPTIONS CARD WIDGET
    # ==========================================================================
    
    def check_disruptions_card_widget(self, booking: dict, lang: str) -> str:
        """Build card widget for disruption status (No Disruptions case).
        
        Args:
            booking: Cleaned booking details dictionary
            lang: Language (English/Arabic)
        
        Returns:
            str: JSON string of card widget
        """
        try:
            logger.info("[CardWidgetsService] Building check disruptions card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            
            # Extract data
            pnr = booking.get("id", "")
            bounds = booking.get("bounds", [])
            travelers = booking.get("travelers", [])
            dictionaries = booking.get("dictionaries", {})
            
            # Build journey
            journey = {
                "pnr": pnr,
                "travelType": "outbound",
                "connectionType": "",
                "passengers": [
                    {
                        "title": t.get("names", [{}])[0].get("title", ""),
                        "firstName": t.get("names", [{}])[0].get("firstName", ""),
                        "lastName": t.get("names", [{}])[0].get("lastName", ""),
                    }
                    for t in travelers
                ],
                "flights": [],
            }
            
            # Determine connection type
            if bounds:
                num_flights = len(bounds[0].get("flights", []))
                connection_map = {1: "Non stop", 2: "1 stop", 3: "2 stop", 4: "3 stop", 5: "4 stop"}
                journey["connectionType"] = connection_map.get(num_flights, f"{num_flights - 1} stop")
            
            # Build flights
            for bound in bounds:
                flights_list = bound.get("flights", [])
                if not flights_list:
                    continue
                
                for flight_info in flights_list:
                    flight_id = str(flight_info.get("id", ""))
                    flight_dict = dictionaries.get("flight", {}).get(flight_id, {})
                    
                    if not flight_dict:
                        continue
                    
                    dep_location_code = flight_dict.get("departure", {}).get("locationCode", "")
                    arr_location_code = flight_dict.get("arrival", {}).get("locationCode", "")
                    
                    try:
                        dep_dt = datetime.fromisoformat(
                            flight_dict.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        arr_dt = datetime.fromisoformat(
                            flight_dict.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        dep_date_str = dep_dt.strftime("%b %d, %Y").upper()
                        dep_time_str = dep_dt.strftime("%H:%M")
                        arr_date_str = arr_dt.strftime("%b %d, %Y").upper()
                        arr_time_str = arr_dt.strftime("%H:%M")
                    except:
                        dep_date_str, dep_time_str = "", ""
                        arr_date_str, arr_time_str = "", ""
                    
                    dep_city = (
                        dictionaries.get("location", {}).get(dep_location_code, {}).get("cityName", dep_location_code)
                    )
                    arr_city = (
                        dictionaries.get("location", {}).get(arr_location_code, {}).get("cityName", arr_location_code)
                    )
                    
                    duration_seconds = bound.get("duration", 0)
                    hours = duration_seconds // 3600
                    minutes = (duration_seconds % 3600) // 60
                    duration_str = f"{hours}h {minutes}min" if minutes > 0 else f"{hours}h"
                    
                    booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
                    booking_class = flight_info.get("bookingClass", "")
                    travel_class = next((v for k, v in booking_class_map.items() if booking_class in k), "Unknown")
                    
                    flight_number = (
                        f"{flight_dict.get('marketingAirlineCode', '')}{flight_dict.get('marketingFlightNumber', '')}"
                    )
                    
                    journey["flights"].append(
                        {
                        "departure": {
                            "city": dep_city,
                            "code": dep_location_code,
                                "airportName": dictionaries.get("location", {})
                                .get(dep_location_code, {})
                                .get("airportName", ""),
                            "date": dep_date_str,
                                "time": dep_time_str,
                        },
                        "arrival": {
                            "city": arr_city,
                            "code": arr_location_code,
                                "airportName": dictionaries.get("location", {})
                                .get(arr_location_code, {})
                                .get("airportName", ""),
                            "date": arr_date_str,
                                "time": arr_time_str,
                        },
                        "segmentInfo": {
                            "duration": duration_str,
                            "bookingClass": travel_class,
                                "flightNumber": flight_number,
                            },
                        }
                    )
            
            labels = {
                "english": {
                    "topHelperText": "Good news! Your flight is on track ✅ If you would like to modify your trip, go to Manage my Booking page.",
                    "bottomHelperText": "",
                    "manageBookingActionLabel": "Manage booking",
                },
                "arabic": {
                    "topHelperText": "أخبار جيدة! رحلتك تسير على ما يرام ✅ إذا كنت ترغب في تعديل رحلتك، انتقل إلى صفحة إدارة حجزي.",
                    "bottomHelperText": "",
                    "manageBookingActionLabel": "إدارة الحجز",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "disruption_management",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": [
                    {
                        "id": "",
                        "type": "redirect",
                        "label": "manageBookingActionLabel",
                        "redirectUrl": "https://uat.dcloud.saudia.com/en-SA/managemybooking",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building check disruptions card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # SEND TICKET TO EMAIL CARD WIDGETS
    # ==========================================================================
    
    def send_ticket_email_single_booking_card_widget(self, booking: dict, lang: str, lastname: str) -> str:
        """Build card widget for single booking e-ticket selection.
        
        Args:
            booking: Booking details dictionary
            lang: Language (English/Arabic)
            lastname: Last name of passenger
        
        Returns:
            str: JSON string of card widget
        """
        try:
            logger.info("[CardWidgetsService] Building send ticket email single booking card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            
            # Extract data
            dictionaries = booking.get("dictionaries", {})
            pnr = booking.get("id", "")
            bounds = booking.get("bounds", [])
            travelers = booking.get("travelers", [])
            
            # Build journey
            journey = {
                "pnr": pnr,
                "travelType": "outbound",
                "connectionType": "",
                "passengers": [
                    {
                        "title": t.get("names", [{}])[0].get("title", ""),
                        "firstName": t.get("names", [{}])[0].get("firstName", ""),
                        "lastName": t.get("names", [{}])[0].get("lastName", ""),
                    }
                    for t in travelers
                ],
                "flights": [],
            }
            
            # Determine connection type
            if bounds:
                num_flights = len(bounds[0].get("flights", []))
                connection_map = {1: "Non stop", 2: "1 stop", 3: "2 stop", 4: "3 stop", 5: "4 stop"}
                journey["connectionType"] = connection_map.get(num_flights, f"{num_flights - 1} stop")
            
            # Build flights
            for bound in bounds:
                flights_list = bound.get("flights", [])
                if not flights_list:
                    continue
                
                for flight_info in flights_list:
                    flight_id = str(flight_info.get("id", ""))
                    flight_dict = dictionaries.get("flight", {}).get(flight_id, {})
                    
                    if not flight_dict:
                        continue
                    
                    dep_location_code = flight_dict.get("departure", {}).get("locationCode", "")
                    arr_location_code = flight_dict.get("arrival", {}).get("locationCode", "")
                    
                    try:
                        dep_dt = datetime.fromisoformat(
                            flight_dict.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        arr_dt = datetime.fromisoformat(
                            flight_dict.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        dep_date_str = dep_dt.strftime("%b %d, %Y").upper()
                        dep_time_str = dep_dt.strftime("%H:%M")
                        arr_date_str = arr_dt.strftime("%b %d, %Y").upper()
                        arr_time_str = arr_dt.strftime("%H:%M")
                    except:
                        dep_date_str, dep_time_str = "", ""
                        arr_date_str, arr_time_str = "", ""
                    
                    dep_city = (
                        dictionaries.get("location", {}).get(dep_location_code, {}).get("cityName", dep_location_code)
                    )
                    arr_city = (
                        dictionaries.get("location", {}).get(arr_location_code, {}).get("cityName", arr_location_code)
                    )
                    dep_airport = dictionaries.get("location", {}).get(dep_location_code, {}).get("airportName", "")
                    arr_airport = dictionaries.get("location", {}).get(arr_location_code, {}).get("airportName", "")
                    
                    duration_seconds = bound.get("duration", 0)
                    hours = duration_seconds // 3600
                    minutes = (duration_seconds % 3600) // 60
                    duration_str = f"{hours}h {minutes}min" if minutes > 0 else f"{hours}h"
                    
                    booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
                    booking_class = flight_info.get("bookingClass", "")
                    travel_class = next((v for k, v in booking_class_map.items() if booking_class in k), "Unknown")
                    
                    flight_number = (
                        f"{flight_dict.get('marketingAirlineCode', '')}{flight_dict.get('marketingFlightNumber', '')}"
                    )
                    
                    journey["flights"].append(
                        {
                        "departure": {
                            "city": dep_city,
                            "code": dep_location_code,
                            "airportName": dep_airport,
                            "date": dep_date_str,
                                "time": dep_time_str,
                        },
                        "arrival": {
                            "city": arr_city,
                            "code": arr_location_code,
                            "airportName": arr_airport,
                            "date": arr_date_str,
                                "time": arr_time_str,
                        },
                        "segmentInfo": {
                            "duration": duration_str,
                            "bookingClass": travel_class,
                                "flightNumber": flight_number,
                            },
                        }
                    )
            
            labels = {
                "english": {
                    "topHelperText": "Got it! Here are the upcoming flights I found associated with your account👇",
                    "bottomHelperText": "",
                    "selectFlightActionLabel": "Select flight",
                    "selectFlightActionPrompt": f"select flight with pnr {pnr} and lastname {lastname}",
                },
                "arabic": {
                    "topHelperText": "تمام! إليك الرحلات القادمة التي وجدتها مرتبطة بحسابك👇",
                    "bottomHelperText": "",
                    "selectFlightActionLabel": "اختر رحلة",
                    "selectFlightActionPrompt": f"حدد الرحلة مع رقم الحجز {pnr} واسم العائلة {lastname}",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "e_ticket_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "selectFlightActionLabel",
                        "prompt": "selectFlightActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language[lang.lower()]},
            }
            
            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building send ticket email single booking card: {e}")
            logger.error(traceback.format_exc())
            return {}

    def send_ticket_email_multiple_bookings_card_widget(self, bookings_list: list, lang: str, lastname: str) -> str:
        """Build card widget for multiple bookings e-ticket selection.
        
        Args:
            bookings_list: List of booking details dictionaries
            lang: Language (English/Arabic)
            lastname: Last name of passenger
        
        Returns:
            str: JSON string of card widget
        """
        try:
            logger.info("[CardWidgetsService] Building send ticket email multiple bookings card")
            
            language = {"english": "en-US", "arabic": "ar-SA"}
            journeys = []
            
            for booking in bookings_list:
                dictionaries = booking.get("dictionaries", {})
                data = booking.get("data", {})
                pnr = data.get("id", "")
                bounds = data.get("air", {}).get("bounds", [])
                travelers = data.get("travelers", [])
                
                journey = {
                    "pnr": pnr,
                    "travelType": "outbound",
                    "connectionType": "",
                    "passengers": [
                        {
                            "title": t.get("names", [{}])[0].get("title", ""),
                            "firstName": t.get("names", [{}])[0].get("firstName", ""),
                            "lastName": t.get("names", [{}])[0].get("lastName", ""),
                        }
                        for t in travelers
                    ],
                    "flights": [],
                }
                
                # Determine connection type
                if bounds:
                    num_flights = len(bounds[0].get("flights", []))
                    connection_map = {1: "Non stop", 2: "1 stop", 3: "2 stop", 4: "3 stop", 5: "4 stop"}
                    journey["connectionType"] = connection_map.get(num_flights, f"{num_flights - 1} stop")
                
                for bound in bounds:
                    flights_list = bound.get("flights", [])
                    if not flights_list:
                        continue
                    
                    first_flight = dictionaries.get("flight", {}).get(flights_list[0].get("id", ""), {})
                    last_flight = dictionaries.get("flight", {}).get(flights_list[-1].get("id", ""), {})
                    
                    try:
                        dep_dt = datetime.fromisoformat(
                            first_flight.get("departure", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        arr_dt = datetime.fromisoformat(
                            last_flight.get("arrival", {}).get("dateTime", "").replace("Z", "+00:00")
                        )
                        dep_date_str = dep_dt.strftime("%b %d, %Y")
                        dep_time_str = dep_dt.strftime("%H:%M")
                        arr_date_str = arr_dt.strftime("%b %d, %Y")
                        arr_time_str = arr_dt.strftime("%H:%M")
                    except:
                        dep_date_str, dep_time_str = "", ""
                        arr_date_str, arr_time_str = "", ""
                    
                    origin_code = bound.get("originLocationCode", "")
                    dest_code = bound.get("destinationLocationCode", "")
                    origin_city = (
                        dictionaries.get("location", {}).get(origin_code, {}).get("cityName", origin_code).title()
                    )
                    dest_city = dictionaries.get("location", {}).get(dest_code, {}).get("cityName", dest_code).title()
                    
                    duration_seconds = bound.get("duration", 0)
                    hours = (duration_seconds // 60) // 60
                    minutes = (duration_seconds // 60) % 60
                    duration_str = f"{hours}hr {minutes}m"
                    
                    num_segments = len(flights_list)
                    layover_type = (
                        "Non-stop"
                        if num_segments == 1
                        else f"{num_segments - 1} Stop"
                        if num_segments == 2
                        else f"{num_segments - 1} Stops"
                    )
                    
                    flight_numbers = [
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingAirlineCode', '')}"
                        f"{dictionaries.get('flight', {}).get(f.get('id', ''), {}).get('marketingFlightNumber', '')}"
                        for f in flights_list
                    ]
                    
                    booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
                    booking_class = flights_list[0].get("bookingClass", "")
                    travel_class = next((v for k, v in booking_class_map.items() if booking_class in k), "Unknown")
                    
                    journey["flights"].append(
                        {
                            "departure": {
                                "city": origin_city,
                                "code": origin_code,
                                "date": dep_date_str,
                                "time": dep_time_str,
                            },
                            "arrival": {
                                "city": dest_city,
                                "code": dest_code,
                                "date": arr_date_str,
                                "time": arr_time_str,
                            },
                        "segmentInfo": {
                            "duration": duration_str,
                            "type": layover_type,
                            "flightNumber": ", ".join(flight_numbers),
                                "bookingClass": travel_class,
                            },
                        }
                    )
                
                journeys.append(journey)
            
            labels = {
                "english": {
                    "topHelperText": "Got it! Here are the upcoming flights I found associated with your account👇",
                    "bottomHelperText": "",
                    "selectFlightActionLabel": "Select flight",
                    "selectFlightActionPrompt": f"send e ticket for pnr {{{{pnr}}}} and lastname {lastname}",
                },
                "arabic": {
                    "topHelperText": "فهمت! إليك الرحلات القادمة المرتبطة بحسابك👇",
                    "bottomHelperText": "",
                    "selectFlightActionLabel": "اختر رحلة",
                    "selectFlightActionPrompt": f"إرسال تذكرة إلكترونية لرقم الحجز {{{{pnr}}}} واسم العائلة {lastname}",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "e_ticket_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "selectFlightActionLabel",
                        "prompt": "selectFlightActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
            }

            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building send ticket email multiple bookings card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # ALFURSAN PROFILE UPDATE CARD
    # Used by: alfursan_fields_to_update
    # ==========================================================================
    
    def alfursan_fields_card_widget(self, lang: str) -> dict:
        """Build card widget for Alfursan profile fields selection.
        
        Used by:
            - alfursan_fields_to_update tool (Step 1 of profile update)
        
        Args:
            lang: Language (English or Arabic)
        
        Returns:
            dict: Card widget configuration with all editable profile fields
        """
        try:
            # Determine language code
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            # Labels based on language
            if lang_lower == "english":
                labels = {"topHelperText": "Great! 🎉 What would you like to update today?"}
                additional_labels = {
                    "nameLabel": "Alfursan Name",
                    "nationalityLabel": "Nationality",
                    "emailLabel": "Email",
                    "phoneNumberLabel": "Phone Number",
                    "dateOfBirthLabel": "Date of Birth",
                    "passportNumberLabel": "Passport Number",
                }
            else:  # Arabic
                labels = {"topHelperText": "رائع! 🎉 ما الذي ترغب في تحديثه اليوم؟"}
                additional_labels = {
                    "nameLabel": "الاسم",
                    "nationalityLabel": "الجنسية",
                    "emailLabel": "البريد الإلكتروني",
                    "phoneNumberLabel": "رقم الهاتف",
                    "dateOfBirthLabel": "تاريخ الميلاد",
                    "passportNumberLabel": "رقم جواز السفر",
                }
            
            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "profile_fields_display",
                "labels": labels,
                "payload": {
                    "fields": [
                        {
                            "name": "name",
                            "actionType": "llm",
                            "label": additional_labels["nameLabel"],
                            "prompt": "I want to update my name in alfursan",
                        },
                        {
                            "name": "nationality",
                            "actionType": "llm",
                            "label": additional_labels["nationalityLabel"],
                            "prompt": "I want to update my nationality in my alfursan",
                        },
                        {
                            "name": "email",
                            "actionType": "llm",
                            "label": additional_labels["emailLabel"],
                            "prompt": "I want to update my email in alfursan",
                        },
                        {
                            "name": "phoneNumber",
                            "actionType": "llm",
                            "label": additional_labels["phoneNumberLabel"],
                            "prompt": additional_labels["phoneNumberLabel"],
                        },
                        {
                            "name": "dateOfBirth",
                            "actionType": "llm",
                            "label": additional_labels["dateOfBirthLabel"],
                            "prompt": "I want to update DOB in my alfursan",
                        },
                        {
                            "name": "passport",
                            "actionType": "llm",
                            "label": additional_labels["passportNumberLabel"],
                            "prompt": "I want to update passport number in my alfursan",
                        },
                    ]
                },
                "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
            }
            
            return card_widget
            
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building alfursan fields card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # ALFURSAN FIELD INPUT CARDS
    # Used by: update_alfursan (Step 2)
    # ==========================================================================
    
    def alfursan_passport_input_card_widget(self, lang: str, channel: str = "web") -> dict:
        """Build card widget for passport number input.
        
        Used by: update_alfursan tool (Step 2 - passport field)
        
        Args:
            lang: Language (English or Arabic)
            channel: Channel type (mobile or web)
        
        Returns:
            dict: Card widget configuration for passport input
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            if lang_lower == "english":
                labels = {
                    "topHelperText": "Got it! Please enter your updated passport number below:",
                    "updateDetailsActionLabel": "Update now",
                    "updateDetailsActionPrompt": "Update my passport number to {{passport}}"
                    if channel == "web"
                    else "Update my passport number to {{passportNo}}",
                }
                field_label = "Passport Number"
            else:
                labels = {
                    "topHelperText": "تم الاستلام! الرجاء إدخال رقم جواز سفرك المحدّث أدناه:",
                    "updateDetailsActionLabel": "تحديث الآن",
                    "updateDetailsActionPrompt": "تحديث رقم جواز سفري إلى {{passport}}"
                    if channel == "web"
                    else "تحديث رقم جواز سفري إلى {{passportNo}}",
                }
                field_label = "رقم جواز السفر"
            
            # Mobile uses different card type and field name
            if channel == "mobile":
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_passport_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "passportNo",
                            "label": field_label,
                            "type": "text",
                            "currentValue": "",
                            "placeholder": "Passport Number",
                            "rules": ["required"],
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            else:
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "passport",
                            "label": field_label,
                            "type": "text",
                            "currentValue": "",
                            "placeholder": "Passport Number",
                            "rules": ["required"],
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building passport input card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def alfursan_dob_input_card_widget(self, lang: str, channel: str = "web") -> dict:
        """Build card widget for date of birth input.
        
        Used by: update_alfursan tool (Step 2 - DOB field)
        
        Args:
            lang: Language (English or Arabic)
            channel: Channel type (mobile or web)
        
        Returns:
            dict: Card widget configuration for DOB input
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            if lang_lower == "english":
                labels = {
                    "topHelperText": "Got it! What is your updated date of birth? Please type below:",
                    "updateDetailsActionLabel": "Update now",
                    "updateDetailsActionPrompt": "Update my date of birth to {{dateOfBirth}}",
                }
                field_label = "Date of Birth"
            else:
                labels = {
                    "topHelperText": "تم الاستلام! ما هو تاريخ ميلادك المحدّث؟ يرجى كتابته أدناه:",
                    "updateDetailsActionLabel": "تحديث الآن",
                    "updateDetailsActionPrompt": "تحديث تاريخ ميلادي إلى {{dateOfBirth}}",
                }
                field_label = "تاريخ الميلاد"
            
            # Mobile uses different card type
            if channel == "mobile":
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_dob_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "dateOfBirth",
                            "label": field_label,
                            "type": "text",
                            "currentValue": "29-07-1993",
                            "placeholder": "29-07-1993",
                            "rules": ["required"],
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            else:
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "dateOfBirth",
                            "label": field_label,
                            "type": "text",
                            "currentValue": "29-07-1993",
                            "placeholder": "29-07-1993",
                            "rules": ["required"],
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building DOB input card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def alfursan_nationality_input_card_widget(self, countries: list, lang: str, channel: str = "web") -> dict:
        """Build card widget for nationality selection.
        
        Used by: update_alfursan tool (Step 2 - nationality field)
        
        Args:
            countries: List of countries from API
            lang: Language (English or Arabic)
            channel: Channel type (mobile or web)
        
        Returns:
            dict: Card widget configuration for nationality dropdown
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            # Build country options
            country_options = [
                {"label": country.get("countryName"), "value": country.get("isoCode")} for country in countries
            ]
            
            if lang_lower == "english":
                labels = {
                    "topHelperText": "Got it! Please select your nationality below:",
                    "updateDetailsActionLabel": "Update now",
                    "updateDetailsActionPrompt": "Update my nationality to {{nationality}}",
                }
                field_label = "Nationality"
            else:
                labels = {
                    "topHelperText": "تم الاستلام! يرجى اختيار جنسيتك من القائمة أدناه:",
                    "updateDetailsActionLabel": "تحديث الآن",
                    "updateDetailsActionPrompt": "تحديث جنسيتي إلى {{nationality}}",
                }
                field_label = "الجنسية"
            
            # Mobile uses different card type
            if channel == "mobile":
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_nationality_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "nationality",
                            "label": field_label,
                            "type": "select",
                            "currentValue": "IN",
                            "placeholder": "Indian",
                            "options": country_options,
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            else:
                card_widget = {
                    "template": "custom_card",
                    "type": "edit_field",
                    "labels": labels,
                    "payload": {
                        "field": {
                            "name": "nationality",
                            "label": field_label,
                            "type": "select",
                            "currentValue": "IN",
                            "placeholder": "Indian",
                            "options": country_options,
                        }
                    },
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                    "actions": [
                        {
                            "id": "",
                            "type": "prompt",
                            "label": "updateDetailsActionLabel",
                            "prompt": "updateDetailsActionPrompt",
                            "variant": "primary",
                        }
                    ],
                }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building nationality input card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def alfursan_phone_input_card_widget(self, phone_codes: list, lang: str) -> dict:
        """Build card widget for phone number input.
        
        Used by: update_alfursan tool (Step 2 - phone field)
        
        Args:
            phone_codes: List of phone codes
            lang: Language (English or Arabic)
        
        Returns:
            dict: Card widget configuration for phone input
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            if lang_lower == "english":
                labels = {
                    "topHelperText": "Absolutely! Just type in the new phone number you'd like to update it to below 👇",
                    "bottomHelperText": "",
                    "phoneNoFieldLabel": "Phone Number",
                    "phoneNoFieldPlaceholder": "Phone Number",
                    "phoneNoFieldRequiredRuleLabel": "Phone number is required",
                    "phoneFormatRuleLabel": "Please enter a valid phone number with country code, for example:  +966*********",
                    "formSubmitActionLabel": "Submit",
                    "formSubmitActionPrompt": "Update my alfursan phoneNumber to {{phoneNo}}",
                }
            else:
                labels = {
                    "topHelperText": "بالطبع! فقط اكتب رقم الهاتف الجديد الذي تود تحديثه أدناه 👇",
                    "bottomHelperText": "",
                    "phoneNoFieldLabel": "رقم الهاتف",
                    "phoneNoFieldPlaceholder": "رقم الهاتف",
                    "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                    "phoneFormatRuleLabel": "يرجى إدخال رقم هاتف صالح مع رمز الدولة، على سبيل المثال: +966*********",
                    "formSubmitActionLabel": "إرسال",
                    "formSubmitActionPrompt": "حدّث رقم هاتفي في الفرسان إلى {{phoneNo}}",
                }
            
            card_widget = {
                "template": "custom_card",
                "type": "emd_inquiry_phone_number_form",
                "labels": labels,
                "payload": {
                    "fields": [
                        {
                            "label": "Phone Number",
                            "key": "phoneNo",
                            "placeholder": "Phone number",
                            "type": "text",
                            "required": True,
                            "rules": [
                                {"label": "phoneNoFieldRequiredRuleLabel", "name": "required"},
                                {"label": "phoneFormatRuleLabel", "name": "phoneNo"},
                            ],
                            "value": "",
                            "config": {"prefix": "+91"},
                        }
                    ],
                    "phoneCodes": phone_codes,
                },
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "formSubmitActionLabel",
                        "redirectUrl": "",
                        "blob": "",
                        "prompt": "formSubmitActionPrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
            }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building phone input card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def alfursan_email_input_card_widget(self, lang: str) -> dict:
        """Build card widget for email input.
        
        Used by: update_alfursan tool (Step 2 - email field)
        
        Args:
            lang: Language (English or Arabic)
        
        Returns:
            dict: Card widget configuration for email input
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            if lang_lower == "english":
                labels = {
                    "topHelperText": "Got it! What is your new email address? Please, type below:",
                    "updateDetailsActionLabel": "Update now",
                    "fieldLabel": "Email address",
                    "updateDetailsActionPrompt": "Update my email to {{email}}",
                }
                field_label = "Email Address"
            else:
                labels = {
                    "topHelperText": "تم! ما هو عنوان بريدك الإلكتروني الجديد؟ من فضلك، اكتبه أدناه:",
                    "updateDetailsActionLabel": "تحديث الآن",
                    "fieldLabel": "عنوان البريد الإلكتروني",
                    "updateDetailsActionPrompt": "حدّث بريدي الإلكتروني إلى {{email}}",
                }
                field_label = "Email Address"
            
            card_widget = {
                "template": "custom_card",
                "type": "edit_field",
                "labels": labels,
                "payload": {
                    "field": {
                        "name": "email",
                        "label": field_label,
                        "type": "text",
                        "currentValue": "example@gmail.com",
                        "placeholder": "example@gmail.com",
                        "rules": ["required", "email"],
                    }
                },
                "config": {"language": language_code},
                "actions": [
                    {
                        "id": "",
                        "type": "prompt",
                        "label": "updateDetailsActionLabel",
                        "prompt": "updateDetailsActionPrompt",
                        "variant": "primary",
                    }
                ],
            }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building email input card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def hotel_recommendations_card_widget(
        self, hotel_list: list, city_names: list, landmark: str = None, lang: str = "English"
    ) -> dict:
        """Build card widget for hotel recommendations display.
        
        Used by: hotel_recommendations tool
        
        Args:
            hotel_list: List of hotel details
            city_names: List of city names
            landmark: Optional landmark
            lang: Language (English or Arabic)
        
        Returns:
            dict: Card widget configuration for hotel recommendations
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            # Format cities list for display
            if len(city_names) == 1:
                formatted_cities = city_names[0]
            else:
                formatted_cities = ", ".join(city_names[:-1]) + " and " + city_names[-1]
            
            # Build labels (English only as per user request)
            if landmark:
                top_helper = f"Sure! I'd be glad to help you with that! Here are some hotel recommendations near {landmark} in {formatted_cities}:"
            else:
                top_helper = f"Sure! I'd be glad to help you with that! Here are some hotel recommendations in {formatted_cities}:"
            
            labels = {
                "topHelperText": top_helper,
                "bottomHelperText": f"Please note that prices and availability may vary, so I recommend checking booking.com for the latest information. Enjoy your stay in {formatted_cities}!",
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "hotel_details",
                "labels": labels,
                "payload": {"hotel_list": hotel_list},
                "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
            }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building hotel recommendations card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def fare_options_card_widget(self, fare_categories: list, lang: str) -> dict:
        """Build card widget for fare options display.
        
        Used by: get_fare_options tool
        
        Args:
            fare_categories: List of fare category dictionaries
            lang: Language (English or Arabic)
        
        Returns:
            dict: Card widget configuration for fare options
        """
        try:
            lang_lower = lang.lower()
            language_code = "en-US" if lang_lower == "english" else "ar-SA"
            
            def to_camel_case(text: str) -> str:
                """Convert 'Guest Saver' to 'guestSaverLabel'."""
                words = text.split(" ")
                return words[0].lower() + "".join(w.capitalize() for w in words[1:]) + "Label"
            
            # Build fare options
            fare_options = []
            
            for category in fare_categories:
                fare_option = {
                    "label": to_camel_case(category["fareDescription"]),
                    "value": category["fareDescription"],
                    "fees": [],
                    "totalPrice": category["totalPrice"],
                }
                
                allowances = category.get("allowances", {})
                baggage = allowances.get("baggage_allowance", {})
                flight_change = allowances.get("flight_change", {})
                cancellation = allowances.get("cancellation", {})
                
                # Baggage
                if baggage and baggage.get("quantity", 0) > 0:
                    fare_option["fees"].append(
                        {
                        "label": "baggageLabel",
                            "value": f"{baggage['quantity']} pc X {baggage['weight']}{baggage['unit']}",
                        }
                    )
                
                # Flight change
                if flight_change and flight_change.get("is_allowed"):
                    fare_option["fees"].append(
                        {"label": "flightChangeLabel", "value": f"{flight_change['currency']} {flight_change['price']}"}
                    )
                else:
                    fare_option["fees"].append({"label": "flightChangeLabel", "value": "Not Allowed"})
                
                # Cancellation
                if cancellation and cancellation.get("is_allowed"):
                    fare_option["fees"].append(
                        {"label": "cancellationLabel", "value": f"{cancellation['currency']} {cancellation['price']}"}
                    )
                else:
                    fare_option["fees"].append({"label": "cancellationLabel", "value": "Not Permitted"})
                
                fare_options.append(fare_option)
            
            # Update Arabic values if needed
            if lang_lower == "arabic":
                for fare in fare_options:
                    label_to_arabic = {
                        "guestSaverLabel": "ضيافه توفير",
                        "guestBasicLabel": "ضيافه أساسية",
                        "guestSemiFlexLabel": "ضيافه مرنة",
                        "guestFlexLabel": "ضيف مرن",
                        "businessBasicLabel": "أعمال أساسية",
                        "businessSemiFlexLabel": "أعمال شبه مرنه",
                        "businessFlexLabel": "أعمال مرنة",
                        "firstFlexLabel": "أولى مرنة",
                    }
                    fare["value"] = label_to_arabic.get(fare["label"], fare["value"])
            
            # Build labels
            labels = {
                "english": {
                    "guestSaverLabel": "Guest Saver",
                    "guestBasicLabel": "Guest Basic",
                    "guestSemiFlexLabel": "Guest Semi Flex",
                    "guestFlexLabel": "Guest Flex",
                    "businessBasicLabel": "Business Basic",
                    "businessSemiFlexLabel": "Business Semi Flex",
                    "businessFlexLabel": "Business Flex",
                    "firstFlexLabel": "First Flex",
                    "baggageLabel": "Baggage",
                    "flightChangeLabel": "Flight Change",
                    "cancellationLabel": "Cancellation",
                    "noShowLabel": "No Show",
                    "topHelperText": "Perfect! Now, please select your preferred fare:",
                    "selectFarePrompt": "Select {{fareType}} fare",
                    "selectFareActionLabel": "Select fare",
                    "isNotPermittedLabel": "Not Permitted",
                    "isFreeLabel": "Free",
                    "isNotIncludedLabel": "Not Included",
                },
                "arabic": {
                    "baggageLabel": "الأمتعة",
                    "flightChangeLabel": "تغيير الرحلة",
                    "cancellationLabel": "الإلغاء",
                    "noShowLabel": "عدم الحضور",
                    "topHelperText": "رائع! يرجى اختيار الأجرة التي تفضلها:",
                    "selectFarePrompt": "اختر أجرة {{fareType}}",
                    "selectFareActionLabel": "اختر الأسعار",
                    "isNotPermittedLabel": "غير مسموح",
                    "isFreeLabel": "مجاني",
                    "isNotIncludedLabel": "غير متضمن",
                },
            }
            
            card_widget = {
                "template": "custom_card",
                "type": "baggage_selection",
                "labels": labels[lang_lower],
                "payload": {"baggageOptions": fare_options},
                "actions": [
                    {
                    "id": "selectFare",
                    "type": "prompt",
                    "label": "selectFareActionLabel",
                    "blob": "",
                    "prompt": "selectFarePrompt",
                        "variant": "primary",
                    }
                ],
                "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
            }
            
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building fare options card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    # ==========================================================================
    # ALFURSAN ID PHONE NUMBER INPUT CARD
    # Used by: get_alfursan_id (helper function)
    # ==========================================================================
    
    def alfursan_id_phone_number_card_widget(self, phone_codes: list, lang: str) -> str:
        """Build card widget for Alfursan ID phone number input.
        
        Used by:
            - get_alfursan_id tool (helper function)
        
        Args:
            phone_codes: List of country phone codes
            lang: Language (english/arabic)
        
        Returns:
            Card widget JSON string
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Of course! I just need the phone number linked to your AlFursan ID to find your account.📱 Please enter your number with country code below👇",
                "bottomHelperText": "",
                "phoneNoFieldLabel": "Phone Number",
                "phoneNoFieldPlaceholder": "Phone Number",
                "phoneNoFieldRequiredRuleLabel": "Phone number is required",
                "phoneFormatRuleLabel": "Please enter a valid phone number with country code, for example:  +966*********",
                "formSubmitActionLabel": "Submit",
                "formSubmitActionPrompt": "Phone Number for Getting ALfursan ID is : {{phoneNo}}",
            },
            "arabic": {
                "topHelperText": "بالتأكيد! فقط أحتاج إلى رقم الهاتف المرتبط بمعرف الفرسان الخاص بك للعثور على حسابك.📱 الرجاء إدخال رقمك مع رمز الدولة أدناه👇",
                "bottomHelperText": "",
                "phoneNoFieldLabel": "رقم الهاتف",
                "phoneNoFieldPlaceholder": "رقم الهاتف",
                "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                "phoneFormatRuleLabel": "يرجى إدخال رقم هاتف صالح مع رمز الدولة، على سبيل المثال: +966*********",
                "formSubmitActionLabel": "إرسال",
                "formSubmitActionPrompt": "رقم الهاتف للحصول على هوية الفرسان هو: {{phoneNo}}",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "emd_inquiry_phone_number_form",
            "labels": labels[lang.lower()],
            "payload": {
                "fields": [
                    {
                        "label": "Phone Number",
                        "key": "phoneNo",
                        "placeholder": "Phone number",
                        "type": "text",
                        "required": True,
                        "rules": [
                            {"label": "phoneNoFieldRequiredRuleLabel", "name": "required"},
                            {"label": "phoneFormatRuleLabel", "name": "phoneNo"},
                        ],
                        "value": "",
                        "config": {"prefix": "+91"},
                    }
                ],
                "phoneCodes": phone_codes,
            },
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "formSubmitActionLabel",
                    "redirectUrl": "",
                    "blob": "",
                    "prompt": "formSubmitActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        # Return as JSON object
        return card_widget
    
    # ==========================================================================
    # EMD PHONE NUMBER INPUT CARD
    # Used by: get_phone_number_for_emd
    # ==========================================================================
    
    def emd_phone_number_card_widget(self, phone_codes: list, lang: str) -> dict:
        """Build card widget for EMD phone number input.
        
        Used by:
            - get_phone_number_for_emd tool
        
        Args:
            phone_codes: List of country phone codes
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Of course! I just need the phone number linked to your AlFursan ID to find your account.📱 Please enter your number with country code below👇",
                "bottomHelperText": "",
                "phoneNoFieldLabel": "Phone Number",
                "phoneNoFieldPlaceholder": "Phone Number",
                "phoneNoFieldRequiredRuleLabel": "Phone number is required",
                "phoneFormatRuleLabel": "Please enter a valid phone number with country code, for example:  +966*********",
                "formSubmitActionLabel": "Submit",
                "formSubmitActionPrompt": "Phone Number for EMD Inquiry: {{phoneNo}}",
            },
            "arabic": {
                "topHelperText": "بالتأكيد! فقط أحتاج إلى رقم الهاتف المرتبط بمعرف الفرسان الخاص بك للعثور على حسابك.📱 الرجاء إدخال رقمك مع رمز الدولة أدناه👇",
                "bottomHelperText": "",
                "phoneNoFieldLabel": "رقم الهاتف",
                "phoneNoFieldPlaceholder": "رقم الهاتف",
                "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                "phoneFormatRuleLabel": "يرجى إدخال رقم هاتف صالح مع رمز الدولة، على سبيل المثال: +966*********",
                "formSubmitActionLabel": "إرسال",
                "formSubmitActionPrompt": "رقم الهاتف لاستعلام EMD: {{phoneNo}}",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "emd_inquiry_phone_number_form",
            "labels": labels[lang.lower()],
            "payload": {
                "fields": [
                    {
                        "label": "Phone Number",
                        "key": "phoneNo",
                        "placeholder": "Phone number",
                        "type": "text",
                        "required": True,
                        "rules": [
                            {"label": "phoneNoFieldRequiredRuleLabel", "name": "required"},
                            {"label": "phoneFormatRuleLabel", "name": "phoneNo"},
                        ],
                        "value": "",
                        "config": {"prefix": "+91"},
                    }
                ],
                "phoneCodes": phone_codes,
            },
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "formSubmitActionLabel",
                    "redirectUrl": "",
                    "blob": "",
                    "prompt": "formSubmitActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # ALFURSAN PROGRAM FORM CARD
    # Used by: present_alfursan_program_form
    # ==========================================================================
    
    def alfursan_program_form_card_widget(self, alfursan_program: list, lang: str) -> dict:
        """Build card widget for Alfursan program form.
        
        Used by:
            - present_alfursan_program_form tool
        
        Args:
            alfursan_program: List of alfursan programs with label and value
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Enter you flyer program details below.",
                "submitButtonLabel": "Submit",
                "submitButtonPrompt": "Selected flyer name is {{flyerProgramName}} and its number is {{flyerNumber}}",
                "selectProgramNameFieldLabel": "Select the frequent flyer program ",
                "selectProgramNameFieldPlaceholder": "Select program",
                "selectProgramNameFieldRequiredRuleLabel": "Select the program",
                "programNumberFieldLabel": "Program number",
                "programNumberFieldPlaceholder": "Enter the program number",
                "programNumberFieldRequiredRuleLabel": "Program number required",
            },
            "arabic": {
                "topHelperText": "أدخل تفاصيل برنامج المسافرين الخاص بك أدناه.",
                "submitButtonLabel": "إرسال",
                "submitButtonPrompt": "اسم البرنامج المحدد هو {{flyerProgramName}} ورقمه هو {{flyerNumber}}",
                "selectProgramNameFieldLabel": "حدد برنامج المسافرين المتكرر",
                "selectProgramNameFieldPlaceholder": "حدد البرنامج",
                "selectProgramNameFieldRequiredRuleLabel": "حدد البرنامج",
                "programNumberFieldLabel": "رقم البرنامج",
                "programNumberFieldPlaceholder": "أدخل رقم البرنامج",
                "programNumberFieldRequiredRuleLabel": "رقم البرنامج مطلوب",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "select_frequent_flyer",
            "labels": labels[lang.lower()],
            "payload": {"details": {"programs": alfursan_program}},
            "actions": [
                {
                    "id": "submit",
                    "type": "prompt",
                    "label": "submitButtonLabel",
                    "prompt": "submitButtonPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # ALFURSAN OTP INPUT CARD
    # Used by: send_otp_for_alfursan
    # ==========================================================================
    
    def alfursan_otp_form_card_widget(self, phone_number: str, lang: str) -> dict:
        """Build card widget for Alfursan OTP input to retrieve Alfursan ID.
        
        Used by:
            - send_otp_for_alfursan tool
        
        Args:
            phone_number: Phone number OTP was sent to
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": f"Great! 👏 To proceed, please enter the 6-digit verification code that was sent to your number {phone_number}.<br><br>Note: If you are facing any issues, click resend to receive a new code after the 60 second timer ends. ⏱️",
                "submitActionPrompt": "OTP Alfursan ID {{otp}}",
                "resendActionPrompt": "Resend via SMS",
                "submitActionLabel": "Submit",
                "resendActionLabel": "Resend via SMS",
                "otpFieldPlaceholder": "Enter the OTP",
                "otpFieldRequiredRuleLabel": "OTP is required",
            },
            "arabic": {
                "topHelperText": f'رائع! 👏 للمتابعة، يرجى إدخال رمز التحقق المكوّن من 6 أرقام والذي تم إرساله إلى رقمك <span dir="ltr">{phone_number}</span>.<br><br>ملاحظة: إذا واجهت أي مشكلة، اضغط على إعادة الإرسال للحصول على رمز جديد بعد انتهاء مؤقت الـ60 ثانية. ⏱️',
                "submitActionPrompt": "معرف الفرسان OTP {{otp}}",
                "resendActionPrompt": "إعادة الإرسال عبر الرسائل القصيرة",
                "submitActionLabel": "إرسال",
                "resendActionLabel": "إعادة الإرسال عبر الرسائل القصيرة",
                "otpFieldPlaceholder": "أدخل رمز التحقق",
                "otpFieldRequiredRuleLabel": "رمز التحقق مطلوب",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "emd_inquiry_otp_form",
            "labels": labels[lang.lower()],
            "payload": {
                "contactDetails": {"phoneNo": phone_number},
                "fields": [
                    {
                        "label": "",
                        "key": "otp",
                        "placeholder": "otpFieldPlaceholder",
                        "type": "text",
                        "required": True,
                        "rules": [{"name": "required", "label": "otpFieldRequiredRuleLabel"}],
                        "value": "",
                    }
                ],
            },
            "actions": [
                {
                    "id": "submit",
                    "label": "submitActionLabel",
                    "prompt": "submitActionPrompt",
                    "type": "prompt",
                    "variant": "primary",
                },
                {
                    "id": "resend",
                    "label": "resendActionLabel",
                    "prompt": "resendActionPrompt",
                    "type": "prompt",
                    "variant": "link",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        # Return as JSON object
        return card_widget
    
    # ==========================================================================
    # EMD OTP INPUT CARD
    # Used by: send_otp_for_emd
    # ==========================================================================
    
    def emd_otp_card_widget(self, phone_number: str, lang: str) -> dict:
        """Build card widget for EMD OTP input.
        
        Used by:
            - send_otp_for_emd tool
        
        Args:
            phone_number: Phone number OTP was sent to
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": f"Great! 👏 To proceed, please enter the 6-digit verification code that was sent to your number {phone_number}.<br><br>Note: If you are facing any issues, click resend to receive a new code after the 60 second timer ends. ⏱️",
                "submitActionPrompt": "OTP for EMD Inquiry: {{otp}}",
                "resendActionPrompt": "Resend via SMS",
                "submitActionLabel": "Submit",
                "resendActionLabel": "Resend via SMS",
                "otpFieldPlaceholder": "Enter the OTP",
                "otpFieldRequiredRuleLabel": "OTP is required",
            },
            "arabic": {
                "topHelperText": f'رائع! 👏 للمتابعة، يرجى إدخال رمز التحقق المكوّن من 6 أرقام والذي تم إرساله إلى رقمك <span dir="ltr">{phone_number}</span>.<br><br>ملاحظة: إذا واجهت أي مشكلة، اضغط على إعادة الإرسال للحصول على رمز جديد بعد انتهاء مؤقت الـ60 ثانية. ⏱️',
                "submitActionPrompt": "رمز التحقق لاستعلام EMD: {{otp}}",
                "resendActionPrompt": "إعادة الإرسال عبر الرسائل القصيرة",
                "submitActionLabel": "إرسال",
                "resendActionLabel": "إعادة الإرسال عبر الرسائل القصيرة",
                "otpFieldPlaceholder": "أدخل رمز التحقق",
                "otpFieldRequiredRuleLabel": "رمز التحقق مطلوب",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "emd_inquiry_otp_form",
            "labels": labels[lang.lower()],
            "payload": {
                "contactDetails": {"phoneNo": phone_number},
                "fields": [
                    {
                        "label": "",
                        "key": "otp",
                        "placeholder": "otpFieldPlaceholder",
                        "type": "text",
                        "required": True,
                        "rules": [{"name": "required", "label": "otpFieldRequiredRuleLabel"}],
                        "value": "",
                    }
                ],
            },
            "actions": [
                {
                    "id": "submit",
                    "label": "submitActionLabel",
                    "prompt": "submitActionPrompt",
                    "type": "prompt",
                    "variant": "primary",
                },
                {
                    "id": "resend",
                    "label": "resendActionLabel",
                    "prompt": "resendActionPrompt",
                    "type": "prompt",
                    "variant": "link",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        # Return as JSON object
        return card_widget
    
    # ==========================================================================
    # EMD VOUCHERS LIST CARD
    # Used by: ticket_emd
    # ==========================================================================
    
    def emd_vouchers_card_widget(self, response_data: dict, lang: str) -> dict:
        """Build card widget for EMD vouchers list or not found message.
        
        Used by:
            - ticket_emd tool
        
        Args:
            response_data: Response data from EMD ticket API
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        try:
            # Parse EMD response to extract vouchers
            vouchers = self._parse_emd_vouchers(response_data)
            
            if len(vouchers) > 0:
                # Build vouchers list card
                formatted_vouchers = {
                    "vouchers": [
                        {
                            "label": "voucherLabel",
                            "values": {
                                "id": v.get("id", v.get("voucherNo", "")),
                                "expiryDate": v.get("expiryDate", "N/A"),
                                "price": {
                                    "currency": v.get("price", {}).get("currency", ""),
                                    "amount": v.get("price", {}).get("amount", ""),
                                },
                            },
                        }
                        for v in vouchers
                    ]
                }
                
                labels = {
                    "english": {
                        "topHelperText": "Here are the vouchers associated with your account.",
                        "bottomHelperText": "For easy access, you can copy and add the voucher number to your <a target='_blank' rel='noopener noreferrer' href='https://uat.dcloud.saudia.com/en-SA '>e-wallet ↗</a>",
                        "voucherLabel": "Voucher",
                        "expiresLabel": "Expires",
                    },
                    "arabic": {
                        "topHelperText": "هذه هي القسائم المرتبطة بحسابك.",
                        "bottomHelperText": "للوصول السهل، يمكنك نسخ رقم القسيمة وإضافته إلى <a target='_blank' rel='noopener noreferrer' href='https://uat.dcloud.saudia.com/ar-SA'>محفظتك الإلكترونية ↗</a>",
                        "voucherLabel": "القسيمة",
                        "expiresLabel": "تاريخ الانتهاء",
                    },
                }
                
                card_widget = {
                    "template": "custom_card",
                    "type": "vouchers_list",
                    "labels": labels[lang.lower()],
                    "payload": formatted_vouchers,
                    "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
                }
            else:
                # Build vouchers not found card
                labels = {
                    "english": {
                        "topHelperText": "I'm sorry, i couldn't find any voucher or e-ticket associated with your number. 😕",
                        "tryAgainActionPrompt": "Retry EMD inquiry with a different phone number.",
                        "tryAgainActionLabel": "Try a different number",
                        "noFurtherActionLabel": "No further actions needed",
                        "noFurtherActionPrompt": "No further actions needed",
                    },
                    "arabic": {
                        "topHelperText": "عذرًا، لم أتمكن من العثور على أي قسيمة أو تذكرة إلكترونية مرتبطة برقمك. 😕",
                        "tryAgainActionPrompt": "أعد محاولة استعلام EMD باستخدام رقم هاتف مختلف.",
                        "tryAgainActionLabel": "جرّب رقمًا مختلفًا",
                        "noFurtherActionLabel": "لا توجد إجراءات أخرى مطلوبة",
                        "noFurtherActionPrompt": "لا توجد إجراءات أخرى مطلوبة",
                    },
                }
                
                card_widget = {
                    "template": "custom_card",
                    "type": "vouchers_not_found",
                    "labels": labels[lang.lower()],
                    "payload": {},
                    "actions": [
                        {
                            "id": "tryAgain",
                            "label": "tryAgainActionLabel",
                            "type": "prompt",
                            "prompt": "tryAgainActionPrompt",
                            "variant": "primary",
                        },
                        {
                            "id": "noFurther",
                            "label": "noFurtherActionLabel",
                            "type": "prompt",
                            "prompt": "noFurtherActionPrompt",
                            "variant": "primary",
                        },
                    ],
                    "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
                }
            
            # Return as JSON string
            return card_widget
        
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building EMD vouchers card: {e}")
            logger.error(traceback.format_exc())
            return {}
    
    def _parse_emd_vouchers(self, response_data: dict) -> list:
        """
        Helper function to parse EMD response and extract voucher details.
        
        Args:
            response_data: Response from EMD ticket API
        
        Returns:
            List of voucher dictionaries with id, price, expiryDate
        """
        
        try:
            result = []
            
            emd_data = response_data.get("EMD", {})
            eticket_data = response_data.get("ETICKET", {})
            
            # Handle error cases
            if emd_data in [
                "ITEM/DATA NOT FOUND OR DATA NOT EXISTING",
                "RESPONSE TOO LONG - USE ADDITIONAL QUALIFIERS",
            ] or (isinstance(emd_data, dict) and "error" in emd_data):
                emd_data = {}
            
            if eticket_data in [
                "ITEM/DATA NOT FOUND OR DATA NOT EXISTING",
                "RESPONSE TOO LONG - USE ADDITIONAL QUALIFIERS",
            ] or (isinstance(eticket_data, dict) and "error" in eticket_data):
                eticket_data = {}
            
            # Parse eticket data
            if isinstance(eticket_data, dict):
                for voucher_no, voucher_data in eticket_data.items():
                    voucher = self._extract_single_voucher(voucher_no, voucher_data)
                    if voucher:
                        result.append(voucher)
            
            # Parse EMD data
            if isinstance(emd_data, dict):
                for voucher_no, voucher_data in emd_data.items():
                    voucher = self._extract_single_voucher(voucher_no, voucher_data)
                    if voucher:
                        result.append(voucher)
            
            # Filter and sort vouchers
            result = self._filter_and_sort_emd_vouchers(result)
            
            # Limit to 10 vouchers
            return result[:10]
        
        except Exception as e:
            logger.error(f"[_parse_emd_vouchers] Error: {e}")
            logger.error(traceback.format_exc())
            return []
    
    def _extract_single_voucher(self, voucher_no: str, voucher_data: dict) -> dict:
        """
        Extract single voucher information.
        
        Args:
            voucher_no: Voucher number
            voucher_data: Voucher data dictionary
        
        Returns:
            Dictionary with voucher info or None
        """
        try:
            doc_group = voucher_data.get("docGroup", {})
            fare_info = doc_group.get("fareInfo", {})
            monetary_details = fare_info.get("monetaryDetails", [])
            
            # Get amount
            amount_entry = next((md for md in monetary_details if md.get("typeQualifier") == "T"), None)
            if amount_entry:
                amount_value = str(amount_entry.get("amount", "0"))
                currency = amount_entry.get("currency", "")
                price = {"currency": currency, "amount": amount_value.replace(",", "")}
            else:
                price = {"currency": "", "amount": ""}
            
            # Get expiry date
            expiry_date = self._extract_voucher_expiry_date(doc_group)
            
            # Extract voucher ID (remove first 3 characters if present)
            voucher_id = voucher_no[3:] if len(voucher_no) > 3 else voucher_no
            
            return {"id": voucher_id, "voucherNo": voucher_id, "price": price, "expiryDate": expiry_date}
        
        except Exception as e:
            logger.error(f"[_extract_single_voucher] Error: {e}")
            return None
    
    def _extract_voucher_expiry_date(self, doc_group: dict) -> str:
        """
        Extract expiry date from document group.
        
        Args:
            doc_group: Document group dictionary
        
        Returns:
            Formatted expiry date string
        """
        try:
            doc_details_group = doc_group.get("docDetailsGroup", [])
            
            # Handle both list and single object
            if isinstance(doc_details_group, list):
                for doc in doc_details_group:
                    expiry = self._get_expiry_from_coupon(doc.get("couponGroup", {}))
                    if expiry:
                        return expiry
            else:
                expiry = self._get_expiry_from_coupon(doc_details_group.get("couponGroup", {}))
                if expiry:
                    return expiry
            
            return "Expiry date is unavailable"
        
        except Exception as e:
            logger.error(f"[_extract_voucher_expiry_date] Error: {e}")
            return "Expiry date is unavailable"
    
    def _get_expiry_from_coupon(self, coupon_group) -> str:
        """Get expiry date from coupon group."""
        try:
            if isinstance(coupon_group, list):
                coupon_group = coupon_group[0] if coupon_group else {}
            
            validity_dates = coupon_group.get("validityDates", {})
            if validity_dates:
                date_details = validity_dates.get("dateAndTimeDetails", [])
                if not isinstance(date_details, list):
                    date_details = [date_details]
                
                expiry_detail = next((d for d in date_details if d.get("qualifier") == "A"), None)
                if expiry_detail and "date" in expiry_detail:
                    return self._format_voucher_expiry_date(expiry_detail["date"])
            
            return None
        except:
            return None
    
    def _format_voucher_expiry_date(self, date_str: str) -> str:
        """Format expiry date from DDMMYY to readable format."""
        try:
            if len(date_str) != 6:
                return "Expiry date is unavailable"
            
            day = date_str[0:2]
            month = date_str[2:4]
            year = f"20{date_str[4:6]}"
            
            month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            month_idx = int(month) - 1
            
            if 0 <= month_idx < 12:
                return f"{day} {month_names[month_idx]}, {year}"
            else:
                return "Expiry date is unavailable"
        except:
            return "Expiry date is unavailable"
    
    def _filter_and_sort_emd_vouchers(self, vouchers: list) -> list:
        """Filter expired vouchers and sort by expiry date."""
        
        try:
            current_date = datetime.now()
            valid_vouchers = []
            
            for voucher in vouchers:
                expiry_str = voucher.get("expiryDate", "")
                if expiry_str == "Expiry date is unavailable":
                    valid_vouchers.append(voucher)
                    continue
                
                try:
                    expiry_date = datetime.strptime(expiry_str, "%d %b, %Y")
                    if expiry_date >= current_date:
                        valid_vouchers.append(voucher)
                except:
                    valid_vouchers.append(voucher)
            
            # Sort by expiry date
            def sort_key(v):
                expiry_str = v.get("expiryDate", "")
                if expiry_str == "Expiry date is unavailable":
                    return datetime.max
                try:
                    return datetime.strptime(expiry_str, "%d %b, %Y")
                except:
                    return datetime.max
            
            valid_vouchers.sort(key=sort_key)
            
            return valid_vouchers
        except:
            return vouchers
    
    # ==========================================================================
    # REFUND CARD WIDGETS
    # Used by: refund tools
    # ==========================================================================
    
    def refund_payment_options_card_widget(self, lang: str, ticket_numbers: list) -> dict:
        """Build card widget for refund payment options form.
        
        Used by:
            - refund_payment_options tool
        
        Args:
            lang: Language (english/arabic)
            ticket_numbers: List of ticket numbers
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Refund method options:",
                "sadaAndMadaLabel": "Paid by cash, SADAD or MADA",
                "sadaAndMadaAndCreditCardLabel": "Paid by cash, SADAD or MADA and reissued by credit card",
                "creditCardLabel": "Paid by credit card (VISA, Mastercard or American Express)",
                "refundDetailsForm": {
                    "title": "Refund request",
                    "ibanNumberField": {"label": "IBAN Number", "placeholder": "Enter your IBAN"},
                    "bankNameField": {"label": "Bank Name", "placeholder": "Enter your Bank name"},
                    "accountHolderNameField": {
                        "label": "Account Holder Name",
                        "placeholder": "Enter the account holder's name",
                    },
                    "selectedTicketsField": {
                        "label": "Select Tickets",
                        "placeholder": "Tickets to Refund",
                        "ticketNumbers": ticket_numbers,
                    },
                    "idNumberField": {"label": "ID Number", "placeholder": "Enter your ID number"},
                    "securityCodeField": {"label": "Security Code", "placeholder": "Enter security code"},
                    "contactNumberField": {"label": "Contact Number", "placeholder": "Enter your contact number"},
                },
                "sadaAndMadaFormSubmitActionPrompt": "Paid by cash, SADAD or MADA.\nIBAN Number: {{ibanNumber}},\nAccount Holder's Name: {{accountHolderName}},\nTickets to Refund: {{tickets}}\nID Number: {{idNumber}},\nSecurity Code: {{securityCode}},\nContact Number: {{contactNumber}}",
                "sadaAndMadaAndCreditCardFormSubmitActionPrompt": "Paid by cash, SADAD or MADA and reissued by credit card.\nBank Name: {{bankName}},\nIBAN Number: {{ibanNumber}},\nAccount Holder's Name: {{accountHolderName}},\nTickets to Refund: {{tickets}}\nID Number: {{idNumber}},\nSecurity Code: {{securityCode}}",
                "creditCardFormSubmitActionPrompt": "Paid by credit card.\nTickets to Refund: {{tickets}}\nID Number: {{idNumber}},\nSecurity Code: {{securityCode}},\nContact Number: {{contactNumber}}",
                "cancelRefundFormLabel": "Cancel",
                "submitRefundFormActionLabel": "Submit",
            },
            "arabic": {
                "topHelperText": "خيارات طريقة الاسترداد:",
                "sadaAndMadaLabel": "مدفوع نقدًا، سداد أو مدى",
                "sadaAndMadaAndCreditCardLabel": "مدفوع نقدًا، سداد أو مدى وأعيد إصداره ببطاقة ائتمان",
                "creditCardLabel": "مدفوع ببطاقة ائتمان (فيزا، ماستركارد أو أمريكان إكسبريس)",
                "refundDetailsForm": {
                    "title": "طلب استرداد",
                    "ibanNumberField": {"label": "رقم الآيبان", "placeholder": "أدخل رقم الآيبان الخاص بك"},
                    "bankNameField": {"label": "اسم البنك", "placeholder": "أدخل اسم البنك"},
                    "accountHolderNameField": {"label": "اسم صاحب الحساب", "placeholder": "أدخل اسم صاحب الحساب"},
                    "selectedTicketsField": {
                        "label": "حدد التذاكر",
                        "placeholder": "التذاكر المطلوب استردادها",
                        "ticketNumbers": ticket_numbers,
                    },
                    "idNumberField": {"label": "رقم الهوية", "placeholder": "أدخل رقم الهوية الخاص بك"},
                    "securityCodeField": {"label": "رمز الأمان", "placeholder": "أدخل رمز الأمان"},
                    "contactNumberField": {"label": "رقم الاتصال", "placeholder": "أدخل رقم الاتصال الخاص بك"},
                },
                "sadaAndMadaFormSubmitActionPrompt": "مدفوع نقدًا، سداد أو مدى.\nرقم الآيبان: {{ibanNumber}},\nاسم صاحب الحساب: {{accountHolderName}},\nالتذاكر المطلوب استردادها: {{tickets}}\nرقم الهوية: {{idNumber}},\nرمز الأمان: {{securityCode}},\nرقم الاتصال: {{contactNumber}}",
                "sadaAndMadaAndCreditCardFormSubmitActionPrompt": "مدفوع نقدًا، سداد أو مدى وأعيد إصداره ببطاقة ائتمان.\nاسم البنك: {{bankName}},\nرقم الآيبان: {{ibanNumber}},\nاسم صاحب الحساب: {{accountHolderName}},\nالتذاكر المطلوب استردادها: {{tickets}}\nرقم الهوية: {{idNumber}},\nرمز الأمان: {{securityCode}}",
                "creditCardFormSubmitActionPrompt": "مدفوع ببطاقة ائتمان.\nالتذاكر المطلوب استردادها: {{tickets}}\nرقم الهوية: {{idNumber}},\nرمز الأمان: {{securityCode}},\nرقم الاتصال: {{contactNumber}}",
                "cancelRefundFormLabel": "إلغاء",
                "submitRefundFormActionLabel": "إرسال",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "refund_details_form",
            "labels": labels[lang.lower()],
            "payload": {
                "menuOptions": [
                    {"label": "sadaAndMadaLabel", "value": "sadaAndMada"},
                    {"label": "sadaAndMadaAndCreditCardLabel", "value": "sadaAndMadaAndCreditCard"},
                    {"label": "creditCardLabel", "value": "creditCard"},
                ],
                "bookedTickets": {},
            },
            "actions": [
                {
                    "id": "cancelRefundForm",
                    "type": "custom",
                    "label": "cancelRefundFormLabel",
                    "blob": "",
                    "variant": "secondary",
                },
                {
                    "id": "submitRefundForm",
                    "type": "custom",
                    "label": "submitRefundFormActionLabel",
                    "blob": "",
                    "variant": "primary",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    def refund_selection_card_widget(self, lang: str) -> dict:
        """Build card widget for refund selection (request new refund or check status).
        
        Used by:
            - refund_selection tool
        
        Args:
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Now choose an option below:👇🏻",
                "bottomHelperText": "",
                "requestNewRefundActionLabel": "Request a new refund",
                "checkRefundStatusActionLabel": "Check my refund status",
                "requestNewRefundActionPrompt": "I want to request new refund",
                "checkRefundStatusActionPrompt": "I want to check refund status",
            },
            "arabic": {
                "topHelperText": "الآن اختر خيارًا أدناه:👇🏻",
                "bottomHelperText": "",
                "requestNewRefundActionLabel": "طلب استرداد جديد",
                "checkRefundStatusActionLabel": "التحقق من حالة الاسترداد",
                "requestNewRefundActionPrompt": "أريد طلب استرداد جديد",
                "checkRefundStatusActionPrompt": "أريد التحقق من حالة الاسترداد",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "refund_actions",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "requestNewRefund",
                    "type": "prompt",
                    "label": "requestNewRefundActionLabel",
                    "prompt": "requestNewRefundActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "checkRefundStatus",
                    "type": "prompt",
                    "label": "checkRefundStatusActionLabel",
                    "prompt": "checkRefundStatusActionPrompt",
                    "variant": "primary",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    def refund_request_single_booking_card_widget(self, selected_booking: dict, lang: str) -> dict:
        """
        Builds a card widget for a single selected booking for refund request.
        
        Args:
            selected_booking: Selected booking data
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            journey = self._build_journey_from_booking(selected_booking)
            
            labels = {
                "english": {
                    "topHelperText": "I found your booking based on your booking reference number and last name",
                    "bottomHelperText": "",
                    "requestRefundActionLabel": "Request a refund",
                    "requestRefundPrompt": "Request a refund for the booking with PNR {{pnr}} and last name {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت حجزك بناءً على رقم مرجع الحجز واسم العائلة الخاص بك.",
                    "bottomHelperText": "",
                    "requestRefundActionLabel": "طلب استرداد",
                    "requestRefundPrompt": "طلب استرداد للحجز برقم الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            actions = [
                {
                    "id": "requestRefund",
                    "type": "prompt",
                    "label": "requestRefundActionLabel",
                    "prompt": "requestRefundPrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": [journey]},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building refund request single booking card: {e}")
            return {}

    def refund_request_multiple_bookings_card_widget(self, bookings_list: list, lang: str) -> dict:
        """
        Builds a card widget for multiple bookings for refund request.
        
        Args:
            bookings_list: List of booking JSON strings or dicts
            lang: Language (English/Arabic)
        
        Returns:
            dict: Card widget JSON
        """
        try:
            journeys = []
            for booking_item in bookings_list:
                # Handle both string and dict formats
                if isinstance(booking_item, str):
                    booking = json.loads(booking_item)
                else:
                    booking = booking_item
                
                # Try to build journey from booking
                try:
                    journey = self._build_journey_from_booking(booking)
                    if journey:
                        journeys.append(journey)
                except Exception as e:
                    logger.warning(f"[CardWidgetsService] Could not build journey from booking: {e}")
                    continue
            
            # Sort journeys by departure date
            try:
                from datetime import datetime

                journeys.sort(
                    key=lambda j: datetime.strptime(
                        f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}",
                        "%b %d, %Y %H:%M",
                    )
                    if j.get("flights")
                    else datetime.min
                )
            except Exception as e:
                logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
            
            labels = {
                "english": {
                    "topHelperText": "I found multiple bookings on your account. Which booking would you like to request a refund for?",
                    "bottomHelperText": "",
                    "requestRefundActionLabel": "Request a refund",
                    "requestRefundPrompt": "Request a refund for the booking with PNR {{pnr}} and last name {{lastName}}",
                },
                "arabic": {
                    "topHelperText": "لقد وجدت عدة حجوزات في حسابك. أي حجز ترغب في طلب استرداد له؟",
                    "bottomHelperText": "",
                    "requestRefundActionLabel": "طلب استرداد",
                    "requestRefundPrompt": "طلب استرداد للحجز برقم الحجز {{pnr}} واسم العائلة {{lastName}}",
                },
            }
            
            actions = [
                {
                    "id": "requestRefund",
                    "type": "prompt",
                    "label": "requestRefundActionLabel",
                    "prompt": "requestRefundPrompt",
                    "variant": "primary",
                }
            ]
            
            card_widget = {
                "template": "custom_card",
                "type": "change_seat_flight_list",
                "labels": labels[lang.lower()],
                "payload": {"journeys": journeys},
                "actions": actions,
                "config": {"language": self._get_language_code(lang), "vertical": "airline", "customer": "saudia"},
            }
            return card_widget
        except Exception as e:
            logger.error(f"[CardWidgetsService] Error building refund request multiple bookings card: {e}")
            return {}
    
    def refund_action_options_card_widget(self, lang: str) -> dict:
        """Build card widget for refund action options.
        
        Used by:
            - refund_request_select_a_flight tool
        
        Args:
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "cancelNowHelperText": "Click below to cancel your trip.👇\nWe might need you to verify your identity to complete the cancellation.",
                "requestRefundHelperText": "If you encounter any issues with receiving your refund or haven't received it yet, please fill out the refund form.",
                "requestRefundActionLabel": "Request a refund",
                "cancelNowActionLabel": "Cancel now",
                "requestRefundActionPrompt": "Please select a refund payment method",
            },
            "arabic": {
                "cancelNowHelperText": "انقر أدناه لإلغاء رحلتك.👇\n\nقد نحتاج إلى التحقق من هويتك لإتمام الإلغاء.",
                "requestRefundHelperText": "إذا واجهت أي مشاكل في استلام المبلغ المسترد أو لم تستلمه بعد، يرجى ملء نموذج الاسترداد.",
                "requestRefundActionLabel": "طلب استرداد",
                "cancelNowActionLabel": "إلغاء الآن",
                "requestRefundActionPrompt": "يرجى اختيار طريقة الدفع للاسترداد",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "refund_action_options",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "requestRefund",
                    "type": "prompt",
                    "label": "requestRefundActionLabel",
                    "prompt": "requestRefundActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "cancelNow",
                    "type": "redirect",
                    "redirectUrl": "https://uat.dcloud.saudia.com/en-SA/managemybooking",
                    "label": "cancelNowActionLabel",
                    "variant": "primary",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # TERMS AND CONDITIONS CARD WIDGET
    # Used by: terms_and_conditions_check_in tool
    # ==========================================================================
    
    def terms_and_conditions_checkin_card_widget(self, lang: str) -> dict:
        """Build card widget for pre-check-in agreement with terms and conditions.
        
        Used by:
            - terms_and_conditions_check_in tool
        
        Args:
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Awesome! Just a quick reminder to double check that you're not carrying any item from the list of prohibited items provided below.\n\nYour safety is our top priority.",
                "card": {"title": "Pre check-in agreements", "subTitle": "Please Confirm the below to check-in online"},
                "sections": {
                    "regulations": [
                        {
                            "title": "Covid Regulations",
                            "body": "Due to Covid-19 global impact, I have checked the travel requirements of the countries I am traveling to before departing.",
                        },
                        {
                            "title": "Security Regulations",
                            "body": "I understand all airlines are required by new security laws in several countries to give security, customs & immigration authorities access to passenger data.",
                        },
                        {
                            "title": "Travel Regulations",
                            "body": "I agree that I am required to arrive at the airport with the appropriate travel documents for their destination. I have all of the have all the necessary travel documents needed for this itinerary.",
                        },
                        {
                            "title": "Baggage restrictions for carry-ons",
                            "body": "I don't have any prohibited items in my baggage. I confirm that I have packed the bags myself and no one has put anything in my baggage without my knowledge.",
                        },
                    ],
                    "allowedCabinItems": {
                        "title": "Allowed Items in cabin bags only",
                        "items": [
                            {"label": "Lighters and matches", "icon": "lighterIcon"},
                            {"label": "Electronic devices", "icon": "electronicDeviceIcon"},
                            {"label": "Spare batteries", "icon": "spareBatteriesIcon"},
                            {"label": "Power bank", "icon": "powerBankIcon"},
                            {"label": "E-cigarettes", "icon": "eCigaretteIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "allowedCheckedItems": {
                        "title": "Allowed Items in checked bags only",
                        "items": [
                            {"label": "Aerosol", "icon": "aerosolIcon"},
                            {"label": "Dry Ice", "icon": "dryIceIcon"},
                            {"label": "Firearms & ammunition", "icon": "firearmIcon"},
                            {"label": "Camp stove", "icon": "campStoveIcon"},
                            {"label": "Gasoline powered equipment", "icon": "gasolineEquipmentIcon"},
                            {"label": "Scuba tank", "icon": "scubaTankIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "prohibitedCheckedItems": {
                        "title": "Prohibited items in checked bags",
                        "subTitle": "This items are permissible for carry-ons",
                        "items": [
                            {"label": "Lighters and matches", "icon": "lighterBannedIcon"},
                            {"label": "Electronic devices", "icon": "electronicDeviceBannedIcon"},
                            {"label": "Spare Batteries", "icon": "spareBatteriesBannedIcon"},
                            {"label": "Power bank", "icon": "powerBankBannedIcon"},
                            {"label": "E-cigarettes", "icon": "eCigaretteBannedIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "completelyProhibitedItems": {
                        "title": "Prohibited items in checked bags and cabin bags",
                        "items": [
                            {"label": "Radioactive Products", "icon": "radioactiveIcon"},
                            {"label": "Biohazard materials", "icon": "biohazardIcon"},
                            {"label": "Flamable Liquids", "icon": "flamableLiquidIcon"},
                            {"label": "Corrosive chemicals & cleaners", "icon": "corrosiveLiquidIcon"},
                            {"label": "Propane", "icon": "propaneIcon"},
                            {"label": "Lithium Batteries", "icon": "lithiumBatteryIcon"},
                            {"label": "Fireworks", "icon": "fireworksIcon"},
                        ],
                        "condition": "*Please contact an Airline agent for instruction",
                    },
                    "footer": {
                        "disclaimer": "This is not the complete list, as it includes those materials that are inconsistent with the regulations or represent a threat to others, which may make it a crime to take them during the travel stages. We hope that in the case that you are not sure of the accompanying materials, speak to one of the staff at the check-in counter.",
                        "readMoreTextLabel": "Read more on",
                        "readMoreLinkLabel": "Baggage restrictions",
                    },
                },
                "agreeActionLabel": "Agree",
                "disagreeActionLabel": "Disagree",
                "disagreeActionPrompt": "Disagree to pre flight check in agreement",
                "agreeActionPrompt": "Agree to pre flight check in agreement",
            },
            "arabic": {
                "topHelperText": "رائع! فقط تذكير سريع للتحقق مرة أخرى من أنك لا تحمل أي من العناصر الموجودة في قائمة المواد المحظورة الموضحة أدناه.\n\nسلامتك هي أولويتنا القصوى.",
                "card": {"title": "Pre check-in agreements", "subTitle": "Please Confirm the below to check-in online"},
                "sections": {
                    "regulations": [
                        {
                            "title": "Covid Regulations",
                            "body": "Due to Covid-19 global impact, I have checked the travel requirements of the countries I am traveling to before departing.",
                        },
                        {
                            "title": "Security Regulations",
                            "body": "I understand all airlines are required by new security laws in several countries to give security, customs & immigration authorities access to passenger data.",
                        },
                        {
                            "title": "Travel Regulations",
                            "body": "I agree that I am required to arrive at the airport with the appropriate travel documents for their destination. I have all of the have all the necessary travel documents needed for this itinerary.",
                        },
                        {
                            "title": "Baggage restrictions for carry-ons",
                            "body": "I don't have any prohibited items in my baggage. I confirm that I have packed the bags myself and no one has put anything in my baggage without my knowledge.",
                        },
                    ],
                    "allowedCabinItems": {
                        "title": "Allowed Items in cabin bags only",
                        "items": [
                            {"label": "Lighters and matches", "icon": "lighterIcon"},
                            {"label": "Electronic devices", "icon": "electronicDeviceIcon"},
                            {"label": "Spare batteries", "icon": "spareBatteriesIcon"},
                            {"label": "Power bank", "icon": "powerBankIcon"},
                            {"label": "E-cigarettes", "icon": "eCigaretteIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "allowedCheckedItems": {
                        "title": "Allowed Items in checked bags only",
                        "items": [
                            {"label": "Aerosol", "icon": "aerosolIcon"},
                            {"label": "Dry Ice", "icon": "dryIceIcon"},
                            {"label": "Firearms & ammunition", "icon": "firearmIcon"},
                            {"label": "Camp stove", "icon": "campStoveIcon"},
                            {"label": "Gasoline powered equipment", "icon": "gasolineEquipmentIcon"},
                            {"label": "Scuba tank", "icon": "scubaTankIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "prohibitedCheckedItems": {
                        "title": "Prohibited items in checked bags",
                        "subTitle": "This items are permissible for carry-ons",
                        "items": [
                            {"label": "Lighters and matches", "icon": "lighterBannedIcon"},
                            {"label": "Electronic devices", "icon": "electronicDeviceBannedIcon"},
                            {"label": "Spare Batteries", "icon": "spareBatteriesBannedIcon"},
                            {"label": "Power bank", "icon": "powerBankBannedIcon"},
                            {"label": "E-cigarettes", "icon": "eCigaretteBannedIcon"},
                        ],
                        "condition": "*Lithium battery should not exceed 100-160wh (2x maximum)",
                    },
                    "completelyProhibitedItems": {
                        "title": "Prohibited items in checked bags and cabin bags",
                        "items": [
                            {"label": "Radioactive Products", "icon": "radioactiveIcon"},
                            {"label": "Biohazard materials", "icon": "biohazardIcon"},
                            {"label": "Flamable Liquids", "icon": "flamableLiquidIcon"},
                            {"label": "Corrosive chemicals & cleaners", "icon": "corrosiveLiquidIcon"},
                            {"label": "Propane", "icon": "propaneIcon"},
                            {"label": "Lithium Batteries", "icon": "lithiumBatteryIcon"},
                            {"label": "Fireworks", "icon": "fireworksIcon"},
                        ],
                        "condition": "*Please contact an Airline agent for instruction",
                    },
                    "footer": {
                        "disclaimer": "This is not the complete list, as it includes those materials that are inconsistent with the regulations or represent a threat to others, which may make it a crime to take them during the travel stages. We hope that in the case that you are not sure of the accompanying materials, speak to one of the staff at the check-in counter.",
                        "readMoreTextLabel": "Read more on",
                        "readMoreLinkLabel": "Baggage restrictions",
                    },
                },
                "agreeActionLabel": "موافق",
                "disagreeActionLabel": "لا موافق",
                "disagreeActionPrompt": "لا موافق على اتفاقية تسجيل الوصول قبل الرحلة",
                "agreeActionPrompt": "موافق على اتفاقية تسجيل الوصول قبل الرحلة",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "pre_checkin_agreement",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "agree",
                    "type": "prompt",
                    "label": "agreeActionLabel",
                    "prompt": "agreeActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "disagree",
                    "type": "prompt",
                    "label": "disagreeActionLabel",
                    "prompt": "disagreeActionPrompt",
                    "variant": "secondary",
                },
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }
        
        return card_widget
    
    # ==========================================================================
    # CHANGE FLIGHT - BOOKING LIST CARD
    # Used by: select_booking_for_change_flight
    # ==========================================================================
    
    def change_flight_booking_list_card_widget(self, current_bookings_list: list, lastname: str, lang: str) -> dict:
        """Build card widget for change flight booking list.
        
        Used by:
            - select_booking_for_change_flight tool
        
        Args:
            current_bookings_list: List of booking JSON strings
            lastname: Last name for booking selection
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "I found multiple bookings on your account. Which flight would you like to change?",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"change flight booking for pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "لقد وجدت عدة حجوزات على حسابك. أي رحلة ترغب في تغييرها؟",
                "bottomHelperText": "",
                "selectFlightActionLabel": "اختر الرحلة",
                "selectFlightActionPrompt": f"تغيير حجز الرحلة للرقم المرجعي {{{{pnr}}}} واسم العائلة {lastname}",
            },
        }
        
        # Parse bookings and build journeys
        journeys = []
        
        for booking_str in current_bookings_list:
            try:
                booking = json.loads(booking_str)
                
                # Build journey from booking data
                journey = self._build_journey_from_booking(booking)
                journeys.append(journey)
            except Exception as e:
                self.logger.error(f"[change_flight_booking_list_card_widget] Error parsing booking: {e}")
                continue
        # Sort journeys by departure date (handle empty flights list)
        try:
            journeys.sort(
                key=lambda j: datetime.strptime(
                    f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}", "%b %d, %Y %H:%M"
                )
                if j.get("flights")
                else datetime.min
            )
        except Exception as e:
            self.logger.warning(f"[change_flight_booking_list_card_widget] Could not sort journeys: {e}")
        
        card_widget = {
            "template": "custom_card",
            "type": "flight_booking_list",
            "labels": labels[lang.lower()],
            "payload": {"journeys": journeys},
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "redirectUrl": "url_to_redirect",
                    "blob": "",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget
    
    # ==========================================================================
    # CHANGE FLIGHT - SINGLE BOOKING CARD
    # Used by: select_booking_for_change_flight
    # ==========================================================================
    
    def change_flight_single_booking_card_widget(self, selected_booking: dict, lastname: str, lang: str) -> dict:
        """Build card widget for single selected booking for change flight.
        
        Used by:
            - select_booking_for_change_flight tool
        
        Args:
            selected_booking: Selected booking dictionary
            lastname: Last name for booking selection
            lang: Language (english/arabic)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "I found your booking based on your reference number",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"change flight booking for pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "لقد وجدت حجوزات متعددة على حسابك. أي رحلة ترغب في إلغائها؟",
                "bottomHelperText": "",
                "selectFlightActionLabel": "اختر الرحلة",
                "selectFlightActionPrompt": f"تغيير حجز الرحلة للرقم المرجعي {{{{pnr}}}} واسم العائلة {lastname}",
            },
        }
        
        # Build journey from selected booking
        journey = self._build_journey_from_booking(selected_booking)
        
        card_widget = {
            "template": "custom_card",
            "type": "ticket_lookup_result",
            "labels": labels[lang.lower()],
            "payload": {"journeys": [journey]},
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget
    
    def _build_journey_from_booking(self, booking: dict) -> dict:
        """Helper to build journey object from booking data."""
        try:
            data_dict = booking.get("dictionaries", {})
            booking_data = booking.get("data", booking)

            # Get bounds from air section (handles both structures)
            air_data = booking_data.get("air", {})
            bounds = air_data.get("bounds", []) if air_data else booking_data.get("bounds", [])
            
            # Determine trip type
            trip_type = "One-way"
            if len(bounds) == 2:
                first_bound = bounds[0]
                second_bound = bounds[1]
                if first_bound.get("originLocationCode") == second_bound.get(
                    "destinationLocationCode"
                ) and first_bound.get("destinationLocationCode") == second_bound.get("originLocationCode"):
                    trip_type = "Round"
            
            # Build journey
            journey = {"pnr": booking_data.get("id", ""), "trip_type": trip_type, "passengers": []}
            
            # Add passengers
            travelers = booking_data.get("travelers", [])
            for traveler in travelers:
                names = traveler.get("names", [{}])[0] if traveler.get("names") else {}
                journey["passengers"].append(
                    {
                    "title": names.get("title", ""),
                    "firstName": names.get("firstName", ""),
                        "lastName": names.get("lastName", ""),
                    }
                )
            
            # Add flights
            flights = []
            booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
            
            for bound in bounds:
                flight_dict = data_dict.get("flight", {})
                location_dict = data_dict.get("location", {})
                
                first_flight_id = bound.get("flights", [{}])[0].get("id", "")
                last_flight_id = bound.get("flights", [])[-1].get("id", "") if bound.get("flights") else ""
                
                if first_flight_id in flight_dict and last_flight_id in flight_dict:
                    dep_data = flight_dict[first_flight_id].get("departure", {})
                    arr_data = flight_dict[last_flight_id].get("arrival", {})
                    
                    # Parse dates
                    dep_dt = datetime.fromisoformat(dep_data.get("dateTime", "").replace("Z", "+00:00"))
                    arr_dt = datetime.fromisoformat(arr_data.get("dateTime", "").replace("Z", "+00:00"))
                    
                    flight = {
                        "departure": {
                            "city": location_dict.get(bound.get("originLocationCode", ""), {})
                            .get("cityName", "")
                            .upper(),
                            "code": bound.get("originLocationCode", ""),
                            "date": dep_dt.strftime("%b %d, %Y"),
                            "time": dep_dt.strftime("%H:%M"),
                        },
                        "arrival": {
                            "city": location_dict.get(bound.get("destinationLocationCode", ""), {})
                            .get("cityName", "")
                            .upper(),
                            "code": bound.get("destinationLocationCode", ""),
                            "date": arr_dt.strftime("%b %d, %Y"),
                            "time": arr_dt.strftime("%H:%M"),
                        },
                        "segmentInfo": {
                            "duration": self._convert_minutes_to_time(bound.get("duration", 0)),
                            "type": self._get_layover_type(len(bound.get("flights", []))),
                            "flightNumber": ", ".join(
                                [
                                f"{flight_dict[f['id']].get('marketingAirlineCode', '')}{flight_dict[f['id']].get('marketingFlightNumber', '')}"
                                for f in bound.get("flights", [])
                                if f.get("id") in flight_dict
                                ]
                            ),
                            "bookingClass": self._get_travel_class(
                                bound.get("flights", [{}])[0].get("bookingClass", ""), booking_class_map
                            ),
                        },
                    }
                    
                    flights.append(flight)
            
            journey["flights"] = flights
            return journey
            
        except Exception as e:
            self.logger.error(f"[_build_journey_from_booking] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {}
    
    def _convert_minutes_to_time(self, total_minutes: int) -> str:
        """Convert minutes to hour/minute string."""
        total_duration = total_minutes // 60
        hours = total_duration // 60
        minutes = total_duration % 60
        return f"{hours}hr {minutes}m"
    
    def _get_layover_type(self, num_segments: int) -> str:
        """Get layover type based on number of segments."""
        if num_segments == 1:
            return "Non-stop"
        elif num_segments == 2:
            return "1 Stop"
        else:
            return f"{num_segments - 1} Stops"
    
    def _get_travel_class(self, booking_class: str, booking_class_map: dict) -> str:
        """Get travel class from booking class code."""
        for key, value in booking_class_map.items():
            if booking_class in key:
                return value
        return "Unknown"
    
    def _get_language_code(self, lang: str) -> str:
        """Convert language string to language code.

        Args:
            lang: Language string (English or Arabic)

        Returns:
            Language code (en-US or ar-SA)
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        return language_map.get(lang.lower(), "en-US")
    
    # ==========================================================================
    # CHANGE FLIGHT - FLIGHT OPTIONS CARD
    # Used by: search_alternative_flights_for_change_flight
    # ==========================================================================
    
    def change_flight_options_card_widget(
        self, flight_options: list, lang: str, airlines_data: list, redirection_base_url: str, channel: str
    ) -> dict:
        """Build card widget for change flight options.
        
        Used by:
            - search_alternative_flights_for_change_flight tool
        
        Args:
            flight_options: List of flight option dictionaries
            lang: Language (english/arabic)
            airlines_data: Airlines data from API
            redirection_base_url: Base URL for airline logos
            channel: Channel (web/mobile)
        
        Returns:
            Card widget dictionary (as JSON string)
        """
        language = {"english": "en-US", "arabic": "ar-SA"}
        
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
        
        # Helper function to get airline logo
        def get_airline_logo(airline_key: str) -> str:
            if not airlines_data:
                return ""
            
            for airline in airlines_data:
                if airline.get("airlineKey", "").upper() == airline_key.upper():
                    if channel == "mobile":
                        return redirection_base_url + airline.get("airlineLogoMobile", {}).get("src", "")
                    else:
                        return redirection_base_url + airline.get("airlineLogo", {}).get("src", "")
            return ""
        
        # Build journeys for card widget
        journeys = []
        
        for flight_option in flight_options:
            segments = flight_option.get("segments", [])
            
            if not segments:
                continue
            
            journey = {
                "id": flight_option.get("id"),
                "flights": [
                    {
                        "departure": {
                            "city": segments[0].get("departureCityName", "").capitalize(),
                            "code": segments[0].get("departureCityCode", ""),
                            "date": segments[0].get("departureDate", ""),
                            "time": segments[0].get("departureTime", ""),
                        },
                        "arrival": {
                            "city": segments[-1].get("arrivalCityName", "").capitalize(),
                            "code": segments[-1].get("arrivalCityCode", ""),
                            "date": segments[-1].get("arrivalDate", ""),
                            "time": segments[-1].get("arrivalTime", ""),
                        },
                        "segmentInfo": {
                            "duration": flight_option.get("duration", ""),
                            "type": self._get_layover_type(len(segments)),
                            "airline": [
                                {
                                    segment.get("carrierName", "").capitalize(): get_airline_logo(
                                        segment.get("carrierCode", "")
                                    )
                                }
                                for segment in segments
                            ],
                            "flightNumber": ", ".join([s.get("flightNumber", "") for s in segments]),
                            "cabin": flight_option.get("travelClass", ""),
                        },
                        "priceDetails": flight_option.get("priceDetails", {}),
                    }
                ],
            }
            
            journeys.append(journey)
        
        card_widget = {
            "template": "custom_card",
            "type": "flight_listing",
            "labels": labels[lang.lower()],
            "payload": {"journeys": journeys},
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
            "config": {"language": language[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return {"card_widget": card_widget, "flights": journeys}

    def update_contact_info_single_booking_card_widget(self, booking: dict, lang: str, lastname: str) -> str:
        """Generate card widget for single booking - update contact info.
        
        Args:
            booking: Booking object with dictionaries, bounds, travelers, etc.
            lang: Language (English/Arabic)
            lastname: Last name
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Got it! Here are the upcoming flights I found associated with your account👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"select flight with pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "لقد فهمت! ها هي الرحلات القادمة التي وجدتها مرتبطة بحسابك👇",
                "bottomHelperText": "",
                "selectFlightActionLabel": "اختر الرحلة",
                "selectFlightActionPrompt": f"اختر الرحلة برقم الحجز {{{{pnr}}}} واسم العائلة {lastname}",
            },
        }
        
        # Get timezone from sys
        timezone = booking.get("timezone", "Asia/Riyadh")
        
        # Build flight information
        pnr = booking.get("id", "")
        dictionaries = booking.get("dictionaries", {})
        bounds = booking.get("bounds", [])
        
        booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        
        flights = []
        if bounds:
            bound = bounds[0]  # First bound
            flight_list = bound.get("flights", [])
            booking_type_map = {1: "Non stop", 2: "1 stop", 3: "2 stop", 4: "3 stop", 5: "4 stop"}
            booking_type = booking_type_map.get(len(flight_list), "Unknown")
            
            for flight_obj in flight_list:
                flight_id = str(flight_obj.get("id", ""))
                flight_dict = dictionaries.get("flight", {}).get(flight_id, {})
                
                departure_code = flight_dict.get("departure", {}).get("locationCode", "")
                arrival_code = flight_dict.get("arrival", {}).get("locationCode", "")
                departure_dt = flight_dict.get("departure", {}).get("dateTime", "")
                arrival_dt = flight_dict.get("arrival", {}).get("dateTime", "")
                
                departure_location = dictionaries.get("location", {}).get(departure_code, {})
                arrival_location = dictionaries.get("location", {}).get(arrival_code, {})
                
                flight_data = {
                    "departure": {
                        "city": departure_location.get("cityName", ""),
                        "code": departure_code,
                        "airportName": departure_location.get("airportName", ""),
                        "date": self._format_date_for_timezone(departure_dt, timezone),
                        "time": self._format_time_for_timezone(departure_dt, timezone),
                    },
                    "arrival": {
                        "city": arrival_location.get("cityName", ""),
                        "code": arrival_code,
                        "airportName": arrival_location.get("airportName", ""),
                        "date": self._format_date_for_timezone(arrival_dt, timezone),
                        "time": self._format_time_for_timezone(arrival_dt, timezone),
                    },
                    "segmentInfo": {
                        "duration": self._convert_seconds_to_hours_minutes(int(bound.get("duration", 0))),
                        "bookingClass": self._get_travel_class(flight_obj.get("bookingClass", ""), booking_class_map),
                        "flightNumber": f"{flight_dict.get('marketingAirlineCode', '')}{flight_dict.get('marketingFlightNumber', '')}",
                    },
                }
                flights.append(flight_data)
        
        # Build passengers
        passengers = []
        travelers = booking.get("travelers", [])
        for traveler in travelers:
            names = traveler.get("names", [])
            if names:
                passenger_data = {
                    "title": names[0].get("title", ""),
                    "firstName": names[0].get("firstName", ""),
                    "lastName": names[0].get("lastName", ""),
                }
                passengers.append(passenger_data)
        
        # Build card widget
        card_widget = {
            "template": "custom_card",
            "type": "e_ticket_flight_list",
            "labels": labels[lang.lower()],
            "payload": {
                "journeys": [
                    {
                        "pnr": pnr,
                        "travelType": "outbound",
                        "connectionType": booking_type,
                        "passengers": passengers,
                        "flights": flights,
                    }
                ]
            },
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def update_contact_info_multiple_bookings_card_widget(self, bookings_list: list, lang: str, lastname: str) -> str:
        """Generate card widget for multiple bookings - update contact info.
        
        Args:
            bookings_list: List of booking objects
            lang: Language (English/Arabic)
            lastname: Last name
        
        Returns:
            dict: Card widget JSON
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "I found multiple bookings on your account. Which flight would you like to update contact information for?",
                "bottomHelperText": "",
                "selectFlightActionLabel": "Select flight",
                "selectFlightActionPrompt": f"update contact information for pnr {{{{pnr}}}} and lastname {lastname}",
            },
            "arabic": {
                "topHelperText": "لقد وجدت حجوزات متعددة على حسابك. أي رحلة ترغب في تحديث معلومات الاتصال بها؟",
                "bottomHelperText": "",
                "selectFlightActionLabel": "حدد الرحلة",
                "selectFlightActionPrompt": f"تحديث معلومات الاتصال لرقم الحجز {{{{pnr}}}} والاسم الأخير {lastname}",
            },
        }

        booking_class_map = {"SXUVNTQLHKMBEY": "Guest", "IDCJZO": "Business", "PAFR": "First"}
        
        journeys = []
        
        # Filter bookings to only include ticketed ones (matching JavaScript logic)
        filtered_bookings = [
            booking for booking in bookings_list
            if booking.get("data") is not None 
            and booking.get("data", {}).get("orderEligibilities", {}).get("isTicketed") is True
        ]
        
        for booking in filtered_bookings:
            data_dict = booking.get("dictionaries", {})
            booking_data = booking.get("data", {})
            
            if not booking_data:
                continue
            
            journey = {"pnr": booking_data.get("id", "")}
            
            # Build passengers
            passengers = []
            travelers = booking_data.get("travelers", [])
            for traveler in travelers:
                names = traveler.get("names", [])
                if names:
                    passengers.append(
                        {
                        "title": names[0].get("title", ""),
                        "firstName": names[0].get("firstName", ""),
                            "lastName": names[0].get("lastName", ""),
                        }
                    )
            journey["passengers"] = passengers
            
            # Build flights
            flights = []
            air_bounds = booking_data.get("air", {}).get("bounds", [])
            
            for bound in air_bounds:
                origin_code = bound.get("originLocationCode", "")
                dest_code = bound.get("destinationLocationCode", "")
                bound_flights = bound.get("flights", [])
                
                if not bound_flights:
                    continue
                
                first_flight_id = bound_flights[0].get("id", "")
                last_flight_id = bound_flights[-1].get("id", "")
                
                first_flight_dict = data_dict.get("flight", {}).get(str(first_flight_id), {})
                last_flight_dict = data_dict.get("flight", {}).get(str(last_flight_id), {})
                
                departure_dt = first_flight_dict.get("departure", {}).get("dateTime", "")
                arrival_dt = last_flight_dict.get("arrival", {}).get("dateTime", "")
                
                origin_location = data_dict.get("location", {}).get(origin_code, {})
                dest_location = data_dict.get("location", {}).get(dest_code, {})
                
                origin_city = origin_location.get("cityName", "").title()
                dest_city = dest_location.get("cityName", "").title()
                
                # Calculate layover type
                num_segments = len(bound_flights)
                if num_segments == 1:
                    layover_type = "Non-stop"
                elif num_segments == 2:
                    layover_type = "1 Stop"
                else:
                    layover_type = f"{num_segments - 1} Stops"
                
                # Get flight numbers
                flight_numbers = []
                for bf in bound_flights:
                    bf_id = str(bf.get("id", ""))
                    bf_dict = data_dict.get("flight", {}).get(bf_id, {})
                    marketing_code = bf_dict.get("marketingAirlineCode", "")
                    marketing_number = bf_dict.get("marketingFlightNumber", "")
                    flight_numbers.append(f"{marketing_code}{marketing_number}")
                
                flight_data = {
                    "departure": {
                        "city": origin_city,
                        "code": origin_code,
                        "date": self._parse_date_str(departure_dt),
                        "time": self._parse_time_str(departure_dt),
                    },
                    "arrival": {
                        "city": dest_city,
                        "code": dest_code,
                        "date": self._parse_date_str(arrival_dt),
                        "time": self._parse_time_str(arrival_dt),
                    },
                    "segmentInfo": {
                        "duration": self._convert_minutes_to_time(bound.get("duration", 0)),
                        "type": layover_type,
                        "flightNumber": ", ".join(flight_numbers),
                        "bookingClass": self._get_travel_class(
                            bound_flights[0].get("bookingClass", ""), booking_class_map
                        ),
                    },
                }
                flights.append(flight_data)
            
            journey["flights"] = flights
            journeys.append(journey)
        
        # Sort journeys by earliest departure date
        try:
            journeys.sort(
                key=lambda j: datetime.strptime(
                    f"{j['flights'][0]['departure']['date']} {j['flights'][0]['departure']['time']}", "%b %d, %Y %H:%M"
                )
                if j.get("flights")
                else datetime.min
            )
        except Exception as e:
            self.logger.warning(f"[CardWidgetsService] Could not sort journeys: {e}")
        
        # Build card widget
        card_widget = {
            "template": "custom_card",
            "type": "e_ticket_flight_list",
            "labels": labels[lang.lower()],
            "payload": {"journeys": journeys},
            "actions": [
                {
                    "id": "",
                    "type": "prompt",
                    "label": "selectFlightActionLabel",
                    "prompt": "selectFlightActionPrompt",
                    "variant": "primary",
                }
            ],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def verify_email_sms_card_widget(self, lang: str) -> str:
        """Generate card widget for verification method selection (Email or SMS).
        
        Args:
            lang: Language (English/Arabic)
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "To maintain security, I need to confirm your phone number or email address. How would you like to receive the verification code: via SMS or email?",
                "smsActionPrompt": "Verification by SMS",
                "emailActionPrompt": "Verification by Email",
                "smsActionLabel": "SMS",
                "emailActionLabel": "Email",
            },
            "arabic": {
                "topHelperText": "للحفاظ على الأمان، أحتاج إلى تأكيد رقم هاتفك أو عنوان بريدك الإلكتروني. كيف تفضل تلقي رمز التحقق: عبر الرسائل النصية أو البريد الإلكتروني؟",
                "smsActionPrompt": "التحقق عبر رسالة نصية",
                "emailActionPrompt": "التحقق عبر البريد الإلكتروني",
                "smsActionLabel": "رسالة نصية قصيرة",
                "emailActionLabel": "البريد الإلكتروني",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "verification_method_selection",
            "labels": labels[lang.lower()],
            "payload": {},
            "actions": [
                {
                    "id": "email",
                    "label": "emailActionLabel",
                    "type": "prompt",
                    "prompt": "emailActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "sms",
                    "label": "smsActionLabel",
                    "type": "prompt",
                    "prompt": "smsActionPrompt",
                    "variant": "primary",
                },
            ],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget
    
    def contact_preference_selector_card_widget(
        self, lang: str, userName: str, linkedEmail: str, linkedPhone: str
    ) -> str:
        """Generate card widget for contact preference selection (Email, Phone, or Both).
        
        Args:
            lang: Language (English/Arabic)
            userName: User's first name
            linkedEmail: Current email address
            linkedPhone: Current phone number
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": f"Alright {userName}! Here are your current details:<br><br>Email: {linkedEmail}<br><br>Phone no.: {linkedPhone}\n\nWhich details would you like to update for?",
                "emailActionPrompt": "I need to update only my Email",
                "emailActionLabel": "Email",
                "phoneNoActionLabel": "Phone No",
                "phoneNoActionPrompt": "I need to update only my Phone No",
                "bothActionLabel": "Both",
                "bothActionPrompt": "I need to update Both email and phone number",
            },
            "arabic": {
                "topHelperText": f"حسناً {userName}! إليك تفاصيلك الحالية:<br><br>البريد الإلكتروني: {linkedEmail}<br><br>رقم الهاتف: {linkedPhone}<br><br>أي التفاصيل ترغب في تحديثها؟",
                "emailActionPrompt": "أحتاج إلى تحديث بريدي الإلكتروني فقط",
                "emailActionLabel": "البريد الإلكتروني",
                "phoneNoActionLabel": "رقم الهاتف",
                "phoneNoActionPrompt": "أحتاج إلى تحديث رقم هاتفي فقط",
                "bothActionLabel": "كلاهما",
                "bothActionPrompt": "أحتاج إلى تحديث كل من البريد الإلكتروني ورقم الهاتف",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "contact_preference_selector",
            "labels": labels[lang.lower()],
            "payload": {
                "details": {"contactInfo": {"userName": userName, "phoneNo": linkedPhone, "email": linkedEmail}}
            },
            "actions": [
                {
                    "id": "email",
                    "label": "emailActionLabel",
                    "type": "prompt",
                    "prompt": "emailActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "phoneNo",
                    "label": "phoneNoActionLabel",
                    "type": "prompt",
                    "prompt": "phoneNoActionPrompt",
                    "variant": "primary",
                },
                {
                    "id": "both",
                    "label": "bothActionLabel",
                    "type": "prompt",
                    "prompt": "bothActionPrompt",
                    "variant": "primary",
                },
            ],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def contact_update_email_only_card_widget(self, lang: str) -> str:
        """Generate card widget for updating email only.
        
        Args:
            lang: Language (English/Arabic)
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Absolutely! Go ahead and enter your new email address below.👇",
                "phoneNoFieldPlaceholder": "Enter the phone no",
                "phoneNoFieldRequiredRuleLabel": "Phone no is required",
                "emailFieldPlaceholder": "Email address",
                "emailFieldRequiredRuleLabel": "Email address is required",
                "updateActionLabel": "Update my details",
                "updateActionOnlyPhoneNoPrompt": "Phone no {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "Email {{email}}",
                "updateActionBothPrompt": "Phone no {{phoneNo}} | Email {{email}}",
            },
            "arabic": {
                "topHelperText": "بالتأكيد! أدخل بريدك الإلكتروني الجديد أدناه.👇",
                "phoneNoFieldPlaceholder": "أدخل رقم الهاتف",
                "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                "emailFieldPlaceholder": "عنوان البريد الإلكتروني",
                "emailFieldRequiredRuleLabel": "عنوان البريد الإلكتروني مطلوب",
                "updateActionLabel": "تحديث بياناتي",
                "updateActionOnlyPhoneNoPrompt": "رقم الهاتف {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "البريد الإلكتروني {{email}}",
                "updateActionBothPrompt": "رقم الهاتف {{phoneNo}} | البريد الإلكتروني {{email}}",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "contact_update_form",
            "labels": labels[lang.lower()],
            "payload": {
                "details": {
                    "fields": [
                        {
                            "label": "Email",
                            "key": "email",
                            "placeholder": "emailFieldPlaceholder",
                            "value": "",
                            "rules": [{"name": "required", "label": "emailFieldRequiredRuleLabel"}],
                        }
                    ]
                }
            },
            "actions": [{"id": "update", "label": "updateActionLabel", "type": "custom", "variant": "primary"}],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def contact_update_phone_only_card_widget(self, lang: str, phone_codes: list) -> str:
        """Generate card widget for updating phone only.
        
        Args:
            lang: Language (English/Arabic)
            phone_codes: List of country phone codes
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Absolutely! Go ahead and enter your phone number below.👇",
                "phoneNoFieldPlaceholder": "Enter the phone no",
                "phoneNoFieldRequiredRuleLabel": "Phone no is required",
                "emailFieldPlaceholder": "Email address",
                "emailFieldRequiredRuleLabel": "Email address is required",
                "updateActionLabel": "Update my details",
                "updateActionOnlyPhoneNoPrompt": "Phone no {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "Email {{email}}",
                "updateActionBothPrompt": "Phone no {{phoneNo}} | Email {{email}}",
            },
            "arabic": {
                "topHelperText": "بالتأكيد! أدخبالتأكيد! أدخل رقم هاتفك أدناه.👇",
                "phoneNoFieldPlaceholder": "أدخل رقم الهاتف",
                "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                "emailFieldPlaceholder": "عنوان البريد الإلكتروني",
                "emailFieldRequiredRuleLabel": "عنوان البريد الإلكتروني مطلوب",
                "updateActionLabel": "تحديث بياناتي",
                "updateActionOnlyPhoneNoPrompt": "رقم الهاتف {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "البريد الإلكتروني {{email}}",
                "updateActionBothPrompt": "رقم الهاتف {{phoneNo}} | البريد الإلكتروني {{email}}",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "contact_update_form",
            "labels": labels[lang.lower()],
            "payload": {
                "details": {
                    "fields": [
                        {
                            "label": "Phone Number",
                            "key": "phoneNo",
                            "placeholder": "phoneNoFieldPlaceholder",
                            "rules": [{"name": "required", "label": "phoneNoFieldRequiredRuleLabel"}],
                            "value": "",
                            "config": {"prefix": ""},
                        }
                    ]
                },
                "phoneCodes": phone_codes,
            },
            "actions": [{"id": "update", "label": "updateActionLabel", "type": "custom", "variant": "primary"}],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def contact_update_both_card_widget(self, lang: str, phone_codes: list) -> str:
        """Generate card widget for updating both email and phone.
        
        Args:
            lang: Language (English/Arabic)
            phone_codes: List of country phone codes
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": "Absolutely! Go ahead and enter your email and phone number below.👇",
                "phoneNoFieldPlaceholder": "Enter the phone no",
                "phoneNoFieldRequiredRuleLabel": "Phone no is required",
                "emailFieldPlaceholder": "Email address",
                "emailFieldRequiredRuleLabel": "Email address is required",
                "updateActionLabel": "Update my details",
                "updateActionOnlyPhoneNoPrompt": "Phone no {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "Email {{email}}",
                "updateActionBothPrompt": "Phone no {{phoneNo}} | Email {{email}}",
            },
            "arabic": {
                "topHelperText": "بالتأكيد! أدخل بريدك الإلكتروني ورقم هاتفك أدناه.👇",
                "phoneNoFieldPlaceholder": "أدخل رقم الهاتف",
                "phoneNoFieldRequiredRuleLabel": "رقم الهاتف مطلوب",
                "emailFieldPlaceholder": "عنوان البريد الإلكتروني",
                "emailFieldRequiredRuleLabel": "عنوان البريد الإلكتروني مطلوب",
                "updateActionLabel": "تحديث بياناتي",
                "updateActionOnlyPhoneNoPrompt": "رقم الهاتف {{phoneNo}}",
                "updateActionOnlyEmailPrompt": "البريد الإلكتروني {{email}}",
                "updateActionBothPrompt": "رقم الهاتف {{phoneNo}} | البريد الإلكتروني {{email}}",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "contact_update_form",
            "labels": labels[lang.lower()],
            "payload": {
                "details": {
                    "fields": [
                        {
                            "label": "Phone Number",
                            "key": "phoneNo",
                            "placeholder": "phoneNoFieldPlaceholder",
                            "rules": [{"name": "required", "label": "phoneNoFieldRequiredRuleLabel"}],
                            "value": "",
                            "config": {"prefix": ""},
                        },
                        {
                            "label": "Email",
                            "key": "email",
                            "placeholder": "emailFieldPlaceholder",
                            "value": "",
                            "rules": [{"name": "required", "label": "emailFieldRequiredRuleLabel"}],
                        },
                    ]
                },
                "phoneCodes": phone_codes,
            },
            "actions": [{"id": "update", "label": "updateActionLabel", "type": "custom", "variant": "primary"}],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    def otp_verification_card_widget(self, lang: str, getOtpBy_display: str, contact: str) -> str:
        """Generate OTP verification card widget.
        
        Args:
            lang: Language (English/Arabic)
            getOtpBy_display: Display text for verification method ("email" or "phone number")
            contact: Contact details (email address or phone number)
        
        Returns:
            str: JSON string of card widget
        """
        language_map = {"english": "en-US", "arabic": "ar-SA"}
        
        labels = {
            "english": {
                "topHelperText": f"Great! 👏 To proceed, please enter the 4-digit verification code that was sent to your {getOtpBy_display}, {contact} \n\nNote: If you are facing any issues, click resend to receive a new code after the 60 second timer ends. ⏱️",
                "submitActionPrompt": "{{otp}}",
                "submitActionLabel": "Submit",
                "resendActionLabel": "Resend via SMS",
                "phoneNoFieldPlaceholder": "Enter the OTP",
                "phoneNoFieldRequiredRuleLabel": "OTP is required",
                "otpFieldPlaceHolder": "Enter the OTP",
            },
            "arabic": {
                "topHelperText": f"رائع! 👏 للمتابعة، يرجى إدخال رمز التحقق المكون من 4 أرقام الذي تم إرساله إلى {getOtpBy_display}، {contact} <br/> <br/>ملاحظة: إذا كنت تواجه أي مشاكل، انقر على إعادة الإرسال لتلقي رمز جديد بعد انتهاء مؤقت الـ 60 ثانية. ⏱️",
                "submitActionPrompt": "{{otp}}",
                "submitActionLabel": "إرسال",
                "resendActionLabel": "إعادة الإرسال عبر الرسائل القصيرة",
                "phoneNoFieldPlaceholder": "أدخل رمز التحقق",
                "phoneNoFieldRequiredRuleLabel": "رمز التحقق مطلوب",
                "otpFieldPlaceHolder": "أدخل رمز التحقق",
            },
        }
        
        card_widget = {
            "template": "custom_card",
            "type": "otp_verification",
            "labels": labels[lang.lower()],
            "payload": {
                "contactDetails": {"method": "email", "contact": "rameshsrinivasangmail.com "},
                "fields": [
                    {
                        "label": "",
                        "key": "otp",
                        "placeholder": "phoneNoFieldPlaceholder",
                        "type": "text",
                        "required": True,
                        "rules": [{"name": "required", "label": "phoneNoFieldRequiredRuleLabel"}],
                        "value": "",
                    }
                ],
            },
            "actions": [
                {"id": "submit", "label": "submitActionLabel", "type": "custom", "variant": "primary"},
                {"id": "resend", "label": "resendActionLabel", "type": "custom", "variant": "primary"},
            ],
            "config": {"language": language_map[lang.lower()], "vertical": "airline", "customer": "saudia"},
        }

        return card_widget

    # ==========================================================================
    # RESERVE FLIGHT - MANAGE BOOKING CARD WIDGET
    # ==========================================================================

    def build_web_card_widget_manage_booking(
        self,
        redirection_base_url: str,
        session_id: str,
        access_token: str,
        pnr: str,
        lastname: str,
        channel: str,
        lang: str,
        trip_details: dict,
        currency_details: dict,
        selected_profiles: list,
        order_change_id: str,
        payment_amount: float,
    ) -> dict:
        """
        Build web card widget for manage booking (order changes) flow.

        Args:
            redirection_base_url: Base URL for redirection
            session_id: Session ID
            access_token: Access token
            pnr: Booking PNR
            lastname: Passenger last name
            channel: Channel (web/mobile/voice)
            lang: Language (english/arabic)
            trip_details: Trip and journey details
            currency_details: Currency and price details
            selected_profiles: List of ELM-verified passenger profiles
            order_change_id: Order change ID from order changes API
            payment_amount: Additional payment amount required

        Returns:
            dict: Card widget structure for manage booking confirmation
        """
        logger.info(f"[card_widget] Building MANAGE BOOKING WEB card widget for lang={lang}, channel={channel}")

        lang_key = lang.lower() if lang.lower() in ["english", "arabic"] else "english"
        language_map = {"english": "en-US", "arabic": "ar-SA"}

        # Parse trip details
        journeys = trip_details.get("journeys", [])
        
        # Build flights list from journeys
        flights = []
        for journey in journeys:
            flight = {
                "departure": {
                    "city": journey.get("originLocationName", ""),
                    "cityCode": journey.get("originLocationCode", ""),
                    "date": journey.get("departureDate", ""),
                    "time": journey.get("departureTime", ""),
                },
                "arrival": {
                    "city": journey.get("destinationLocationName", ""),
                    "cityCode": journey.get("destinationLocationCode", ""),
                    "date": journey.get("arrivalDate", ""),
                    "time": journey.get("arrivalTime", ""),
                },
                "flightNumber": journey.get("marketingFlightNumber", ""),
                "duration": journey.get("flightDuration", ""),
                "bookingClass": journey.get("bookingClass", ""),
            }
            flights.append(flight)

        # Determine trip type
        trip_type_labels = {
            "english": "One-way Trip",
            "arabic": "رحلة باتجاه واحد",
        }
        if len(flights) == 2:
            if flights[0]["departure"]["city"] == flights[-1]["arrival"]["city"]:
                trip_type_labels = {
                    "english": "Round Trip",
                    "arabic": "رحلة ذهاب وعودة",
                }
            else:
                trip_type_labels = {
                    "english": "Multi-city Trip",
                    "arabic": "رحلة متعددة المدن",
                }
        elif len(flights) > 2:
            trip_type_labels = {
                "english": "Multi-city Trip",
                "arabic": "رحلة متعددة المدن",
            }

        # Build passengers list from selected_profiles
        passengers = []
        for profile in selected_profiles:
            passengers.append({
                "title": profile.get("title", ""),
                "firstName": profile.get("firstName", ""),
                "lastName": profile.get("lastName", ""),
                "dateOfBirth": profile.get("dateOfBirth", ""),
                "gender": profile.get("gender", ""),
                "nationality": profile.get("nationality", ""),
                "customerId": profile.get("customerId", ""),
            })

        # Build redirection URL for payment
        url_code = "ar-SA" if lang_key == "arabic" else "en-SA"
        redirection_url = f"{redirection_base_url}/{url_code}/payment/order-change-payment?pnr={pnr}&lastname={lastname}&orderChangeId={order_change_id}&sessionId={session_id}&accessToken={access_token}"

        # Build card widget structure
        card_widget = {
            "template": "reserve_flight",
            "type": "manage_booking_confirmation",
            "language": language_map[lang_key],
            "data": {
                "pnr": pnr,
                "lastName": lastname,
                "tripType": trip_type_labels[lang_key],
                "orderChangeId": order_change_id,
                "paymentAmount": payment_amount,
                "currencyCode": list(currency_details.keys())[0] if currency_details else "SAR",
                "flights": flights,
                "passengers": passengers,
                "redirectionUrl": redirection_url,
            },
            "config": {
                "language": language_map[lang_key],
                "vertical": "airline",
                "customer": "saudia",
            },
        }
        
        logger.info(f"[card_widget] Manage booking card widget created with {len(flights)} flights and {len(passengers)} passengers")

        return card_widget

    # ==========================================================================
    # LANGUAGE SELECTION CARD
    # Used by: server.py for new conversations
    # ==========================================================================

    def language_selection_widget(self, user_name: str = "") -> dict:
        """
        Generate the language selection card widget for new conversations.
        
        Args:
            user_name: Optional user name to personalize the greeting
        
        Returns:
            dict: Card widget with language selection options
        """
        self.logger.info(f"[language_selection_widget] Generating widget for user: {user_name or 'Guest'}")
        
        # Build personalized greeting
        arabic_greeting = f"مرحبًا {user_name}! " if user_name else "مرحبًا! "
        english_greeting = f"Hi, {user_name}! " if user_name else "Hi! "
        
        card_widget = {
            "template": "card_widget",
            "type": "language_selection",
            "labels": {
                "arabicHelperText": f"{arabic_greeting}أنا \"Saudia\"، مساعدك الافتراضي. لا تتردد في طرح جميع أسئلتك المتعلقة بالسفر. 🛫 يرجى اختيار لغتك المفضلة أدناه 👇",
                "englishHelperText": f"{english_greeting}I'm \"Saudia\", your Virtual Assistant. Feel free to ask me all your travel-related questions. 🛫 Please choose your preferred language below 👇",
                "englishLanguageSelectButtonLabel": "English",
                "arabicLanguageSelectButtonLabel": "عربي"
            },
            "payload": {},
            "actions": [
                {
                    "id": "englishLanguageSelectButton",
                    "type": "custom",
                    "value": "English",
                    "label": "englishLanguageSelectButtonLabel",
                    "variant": "secondary"
                },
                {
                    "id": "arabicLanguageSelectButton",
                    "type": "custom",
                    "value": "عربي",
                    "label": "arabicLanguageSelectButtonLabel",
                    "variant": "secondary"
                }
            ],
            "config": {
                "language": "en-US",
                "vertical": "airline",
                "customer": "saudia"
            }
        }
        
        return {"card_widget": card_widget}


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
card_widgets_service = CardWidgetsService()
