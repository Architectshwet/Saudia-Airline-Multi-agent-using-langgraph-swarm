"""
Reserve Flight Card Widget Service
Handles the complete card widget generation for flight booking reservations.
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)


class ReserveFlightCardWidgetService:
    """Service for building reserve flight card widgets"""

    def get_trip_type(self, flights: list) -> dict:
        """Determine trip type based on flights"""
        if len(flights) == 1:
            return {
                "english": "One-way Trip",
                "arabic": "رحلة باتجاه واحد",
            }
        elif len(flights) == 2:
            if flights[0]["departure"]["city"] == flights[-1]["arrival"]["city"]:
                return {
                    "english": "Round Trip",
                    "arabic": "رحلة ذهاب وعودة",
                }
            else:
                return {
                    "english": "Multi-city Trip",
                    "arabic": "رحلة متعددة المدن",
                }
        elif len(flights) > 2:
            return {
                "english": "Multi-city Trip",
                "arabic": "رحلة متعددة المدن",
            }
        return {
            "english": "One-way Trip",
            "arabic": "رحلة باتجاه واحد",
        }

    def safe_get(self, d, *keys):
        """Safely get nested dictionary values"""
        for key in keys:
            if isinstance(d, dict) and key in d:
                d = d[key]
            else:
                return ""
        return d if d is not None else ""

    def build_mobile_card_widget(
        self,
        lang: str,
        profiles: list,
        air_bound_cart: list,
        currency_details: dict,
        trip_details: dict,
        countries: list,
        purchase_data: dict,
        session_id: str,
        access_token: str,
        jwt_token: str,
        guest_office_id: str,
    ) -> dict:
        """Build complete mobile card widget matching JavaScript implementation"""

        logger.info("[card_widget] Building mobile card widget")

        # Language mapping
        language_map = {
            "english": "en-US",
            "arabic": "ar-SA",
        }

        lang_key = "english" if lang.lower().startswith("en") else "arabic"

        # Extract PNR and last name from purchase order
        pnr = purchase_data.get("data", [{}])[0].get("id", "")
        travelers = purchase_data.get("data", [{}])[0].get("travelers", [])
        last_name = ""
        if travelers and len(travelers) > 0:
            names = travelers[0].get("names", [])
            if names and len(names) > 0:
                last_name = names[0].get("lastName", "")

        # Parse trip details
        selected_air_bounds = trip_details.get("selected_air_bounds", [])
        journeys = trip_details.get("journeys", [])

        # Calculate total prices
        total_prices = []
        for selected_air_bound in selected_air_bounds:
            for air_bound in selected_air_bound.get("airBounds", []):
                if air_bound.get("airBoundId") in air_bound_cart:
                    prices = air_bound.get("prices", {}).get("totalPrices", [])
                    if prices:
                        total_prices.append(prices[0])

        # Get currency code
        currency_code = total_prices[0].get("currencyCode", "SAR") if total_prices else "SAR"
        decimal_places = currency_details.get(currency_code, {}).get("decimalPlaces", 2)

        # Calculate prices
        base_price = sum(float(price.get("base", 0)) / (10**decimal_places) for price in total_prices)

        taxes_and_fees = sum(float(price.get("totalTaxes", 0)) / (10**decimal_places) for price in total_prices)

        total_price = sum(float(price.get("total", 0)) / (10**decimal_places) for price in total_prices)

        # Fare breakdown labels
        fare_breakdown_labels = {
            "english": {
                "flightPriceLabel": "Flights",
                "taxesAndFeesLabel": "Government taxes and fees",
                "totalLabel": "Total",
            },
            "arabic": {
                "flightPriceLabel": "الرحلات",
                "taxesAndFeesLabel": "الضرائب والرسوم الحكومية",
                "totalLabel": "الإجمالي",
            },
        }

        # Build fare breakdown
        fare_breakdown = {
            "values": [
                {
                    "label": fare_breakdown_labels[lang_key]["flightPriceLabel"],
                    "values": {
                        "amount": f"{base_price:.2f}",
                        "currency": currency_code,
                    },
                },
                {
                    "label": fare_breakdown_labels[lang_key]["taxesAndFeesLabel"],
                    "values": {
                        "amount": f"{taxes_and_fees:.2f}",
                        "currency": currency_code,
                    },
                },
                {
                    "label": fare_breakdown_labels[lang_key]["totalLabel"],
                    "values": {
                        "amount": f"{total_price:.2f}",
                        "currency": currency_code,
                    },
                },
            ]
        }

        # Passenger labels
        passenger_labels = {
            "english": {
                "nameLabel": "Name",
                "dobLabel": "Date of birth",
                "nationalityLabel": "Nationality",
                "passportNumberLabel": "Passport number",
                "passportExpiryLabel": "Passport expiry",
                "issuingCountryLabel": "Issuing country",
                "loyaltyProgramLabel": "Loyalty program",
                "loyaltyProgramIDLabel": "Loyalty program ID",
                "contactNumberLabel": "Contact number",
            },
            "arabic": {
                "nameLabel": "الاسم",
                "dobLabel": "تاريخ الميلاد",
                "nationalityLabel": "الجنسية",
                "passportNumberLabel": "رقم جواز السفر",
                "passportExpiryLabel": "تاريخ انتهاء الجواز",
                "issuingCountryLabel": "بلد الإصدار",
                "loyaltyProgramLabel": "برنامج الولاء",
                "loyaltyProgramIDLabel": "رقم برنامج الولاء",
                "contactNumberLabel": "رقم الاتصال",
            },
        }

        # Loyalty program options
        loyalty_program_options = [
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

        # Build passengers list
        passengers = []
        for profile in profiles:
            passenger = [
                {
                    "key": "name",
                    "label": passenger_labels.get(lang_key, {}).get("nameLabel", ""),
                    "value": " ".join(
                        filter(
                            None,
                            [
                                self.safe_get(profile, "personalInformation", "title"),
                                self.safe_get(profile, "personalInformation", "firstName"),
                                self.safe_get(profile, "personalInformation", "lastName"),
                            ],
                        )
                    ),
                },
                {
                    "key": "dob",
                    "label": passenger_labels.get(lang_key, {}).get("dobLabel", ""),
                    "value": self.safe_get(profile, "personalInformation", "dateOfBirth"),
                },
                {
                    "key": "nationality",
                    "label": passenger_labels.get(lang_key, {}).get("nationalityLabel", ""),
                    "value": self.safe_get(profile, "personalInformation", "nationality"),
                },
                {
                    "key": "passportNo",
                    "label": passenger_labels.get(lang_key, {}).get("passportNumberLabel", ""),
                    "value": self.safe_get(profile, "personalInformation", "passportNumber"),
                },
                {
                    "key": "passportExpiryDate",
                    "label": passenger_labels.get(lang_key, {}).get("passportExpiryLabel", ""),
                    "value": self.safe_get(profile, "personalInformation", "expiryDate"),
                },
                {
                    "key": "issuingCountry",
                    "label": passenger_labels.get(lang_key, {}).get("issuingCountryLabel", ""),
                    "value": self.safe_get(profile, "personalInformation", "issuanceCountryCode"),
                },
                {
                    "key": "loyaltyProgram",
                    "label": passenger_labels.get(lang_key, {}).get("loyaltyProgramLabel", ""),
                    "value": self.safe_get(profile, "airlineCode"),
                },
                {
                    "key": "loyaltyProgramID",
                    "label": passenger_labels.get(lang_key, {}).get("loyaltyProgramIDLabel", ""),
                    "value": self.safe_get(profile, "accountNumber"),
                },
                {
                    "key": "contactNumber",
                    "label": passenger_labels.get(lang_key, {}).get("contactNumberLabel", ""),
                    "value": self.safe_get(profile, "contactInformation", "mobilePhone"),
                },
            ]
            passengers.append(passenger)

        # Issuing country options
        issuing_country_options = [
            {
                "label": country.get("countryName", ""),
                "value": country.get("isoCode", ""),
            }
            for country in countries
        ]

        # Main labels
        labels = {
            "english": {
                "topHelperText": "Here's a summary of your booking:",
                "payWithCardsActionLabel": "Pay with Credit/Debit card",
                "anotherPaymentMethodActionLabel": "Choose another payment method",
                "grandTotalLabel": "Grand Total",
                "paymentFormCardsTitle": "Credit / Debit card ",
                "cardNumberFieldLabel": "",
                "cardNumberFieldPlaceholder": "Card Number",
                "expiryDateFieldLabel": "",
                "expiryDateFieldPlaceholder": "Expiry",
                "cvvFieldLabel": "",
                "cvvFieldPlaceholder": "CVV",
                "cardHolderFieldLabel": "",
                "cardHolderFieldPlaceholder": "Name of card holder",
                "isCardHolderTravelingFieldLabel": "Card holder is not traveling",
                "payActionActionLabel": "Pay {{currency}} {{amount}}",
                "payActionActionPrompt": "Pay",
                "openPassengerEditActionLabel": "Edit",
                "totalFareLabel": "Total Fare",
                "cardNumberFieldRequiredRuleLabel": "Card number is required",
                "expiryDateFieldRequiredRuleLabel": "Expiry date is required",
                "cvvFieldRequiredRuleLabel": "CVV is required",
                "cardHolderFieldRequiredRuleLabel": "Card holder name is required",
                "isCardHolderTravelingFieldRequiredRuleLabel": "Card holder travelling field is required",
                "cancelEditPassengerDetailsLabel": "Cancel",
                "paymentFailurePrompt": "Flight booking payment FAILED",
                "paymentSuccessPrompt": f"I want to manage booking for last name {last_name} and PNR {pnr}.",
            },
            "arabic": {
                "topHelperText": "إليك ملخص الحجز الخاص بك:",
                "payWithCardsActionLabel": "الدفع ببطاقة ائتمان / خصم",
                "anotherPaymentMethodActionLabel": "اختر طريقة دفع أخرى",
                "grandTotalLabel": "المجموع الكلي",
                "paymentFormCardsTitle": "بطاقة ائتمان / خصم",
                "cardNumberFieldLabel": "",
                "cardNumberFieldPlaceholder": "رقم البطاقة",
                "expiryDateFieldLabel": "",
                "expiryDateFieldPlaceholder": "تاريخ الانتهاء",
                "cvvFieldLabel": "",
                "cvvFieldPlaceholder": "CVV",
                "cardHolderFieldLabel": "",
                "cardHolderFieldPlaceholder": "اسم صاحب البطاقة",
                "isCardHolderTravelingFieldLabel": "صاحب البطاقة لا يسافر",
                "payActionActionLabel": "ادفع {{currency}} {{amount}}",
                "payActionActionPrompt": "ادفع",
                "openPassengerEditActionLabel": "تعديل",
                "totalFareLabel": "الأجرة الإجمالية",
                "cardNumberFieldRequiredRuleLabel": "رقم البطاقة مطلوب",
                "expiryDateFieldRequiredRuleLabel": "تاريخ الانتهاء مطلوب",
                "cvvFieldRequiredRuleLabel": "رمز CVV مطلوب",
                "cardHolderFieldRequiredRuleLabel": "اسم صاحب البطاقة مطلوب",
                "isCardHolderTravelingFieldRequiredRuleLabel": "مطلوب تحديد ما إذا كان صاحب البطاقة مسافراً",
                "cancelEditPassengerDetailsLabel": "إلغاء",
                "paymentFailurePrompt": "فشل دفع حجز الرحلة",
                "paymentSuccessPrompt": f"أرغب في إدارة الحجز لاسم العائلة {last_name} ورمز الحجز {pnr}.",
            },
        }

        # Additional labels for payment form
        first_flight = journeys[0]["flights"][0] if journeys and journeys[0].get("flights") else {}
        departure_city = first_flight.get("departure", {}).get("city", "")
        arrival_city = first_flight.get("arrival", {}).get("city", "")
        departure_date = first_flight.get("departure", {}).get("date", "")

        additional_labels = {
            "english": {
                "routeAndTimeDetailsLabel": f"{departure_city} to {arrival_city} · {departure_date}",
                "seatsLabel": f"{len(profiles)} {'seat' if len(profiles) == 1 else 'seats'}",
                "vatLabel": "15% VAT included",
                "paymentFormTitle": "Payment",
                "paymentFormHelperText": "A copy of the card holder's ID may be required at the airport to verify legitimate payment.",
                "paymentFormConditionsText": "I accept all Terms & Conditions as per Saudia Airlines' Policy.",
                "passportNoFieldPlaceholder": "Passport number",
                "passportNoFieldRequiredRuleLabel": "Passport number is required",
                "passportExpiryDateFieldPlaceholder": "Expiry date",
                "passportExpiryDateFieldRequiredRuleLabel": "Expiry date number is required",
                "issuingCountryFieldPlaceholder": "Issuing country",
                "issuingCountryFieldRequiredRuleLabel": "Issuing country is required",
                "loyaltyProgramFieldPlaceholder": "Loyalty program",
                "loyaltyProgramFieldRequiredRuleLabel": "Loyalty program is required",
                "loyaltyProgramIDFieldPlaceholder": "Loyalty program ID",
                "loyaltyProgramIDFieldRequiredRuleLabel": "Loyalty program ID is required",
                "editPassengerDetailsFormTitle": "Edit passenger details",
                "frequentFlyerProgramLabel": "Frequent flyer program. Add your AlFursan any SkyTeam program ID to earn Miles (optional)",
                "editPassengerDetailsPrompt": "Selected Passengers: {{passengerNames}} | Cabin Class: {{cabinClass}}",
                "editPassengerDetailsActionLabel": "Submit",
            },
            "arabic": {
                "routeAndTimeDetailsLabel": f"{departure_city} إلى {arrival_city} · {departure_date}",
                "seatsLabel": f"{len(profiles)} {'مقعد' if len(profiles) == 1 else 'مقاعد'}",
                "vatLabel": "شامل ضريبة القيمة المضافة 15%",
                "paymentFormTitle": "الدفع",
                "paymentFormHelperText": "قد يُطلب نسخة من بطاقة هوية صاحب البطاقة في المطار للتحقق من صحة الدفع.",
                "paymentFormConditionsText": "أوافق على جميع الشروط والأحكام وفقًا لسياسة الخطوط الجوية السعودية.",
                "passportNoFieldPlaceholder": "رقم جواز السفر",
                "passportNoFieldRequiredRuleLabel": "رقم جواز السفر مطلوب",
                "passportExpiryDateFieldPlaceholder": "تاريخ الانتهاء",
                "passportExpiryDateFieldRequiredRuleLabel": "تاريخ الانتهاء مطلوب",
                "issuingCountryFieldPlaceholder": "بلد الإصدار",
                "issuingCountryFieldRequiredRuleLabel": "بلد الإصدار مطلوب",
                "loyaltyProgramFieldPlaceholder": "برنامج الولاء",
                "loyaltyProgramFieldRequiredRuleLabel": "برنامج الولاء مطلوب",
                "loyaltyProgramIDFieldPlaceholder": "رقم برنامج الولاء",
                "loyaltyProgramIDFieldRequiredRuleLabel": "رقم برنامج الولاء مطلوب",
                "editPassengerDetailsFormTitle": "تعديل بيانات الراكب",
                "frequentFlyerProgramLabel": "برنامج المسافر الدائم. أضف رقم عضويتك في برنامج الفرسان أو أي برنامج تابع لـ SkyTeam لكسب الأميال (اختياري)",
                "editPassengerDetailsPrompt": "الركاب المحددون: {{passengerNames}} | درجة المقصورة: {{cabinClass}}",
                "editPassengerDetailsActionLabel": "إرسال",
            },
        }

        # Payment form
        payment_form = {
            "title": additional_labels[lang_key]["paymentFormTitle"],
            "routeAndTimeDetails": additional_labels[lang_key]["routeAndTimeDetailsLabel"],
            "paymentMethods": {"MD": "mada", "AX": "AMEX", "CA": "MasterCard", "VI": "VISA"},
            "priceBySeat": {
                "seats": additional_labels[lang_key]["seatsLabel"],
                "price": {
                    "amount": f"{total_price / 2:.2f}",
                    "currency": currency_code,
                },
            },
            "grandTotal": {
                "label": "grandTotalLabel",
                "price": {
                    "amount": f"{total_price:.2f}",
                    "currency": currency_code,
                },
                "taxes": additional_labels[lang_key]["vatLabel"],
            },
            "formTitle": "paymentFormCardsTitle",
            "fields": {
                "cardNumberField": {
                    "label": "cardNumberFieldLabel",
                    "key": "cardNumberField",
                    "placeholder": "cardNumberFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cardNumberFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "expiryDateField": {
                    "label": "expiryDateFieldLabel",
                    "key": "expiryDateField",
                    "placeholder": "expiryDateFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "expiryDateFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "cvvField": {
                    "label": "cvvFieldLabel",
                    "key": "cvvField",
                    "placeholder": "cvvFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cvvFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "cardHolderField": {
                    "label": "cardHolderFieldLabel",
                    "key": "cardHolderField",
                    "placeholder": "cardHolderFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cardHolderFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "isCardHolderTravelingField": {
                    "label": "isCardHolderTravelingFieldLabel",
                    "key": "isCardHolderTravelingField",
                    "placeholder": "isCardHolderTravelingFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "isCardHolderTravelingFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
            },
            "helperText": additional_labels[lang_key]["paymentFormHelperText"],
            "conditionText": additional_labels[lang_key]["paymentFormConditionsText"],
            "action": {
                "id": "payAction",
                "label": "payActionActionLabel",
                "type": "prompt",
                "prompt": "payActionActionPrompt",
                "variant": "primary",
            },
        }

        # Edit passenger details form
        edit_passenger_details_form = {
            "title": additional_labels[lang_key]["editPassengerDetailsFormTitle"],
            "label": additional_labels[lang_key]["frequentFlyerProgramLabel"],
            "fields": [
                {
                    "key": "passportNo",
                    "placeholder": additional_labels[lang_key]["passportNoFieldPlaceholder"],
                    "value": "",
                    "error_condition": additional_labels[lang_key]["passportNoFieldRequiredRuleLabel"],
                },
                {
                    "key": "passportExpiryDate",
                    "placeholder": additional_labels[lang_key]["passportExpiryDateFieldPlaceholder"],
                    "value": "",
                    "error_condition": additional_labels[lang_key]["passportExpiryDateFieldRequiredRuleLabel"],
                },
                {
                    "key": "issuingCountry",
                    "placeholder": additional_labels[lang_key]["issuingCountryFieldPlaceholder"],
                    "value": "",
                    "options": issuing_country_options,
                    "error_condition": additional_labels[lang_key]["issuingCountryFieldRequiredRuleLabel"],
                },
                {
                    "key": "loyaltyProgram",
                    "placeholder": additional_labels[lang_key]["loyaltyProgramFieldPlaceholder"],
                    "value": "",
                    "options": loyalty_program_options,
                    "error_condition": additional_labels[lang_key]["loyaltyProgramFieldRequiredRuleLabel"],
                },
                {
                    "key": "loyaltyProgramID",
                    "placeholder": additional_labels[lang_key]["loyaltyProgramIDFieldPlaceholder"],
                    "value": "",
                    "error_condition": additional_labels[lang_key]["loyaltyProgramIDFieldRequiredRuleLabel"],
                },
            ],
            "actions": [
                {
                    "id": "editPassengerDetails",
                    "type": "prompt",
                    "label": additional_labels[lang_key]["editPassengerDetailsActionLabel"],
                    "blob": "",
                    "prompt": additional_labels[lang_key]["editPassengerDetailsPrompt"],
                    "variant": "primary",
                },
            ],
        }

        # Get user email and phone
        user_email = ""
        user_phone = ""
        if profiles and len(profiles) > 0:
            user_email = self.safe_get(profiles[0], "contactInformation", "email")
            user_phone = self.safe_get(profiles[0], "contactInformation", "mobilePhone")

        # Determine trip type
        trip_type_text = ""
        if journeys and len(journeys) > 0:
            trip_type_dict = self.get_trip_type(journeys[0].get("flights", []))
            trip_type_text = trip_type_dict.get(lang_key, "One-way Trip")

        # Build final card widget
        card_widget = {
            "template": "custom_card",
            "type": "flight_booking_summary",
            "labels": labels[lang_key],
            "payload": {
                "tripType": trip_type_text,
                "journeys": journeys,
                "passengersFieldsList": passengers,
                "fareBreakdown": fare_breakdown,
                "paymentForm": payment_form,
                "auth": {
                    "accessToken": access_token,
                    "pnr": pnr,
                    "lastName": last_name,
                    "sessionId": session_id,
                    "jwt_token": jwt_token,
                    "xApiVersion": "2",
                    "guestOfficeId": guest_office_id,
                    "user": {"email": user_email, "phoneNumber": user_phone},
                },
                "editPassengerDetailsForm": edit_passenger_details_form,
                "showPassengerInfo": True,
            },
            "actions": [
                {"id": "payWithCards", "label": "payWithCardsActionLabel", "type": "custom", "variant": "primary"},
                {
                    "id": "anotherPaymentMethod",
                    "label": "anotherPaymentMethodActionLabel",
                    "type": "redirect",
                    "redirectUrl": f"https://uat.dcloud.saudia.com/en-SA/managemybooking?REC_LOC={pnr}&DIRECT_RETRIEVE_LASTNAME={last_name}&utm_source=chat&utm_medium=travelcompanion&utm_campaign=paywithother",
                    "variant": "secondary",
                },
            ],
            "config": {"language": language_map.get(lang_key, "en-US"), "vertical": "airline", "customer": "saudia"},
        }

        logger.info("[card_widget] ✅ Mobile card widget built successfully")

        return card_widget

    def build_web_card_widget(
        self,
        lang: str,
        profiles: list,
        air_bound_cart: list,
        currency_details: dict,
        trip_details: dict,
        countries: list,
        purchase_data: dict,
        session_id: str,
        access_token: str,
        jwt_token: str,
        guest_office_id: str,
        channel: str,
    ) -> dict:
        """
        Build web card widget for flight reservation

        Args:
            lang: Language (english/arabic)
            profiles: List of passenger profiles
            air_bound_cart: List of selected air bound IDs
            currency_details: Currency and price details
            trip_details: Trip and journey details
            countries: List of countries for issuing country options
            purchase_data: Purchase order response data
            session_id: Session ID
            access_token: Access token
            jwt_token: JWT token
            guest_office_id: Guest office ID
            channel: Channel (voice/web/mobile)

        Returns:
            dict with card_widget, pnr, last_name, x_api_version, next_action
        """
        logger.info(f"[card_widget] Building WEB card widget for lang={lang}, channel={channel}")

        lang_key = lang.lower() if lang.lower() in ["english", "arabic"] else "english"

        language_map = {"english": "en-US", "arabic": "ar-SA"}

        # Parse purchase data
        order = purchase_data
        pnr = order["data"][0]["id"]
        last_name = order["data"][0]["travelers"][0]["names"][0]["lastName"]

        # Parse trip details
        selected_air_bounds = trip_details["selected_air_bounds"]
        journeys = trip_details["journeys"]

        # Calculate total prices
        total_prices = [
            air_bound["prices"]["totalPrices"][0]
            for selected_air_bound in selected_air_bounds
            for air_bound in selected_air_bound["airBounds"]
            if air_bound["airBoundId"] in air_bound_cart
        ]

        currency_code = total_prices[0]["currencyCode"]

        base_price = sum(
            float(price["base"]) / (10 ** currency_details[currency_code]["decimalPlaces"]) for price in total_prices
        )

        taxes_and_fees = sum(
            float(price["totalTaxes"]) / (10 ** currency_details[currency_code]["decimalPlaces"])
            for price in total_prices
        )

        total_price = sum(
            float(price["total"]) / (10 ** currency_details[currency_code]["decimalPlaces"]) for price in total_prices
        )

        # Fare breakdown
        fare_breakdown = {
            "values": [
                {
                    "label": "flightPriceLabel",
                    "values": {
                        "amount": f"{base_price:.2f}",
                        "currency": currency_code,
                    },
                },
                {
                    "label": "taxesAndFeesLabel",
                    "values": {
                        "amount": f"{taxes_and_fees:.2f}",
                        "currency": currency_code,
                    },
                },
                {
                    "label": "totalLabel",
                    "values": {
                        "amount": f"{total_price:.2f}",
                        "currency": currency_code,
                    },
                },
            ]
        }

        # Loyalty program options
        loyalty_program_options = [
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

        # Build passengers list
        passengers = []
        for profile in profiles:
            passenger = [
                {
                    "key": "name",
                    "label": "nameLabel",
                    "value": " ".join(
                        filter(
                            None,
                            [
                                self.safe_get(profile, "personalInformation", "title"),
                                self.safe_get(profile, "personalInformation", "firstName"),
                                self.safe_get(profile, "personalInformation", "lastName"),
                            ],
                        )
                    ),
                },
                {
                    "key": "dob",
                    "label": "dobLabel",
                    "value": self.safe_get(profile, "personalInformation", "dateOfBirth"),
                },
                {
                    "key": "nationality",
                    "label": "nationalityLabel",
                    "value": self.safe_get(profile, "personalInformation", "nationality"),
                },
                {
                    "key": "passportNumber",
                    "label": "passportNumberLabel",
                    "value": self.safe_get(profile, "personalInformation", "passportNumber"),
                },
                {
                    "key": "passportExpiry",
                    "label": "passportExpiryLabel",
                    "value": self.safe_get(profile, "personalInformation", "expiryDate"),
                },
                {
                    "key": "issuingCountry",
                    "label": "issuingCountryLabel",
                    "value": self.safe_get(profile, "personalInformation", "issuanceCountryCode"),
                },
                {
                    "key": "loyaltyProgram",
                    "label": "loyaltyProgramLabel",
                    "value": self.safe_get(profile, "airlineCode"),
                },
                {
                    "key": "loyaltyProgramID",
                    "label": "loyaltyProgramIDLabel",
                    "value": self.safe_get(profile, "accountNumber"),
                },
                {
                    "key": "contactNumber",
                    "label": "contactNumberLabel",
                    "value": self.safe_get(profile, "contactInformation", "mobilePhone"),
                },
            ]
            passengers.append(passenger)

        # Issuing country options
        issuing_country_options = [
            {
                "label": country["countryName"],
                "value": country["isoCode"],
            }
            for country in countries
        ]

        # Labels
        labels = {
            "english": {
                "topHelperText": "Here's a summary of your booking:",
                "nameLabel": "Name",
                "dobLabel": "Date of birth",
                "nationalityLabel": "Nationality",
                "passportNumberLabel": "Passport number",
                "passportExpiryLabel": "Passport expiry",
                "issuingCountryLabel": "Issuing country",
                "loyaltyProgramLabel": "Loyalty program",
                "loyaltyProgramIDLabel": "Loyalty program ID",
                "contactNumberLabel": "Contact number",
                "flightPriceLabel": "Flights",
                "taxesAndFeesLabel": "Government taxes and fees",
                "totalLabel": "Total",
                "payWithCardsActionLabel": "Pay with Credit/Debit card",
                "anotherPaymentMethodActionLabel": "Choose another payment method",
                "paymentFormTitle": "Payment",
                "paymentFormHelperText": "A copy of the card holder's ID may be required at the airport to verify legitimate payment.",
                "paymentFormConditionsText": "I accept all Terms & Conditions as per Saudia Airlines' Policy.",
                "grandTotalLabel": "Grand Total",
                "paymentFormCardsTitle": "Credit / Debit card ",
                "cardNumberFieldLabel": "",
                "cardNumberFieldPlaceholder": "Card Number",
                "expiryDateFieldLabel": "",
                "expiryDateFieldPlaceholder": "Expiry",
                "cvvFieldLabel": "",
                "cvvFieldPlaceholder": "CVV",
                "cardHolderFieldLabel": "",
                "cardHolderFieldPlaceholder": "Name of card holder",
                "isCardHolderTravelingFieldLabel": "Card holder is not traveling",
                "payActionActionLabel": "Pay {{currency}} {{amount}}",
                "payActionActionPrompt": "Pay",
                "openPassengerEditActionLabel": "Edit",
                "totalFareLabel": "Total Fare",
                "passportNoFieldPlaceholder": "Passport number",
                "passportNoFieldRequiredRuleLabel": "Passport number is required",
                "passportExpiryDateFieldPlaceholder": "Expiry date",
                "passportExpiryDateFieldRequiredRuleLabel": "Expiry date is required",
                "issuingCountryFieldPlaceholder": "Issuing country",
                "issuingCountryFieldRequiredRuleLabel": "Issuing country is required",
                "loyaltyProgramFieldPlaceholder": "Loyalty program",
                "loyaltyProgramFieldRequiredRuleLabel": "Loyalty program is required",
                "loyaltyProgramIDFieldPlaceholder": "Loyalty program ID",
                "loyaltyProgramIDFieldRequiredRuleLabel": "Loyalty program ID is required",
                "editPassengerDetailsFormTitle": "Edit passenger details",
                "frequentFlyerProgramLabel": "Frequent flyer program <br><br>Add your AlFursan any SkyTeam program ID to earn Miles (optional)",
                "editPassengerDetailsPrompt": "Selected Passengers: {{passengerNames}} | Cabin Class: {{cabinClass}}",
                "cancelEditPassengerDetailsLabel": "Cancel",
                "editPassengerDetailsActionLabel": "Submit",
                "cardNumberFieldRequiredRuleLabel": "Card number is required",
                "expiryDateFieldRequiredRuleLabel": "Expiry date is required",
                "cvvFieldRequiredRuleLabel": "CVV is required",
                "cardHolderFieldRequiredRuleLabel": "Card holder name is required",
                "isCardHolderTravelingFieldRequiredRuleLabel": "Card holder travelling field is required",
                "paymentFailurePrompt": "Flight booking payment FAILED",
                "paymentSuccessPrompt": "I want to manage booking for last name {{lastName}} and PNR {{pnr}}.",
            },
            "arabic": {
                "topHelperText": "إليك ملخص الحجز الخاص بك:",
                "nameLabel": "الاسم",
                "dobLabel": "تاريخ الميلاد",
                "nationalityLabel": "الجنسية",
                "passportNumberLabel": "رقم جواز السفر",
                "passportExpiryLabel": "تاريخ انتهاء الجواز",
                "issuingCountryLabel": "بلد الإصدار",
                "loyaltyProgramLabel": "برنامج الولاء",
                "loyaltyProgramIDLabel": "رقم برنامج الولاء",
                "contactNumberLabel": "رقم الاتصال",
                "flightPriceLabel": "الرحلات",
                "taxesAndFeesLabel": "الضرائب والرسوم الحكومية",
                "totalLabel": "الإجمالي",
                "payWithCardsActionLabel": "الدفع ببطاقة ائتمان / خصم",
                "anotherPaymentMethodActionLabel": "اختر طريقة دفع أخرى",
                "paymentFormTitle": "الدفع",
                "paymentFormHelperText": "قد يُطلب نسخة من بطاقة هوية صاحب البطاقة في المطار للتحقق من صحة الدفع.",
                "paymentFormConditionsText": "أوافق على جميع الشروط والأحكام وفقًا لسياسة الخطوط الجوية السعودية.",
                "grandTotalLabel": "المجموع الكلي",
                "paymentFormCardsTitle": "بطاقة ائتمان / خصم",
                "cardNumberFieldLabel": "",
                "cardNumberFieldPlaceholder": "رقم البطاقة",
                "expiryDateFieldLabel": "",
                "expiryDateFieldPlaceholder": "تاريخ الانتهاء",
                "cvvFieldLabel": "",
                "cvvFieldPlaceholder": "CVV",
                "cardHolderFieldLabel": "",
                "cardHolderFieldPlaceholder": "اسم صاحب البطاقة",
                "isCardHolderTravelingFieldLabel": "صاحب البطاقة لا يسافر",
                "payActionActionLabel": "ادفع {{currency}} {{amount}}",
                "payActionActionPrompt": "ادفع",
                "openPassengerEditActionLabel": "تعديل",
                "totalFareLabel": "الأجرة الإجمالية",
                "passportNoFieldPlaceholder": "رقم جواز السفر",
                "passportNoFieldRequiredRuleLabel": "رقم جواز السفر مطلوب",
                "passportExpiryDateFieldPlaceholder": "تاريخ الانتهاء",
                "passportExpiryDateFieldRequiredRuleLabel": "تاريخ الانتهاء مطلوب",
                "issuingCountryFieldPlaceholder": "بلد الإصدار",
                "issuingCountryFieldRequiredRuleLabel": "بلد الإصدار مطلوب",
                "loyaltyProgramFieldPlaceholder": "برنامج الولاء",
                "loyaltyProgramFieldRequiredRuleLabel": "برنامج الولاء مطلوب",
                "loyaltyProgramIDFieldPlaceholder": "رقم برنامج الولاء",
                "loyaltyProgramIDFieldRequiredRuleLabel": "رقم برنامج الولاء مطلوب",
                "editPassengerDetailsFormTitle": "تعديل بيانات الراكب",
                "frequentFlyerProgramLabel": "برنامج المسافر الدائم <br><br>أضف رقم عضويتك في برنامج الفرسان أو أي برنامج تابع لـ SkyTeam لكسب الأميال (اختياري)",
                "editPassengerDetailsPrompt": "الركاب المحددون: {{passengerNames}} | درجة المقصورة: {{cabinClass}}",
                "cancelEditPassengerDetailsLabel": "إلغاء",
                "editPassengerDetailsActionLabel": "إرسال",
                "cardNumberFieldRequiredRuleLabel": "رقم البطاقة مطلوب",
                "expiryDateFieldRequiredRuleLabel": "تاريخ الانتهاء مطلوب",
                "cvvFieldRequiredRuleLabel": "رمز CVV مطلوب",
                "cardHolderFieldRequiredRuleLabel": "اسم صاحب البطاقة مطلوب",
                "isCardHolderTravelingFieldRequiredRuleLabel": "مطلوب تحديد ما إذا كان صاحب البطاقة مسافراً",
                "paymentFailurePrompt": "فشل دفع حجز الرحلة",
                "paymentSuccessPrompt": "أرغب في إدارة الحجز لاسم العائلة {{lastName}} ورمز الحجز {{pnr}}.",
            },
        }

        # Additional labels
        additional_labels = {
            "english": {
                "routeAndTimeDetailsLabel": f"{journeys[0]['flights'][0]['departure']['city']} to {journeys[0]['flights'][0]['arrival']['city']} · {journeys[0]['flights'][0]['departure']['date']}",
                "seatsLabel": f"{len(profiles)} {'seat' if len(profiles) == 1 else 'seats'}",
                "vatLabel": "15% VAT included",
            },
            "arabic": {
                "routeAndTimeDetailsLabel": f"{journeys[0]['flights'][0]['departure']['city']} إلى {journeys[0]['flights'][0]['arrival']['city']} · {journeys[0]['flights'][0]['departure']['date']}",
                "seatsLabel": f"{len(profiles)} {'مقعد' if len(profiles) == 1 else 'مقاعد'}",
                "vatLabel": "شامل ضريبة القيمة المضافة 15%",
            },
        }

        # Payment form
        payment_form = {
            "title": "paymentFormTitle",
            "routeAndTimeDetails": additional_labels[lang_key]["routeAndTimeDetailsLabel"],
            "paymentMethods": {"MD": "mada", "AX": "AMEX", "CA": "MasterCard", "VI": "VISA"},
            "priceBySeat": {
                "seats": additional_labels[lang_key]["seatsLabel"],
                "price": {
                    "amount": f"{total_price / 2:.2f}",
                    "currency": currency_code,
                },
            },
            "grandTotal": {
                "label": "grandTotalLabel",
                "price": {
                    "amount": f"{total_price:.2f}",
                    "currency": currency_code,
                },
                "taxes": additional_labels[lang_key]["vatLabel"],
            },
            "formTitle": "paymentFormCardsTitle",
            "fields": {
                "cardNumberField": {
                    "label": "cardNumberFieldLabel",
                    "key": "cardNumberField",
                    "placeholder": "cardNumberFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cardNumberFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "expiryDateField": {
                    "label": "expiryDateFieldLabel",
                    "key": "expiryDateField",
                    "placeholder": "expiryDateFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "expiryDateFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "cvvField": {
                    "label": "cvvFieldLabel",
                    "key": "cvvField",
                    "placeholder": "cvvFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cvvFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "cardHolderField": {
                    "label": "cardHolderFieldLabel",
                    "key": "cardHolderField",
                    "placeholder": "cardHolderFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "cardHolderFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                "isCardHolderTravelingField": {
                    "label": "isCardHolderTravelingFieldLabel",
                    "key": "isCardHolderTravelingField",
                    "placeholder": "isCardHolderTravelingFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "isCardHolderTravelingFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
            },
            "helperText": "paymentFormHelperText",
            "conditionText": "paymentFormConditionsText",
            "action": {
                "id": "payAction",
                "label": "payActionActionLabel",
                "type": "prompt",
                "prompt": "payActionActionPrompt",
                "variant": "primary",
            },
        }

        # Edit passenger details form
        edit_passenger_details_form = {
            "title": "editPassengerDetailsFormTitle",
            "label": "frequentFlyerProgramLabel",
            "fields": [
                {
                    "label": "",
                    "key": "passportNumber",
                    "type": "text",
                    "placeholder": "passportNoFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "passportNoFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                {
                    "label": "",
                    "key": "passportExpiry",
                    "type": "text",
                    "placeholder": "passportExpiryDateFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "passportExpiryDateFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
                {
                    "label": "",
                    "key": "issuingCountry",
                    "type": "select",
                    "placeholder": "issuingCountryFieldPlaceholder",
                    "value": "",
                    "rules": [
                        {
                            "name": "required",
                            "label": "issuingCountryFieldRequiredRuleLabel",
                        }
                    ],
                    "options": issuing_country_options,
                },
                {
                    "label": "",
                    "key": "loyaltyProgram",
                    "type": "select",
                    "placeholder": "loyaltyProgramFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "loyaltyProgramFieldRequiredRuleLabel",
                        }
                    ],
                    "options": loyalty_program_options,
                    "value": "",
                },
                {
                    "label": "",
                    "key": "loyaltyProgramID",
                    "type": "text",
                    "placeholder": "loyaltyProgramIDFieldPlaceholder",
                    "rules": [
                        {
                            "name": "required",
                            "label": "loyaltyProgramIDFieldRequiredRuleLabel",
                        }
                    ],
                    "value": "",
                },
            ],
            "actions": [
                {
                    "id": "cancelEditPassengerDetails",
                    "type": "custom",
                    "label": "cancelEditPassengerDetailsLabel",
                    "blob": "",
                    "variant": "secondary",
                },
                {
                    "id": "editPassengerDetails",
                    "type": "prompt",
                    "label": "editPassengerDetailsActionLabel",
                    "blob": "",
                    "prompt": "editPassengerDetailsPrompt",
                    "variant": "primary",
                },
            ],
        }

        # Build card widget
        card_widget = {
            "template": "custom_card",
            "type": "flight_booking_summary",
            "labels": labels[lang_key],
            "payload": {
                "tripType": self.get_trip_type(journeys[0]["flights"])[lang_key],
                "journeys": journeys,
                "passengers": passengers,
                "fareBreakdown": fare_breakdown,
                "paymentForm": payment_form,
                "editPassengerDetailsForm": edit_passenger_details_form,
                "auth": {
                    "accessToken": access_token,
                    "jwt_token": jwt_token,
                    "pnr": pnr,
                    "lastName": last_name,
                    "sessionId": session_id,
                    "xApiVersion": "2",
                    "guestOfficeId": guest_office_id,
                    "user": {
                        "email": profiles[0]["contactInformation"]["email"],
                        "phoneNumber": profiles[0]["contactInformation"]["mobilePhone"],
                    },
                },
            },
            "actions": [
                {
                    "id": "payWithCards",
                    "label": "payWithCardsActionLabel",
                    "type": "custom",
                    "variant": "primary",
                },
                {
                    "id": "anotherPaymentMethod",
                    "label": "anotherPaymentMethodActionLabel",
                    "type": "redirect",
                    "redirectUrl": f"https://uat.dcloud.saudia.com/en-SA/managemybooking?REC_LOC={pnr}&DIRECT_RETRIEVE_LASTNAME={last_name}&utm_source=chat&utm_medium=travelcompanion&utm_campaign=paywithother",
                    "variant": "secondary",
                },
            ],
            "config": {
                "language": language_map.get(lang_key, "en-US"),
                "vertical": "airline",
                "customer": "saudia",
            },
        }

        logger.info("[card_widget] ✅ Web card widget built successfully")

        next_action = "Tell the user to continue their payment for reserving their flight."

        return {"card_widget": card_widget, "next_action": next_action}


# Singleton instance
reserve_flight_card_widget_service = ReserveFlightCardWidgetService()
