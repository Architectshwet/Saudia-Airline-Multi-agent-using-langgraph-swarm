"""
Alfursan Service - Handles Alfursan profile management operations
"""

import json
import random
import time
import traceback
from datetime import datetime, timedelta

import httpx

from src.config.settings import SERPAPI_KEY
from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AlfursanService:
    """Service class for Alfursan profile management operations."""

    def __init__(self):
        """Initialize the Alfursan service."""
        self.logger = logger
        # Encryption API endpoint
        self.encryption_url = "https://saudia.uat.quant.ai/api/saudia/profile-update/encryption"

    # ==========================================================================
    # PUBLIC METHODS - UPDATE ALFURSAN PROFILE
    # ==========================================================================

    async def alfursan_fields_to_update(
        self, thread_id: str, session_data: dict, field_to_update: str = None, lang: str = "English"
    ) -> dict:
        """
        Step 1 of Alfursan profile update: Display editable fields or proceed to update.

        Workflow:
        1. Check if field_to_update is provided
           - If provided: Return instruction to invoke specific update tool
           - If not provided: Check if user is logged in
        2. If logged in: Display card widget with all editable fields
        3. If not logged in: Ask user to login first

        Args:
            thread_id: Thread ID
            session_data: Session data containing logged_in status
            field_to_update: Optional field name to update (name, passport, email, phone, DOB, nationality)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if applicable)
        """
        self.logger.info("[alfursan_fields_to_update] Starting Alfursan fields update process")
        self.logger.info(f"[alfursan_fields_to_update] field_to_update: {field_to_update}, lang: {lang}")

        try:
            # Path 1: field_to_update is provided (user already mentioned the field)
            if field_to_update and field_to_update.strip():
                self.logger.info(f"[alfursan_fields_to_update] Field to update is provided: {field_to_update}")
                return {"next_action": f"Invoke update_alfursan tool for updating the field {field_to_update}"}

            # Path 2: field_to_update is NOT provided (need to show options)
            self.logger.info("[alfursan_fields_to_update] Field to update is not provided, checking login status")

            # Check if user is logged in
            logged_in = session_data.get("logged_in", "")
            self.logger.info(f"[alfursan_fields_to_update] User logged_in status: {logged_in}")

            # If not logged in, ask user to login
            if not logged_in:
                self.logger.info("[alfursan_fields_to_update] User is not logged in")
                return {"next_action": "Tell the user that they need to login to edit their alfursan profile"}

            # User is logged in - create card widget with all editable fields
            self.logger.info("[alfursan_fields_to_update] User is logged in, creating card widget")

            # Get card widget from card_widgets_service
            card_widget = card_widgets_service.alfursan_fields_card_widget(lang=lang)

            self.logger.info("[alfursan_fields_to_update] Card widget created successfully")

            # Return next action message with card widget
            return {
                "next_action": "After user selects the field to update, Invoke update_alfursan tool",
                "card_widget": card_widget,
            }

        except Exception as e:
            self.logger.error(f"[alfursan_fields_to_update] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred. Please try again."}

    async def update_alfursan(
        self, thread_id: str, session_data: dict, field_to_update: str, lang: str = "English"
    ) -> dict:
        """
        Step 2 of Alfursan profile update: Collect new field value.

        Displays appropriate input card based on the field user wants to update.

        Workflow:
        1. Check if user is logged in
        2. Get channel (mobile or web)
        3. Normalize field_to_update to lowercase
        4. Based on field type, show appropriate card widget:
           - name: Escalate to agent
           - passport: Show passport input card (mobile/web variant)
           - date/dob: Show date of birth input card (mobile/web variant)
           - nationality: Fetch countries list and show dropdown (mobile/web variant)
           - phone: Fetch phone codes and show phone input card
           - email: Show email input card

        Args:
            thread_id: Thread ID
            session_data: Session data containing logged_in status and channel
            field_to_update: Field name to update (name, passport, date, phone, nationality, email)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if applicable)
        """
        self.logger.info("[update_alfursan] Starting update alfursan process")
        self.logger.info(f"[update_alfursan] field_to_update: {field_to_update}, lang: {lang}")

        try:
            # Check if user is logged in
            logged_in = session_data.get("logged_in", "")
            self.logger.info(f"[update_alfursan] User logged_in status: {logged_in}")

            if not logged_in:
                self.logger.info("[update_alfursan] User is not logged in")
                return {"next_action": "Tell the user that they need to login to modify their alfursan profile"}

            # Get channel (mobile or web)
            channel = session_data.get("channel", "web")
            self.logger.info(f"[update_alfursan] Channel: {channel}")

            # Normalize field_to_update
            field = field_to_update.lower()
            self.logger.info(f"[update_alfursan] Normalized field: {field}")

            # Handle based on field type
            if "name" in field:
                # Name updates require agent escalation
                self.logger.info("[update_alfursan] Field is 'name' - escalating to agent")
                return {"next_action": "Tell the user that you are being escalated to the agent."}

            elif "passport" in field:
                # Show passport input card (mobile/web variant)
                self.logger.info(f"[update_alfursan] Field is 'passport' - showing passport input card for {channel}")
                card_widget = card_widgets_service.alfursan_passport_input_card_widget(lang=lang, channel=channel)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "تم الاستلام! الرجاء إدخال رقم جواز سفرك المحدّث أدناه."
                else:
                    voice_summary = "Got it! Please enter your updated passport number below."

                self.logger.info("[update_alfursan] Passport card widget created")
                return {
                    "next_action": "Ask the user for the passport number. Once the user provides the passport number, proceed with calling update_alfursan_passport_number tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            elif "date" in field or "dob" in field or "birth" in field:
                # Show date of birth input card (mobile/web variant)
                self.logger.info(f"[update_alfursan] Field is 'date of birth' - showing DOB input card for {channel}")
                card_widget = card_widgets_service.alfursan_dob_input_card_widget(lang=lang, channel=channel)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "تم الاستلام! ما هو تاريخ ميلادك المحدّث؟ يرجى كتابته أدناه."
                else:
                    voice_summary = "Got it! What is your updated date of birth? Please type below."

                self.logger.info("[update_alfursan] DOB card widget created")
                return {
                    "next_action": "Ask the user for the date of birth. Once the user provides the date of birth, proceed with calling update_alfursan_date_of_birth tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            elif "nationality" in field:
                # Fetch countries list and show nationality dropdown (mobile/web variant)
                self.logger.info(f"[update_alfursan] Field is 'nationality' - fetching countries list for {channel}")

                async with httpx.AsyncClient(timeout=30.0) as client:
                    countries_response = await client.get(
                        "https://uat.dcloud.saudia.com/api/Common/GetCountriesList",
                        params={"theme": "Green", "lang": "en-SA"},
                        headers={"Content-Type": "application/json"},
                    )

                    if countries_response.status_code == 200:
                        countries_list = countries_response.json()
                        self.logger.info(f"[update_alfursan] Fetched {len(countries_list)} countries")

                        card_widget = card_widgets_service.alfursan_nationality_input_card_widget(
                            countries=countries_list, lang=lang, channel=channel
                        )

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "تم الاستلام! يرجى اختيار جنسيتك من القائمة أدناه."
                        else:
                            voice_summary = "Got it! Please select your nationality below."

                        self.logger.info("[update_alfursan] Nationality card widget created")
                        return {
                            "next_action": "Ask the user to select their nationality. Once the user selects the nationality, proceed with calling update_alfursan_nationality tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }
                    else:
                        self.logger.error(
                            f"[update_alfursan] Failed to fetch countries: {countries_response.status_code}"
                        )
                        return {"next_action": "Failed to fetch countries list. Please try again."}

            elif "phone" in field:
                # Fetch phone codes and show phone input card
                self.logger.info("[update_alfursan] Field is 'phone' - fetching phone codes")

                async with httpx.AsyncClient(timeout=30.0) as client:
                    phone_codes_response = await client.get("https://uat.dcloud.saudia.com/api/Common/GetCountriesList")

                    if phone_codes_response.status_code == 200:
                        countries = phone_codes_response.json()
                        phone_codes = [country.get("code") for country in countries if country.get("code")]
                        self.logger.info(f"[update_alfursan] Fetched {len(phone_codes)} phone codes")

                        card_widget = card_widgets_service.alfursan_phone_input_card_widget(
                            phone_codes=phone_codes, lang=lang
                        )

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "بالطبع! فقط اكتب رقم الهاتف الجديد الذي تود تحديثه أدناه."
                        else:
                            voice_summary = "Absolutely! Just type in the new phone number you'd like to update it to below."

                        self.logger.info("[update_alfursan] Phone card widget created")
                        return {
                            "next_action": "Ask the user for the phone number. Once the user provides the phone number, proceed with calling send_phone_otp tool to verify the new phone number.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }
                    else:
                        self.logger.error(
                            f"[update_alfursan] Failed to fetch phone codes: {phone_codes_response.status_code}"
                        )
                        return {"next_action": "Failed to fetch phone codes. Please try again."}

            elif "email" in field:
                # Show email input card
                self.logger.info("[update_alfursan] Field is 'email' - showing email input card")
                card_widget = card_widgets_service.alfursan_email_input_card_widget(lang=lang)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "تم! ما هو عنوان بريدك الإلكتروني الجديد؟ من فضلك، اكتبه أدناه."
                else:
                    voice_summary = "Got it! What is your new email address? Please, type below."

                self.logger.info("[update_alfursan] Email card widget created")
                return {
                    "next_action": "Ask the user for the email. Once the user provides the email, proceed with calling send_email_otp tool to verify the email.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:
                # Unknown field
                self.logger.error(f"[update_alfursan] Unknown field: {field}")
                return {
                    "next_action": f"I'm not sure how to update '{field_to_update}'. Please select a valid field: name, passport number, date of birth, nationality, phone number, or email."
                }

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred. Please try again."}

    async def update_passport_number(
        self, thread_id: str, session_data: dict, passport_number: str, lang: str = "English"
    ) -> dict:
        """Service function to update Alfursan passport number.

        Workflow:
        1. Get session variables (access_token, session_id, base_url, user_info/token)
        2. Build payload with passport number
        3. Call encryption API to get encrypted payload
        4. Call profile update API with encrypted payload and session headers
        5. Check response and return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            passport_number: The new passport number to update
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info(
            f"[update_alfursan_passport_number] Starting for thread {thread_id}, passport_number: {passport_number}, lang: {lang}"
        )

        try:
            store = get_store()

            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info("[update_alfursan_passport_number] Retrieved session variables")

            # Check if required session variables are available
            if not access_token or not session_id or not base_url:
                self.logger.error("[update_alfursan_passport_number] Missing required session variables")
                return {"next_action": "Unable to update passport number. Please ensure you are logged in."}

            # Step 2: Build payload with passport number
            payload = {"data": {"passport": {"number": passport_number}, "profile": {}}}

            self.logger.info("[update_alfursan_passport_number] Built payload")

            # Step 3: Call encryption API to get encrypted payload
            self.logger.info("[update_alfursan_passport_number] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(
                    f"[update_alfursan_passport_number] Encryption API response status: {encryption_status}"
                )

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[update_alfursan_passport_number] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[update_alfursan_passport_number] Got encrypted payload")

                # Step 4: Call profile update API with encrypted payload
                self.logger.info("[update_alfursan_passport_number] Calling profile update API")

                # Determine language code for API
                lang_code = "en-IN" if lang.lower() == "english" else "ar-IN"

                profile_update_url = f"{base_url}/customer/web/profile"
                profile_update_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                profile_update_params = {"useTest": "true", "lang": lang_code}

                profile_response = await client.patch(
                    profile_update_url,
                    headers=profile_update_headers,
                    params=profile_update_params,
                    json=json.loads(encrypted_payload),
                )

                profile_status = profile_response.status_code
                self.logger.info(
                    f"[update_alfursan_passport_number] Profile update API response status: {profile_status}"
                )

                # Step 5: Check response (status_code == 200 OR encryption_status == 201)
                if profile_status == 200 or encryption_status == 201:
                    self.logger.info("[update_alfursan_passport_number] Passport number updated successfully")
                    return {"next_action": "Tell the user Your passport number has been updated"}
                else:
                    self.logger.error(f"[update_alfursan_passport_number] Profile update API failed: {profile_status}")
                    return {"next_action": "Failed to update your passport number. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan_passport_number] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while updating your passport number. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan_passport_number] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "next_action": "An unexpected error occurred while updating your passport number. Please try again."
            }

    async def update_date_of_birth(
        self, thread_id: str, session_data: dict, date_of_birth: str, lang: str = "English"
    ) -> dict:
        """Service function to update Alfursan date of birth.

        Workflow:
        1. Get session variables (access_token, session_id, base_url, jwt_token)
        2. Build payload with date of birth and timestamp
        3. Call encryption API to get encrypted payload
        4. Call profile update API with encrypted payload and session headers
        5. Check response and return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            date_of_birth: The new date of birth to update (format: YYYY-MM-DD)
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info(
            f"[update_alfursan_date_of_birth] Starting for thread {thread_id}, date_of_birth: {date_of_birth}, lang: {lang}"
        )

        try:
            store = get_store()

            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info("[update_alfursan_date_of_birth] Retrieved session variables")

            # Check if required session variables are available
            if not access_token or not session_id or not base_url:
                self.logger.error("[update_alfursan_date_of_birth] Missing required session variables")
                return {"next_action": "Unable to update date of birth. Please ensure you are logged in."}

            # Step 2: Build payload with date of birth and timestamp
            timestamp = int(time.time() * 1000)
            payload = {"data": {}, "profile": {"dateOfBirth": date_of_birth}, "timestamp": timestamp}

            self.logger.info("[update_alfursan_date_of_birth] Built payload")

            # Step 3: Call encryption API to get encrypted payload
            self.logger.info("[update_alfursan_date_of_birth] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(f"[update_alfursan_date_of_birth] Encryption API response status: {encryption_status}")

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[update_alfursan_date_of_birth] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[update_alfursan_date_of_birth] Got encrypted payload")

                # Step 4: Call profile update API with encrypted payload
                self.logger.info("[update_alfursan_date_of_birth] Calling profile update API")

                # Determine language code for API
                lang_code = "en-IN" if lang.lower() == "english" else "ar-IN"

                profile_update_url = f"{base_url}/customer/web/profile"
                profile_update_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                profile_update_params = {"useTest": "true", "lang": lang_code}

                profile_response = await client.patch(
                    profile_update_url,
                    headers=profile_update_headers,
                    params=profile_update_params,
                    json=json.loads(encrypted_payload),
                )

                profile_status = profile_response.status_code
                self.logger.info(
                    f"[update_alfursan_date_of_birth] Profile update API response status: {profile_status}"
                )

                # Step 5: Check response (status_code == 200)
                if profile_status == 200:
                    self.logger.info("[update_alfursan_date_of_birth] Date of birth updated successfully")
                    return {"next_action": "Tell the user Your DOB has been updated successfully"}
                else:
                    self.logger.error(f"[update_alfursan_date_of_birth] Profile update API failed: {profile_status}")
                    return {"next_action": "Failed to update your date of birth. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan_date_of_birth] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while updating your date of birth. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan_date_of_birth] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while updating your date of birth. Please try again."}

    async def update_nationality(self, thread_id: str, session_data: dict, country_code: str, lang: str) -> dict:
        """
        Update the nationality in Alfursan profile.

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url, jwt_token
            country_code: Country code (e.g., USA, IN, SA)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info("[update_alfursan_nationality] Starting nationality update process")

        try:
            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info(
                f"[update_alfursan_nationality] Retrieved session variables - base_url: {base_url}, has_access_token: {bool(access_token)}, has_session_id: {bool(session_id)}, has_jwt_token: {bool(jwt_token)}"
            )

            if not all([access_token, session_id, base_url, jwt_token]):
                self.logger.error("[update_alfursan_nationality] Missing required session variables")
                return {"next_action": "Session information is missing. Please try again."}

            # Step 2: Build update nationality payload
            timestamp = int(time.time() * 1000)

            payload = {
                "data": {"nationality": country_code},
                "profile": {"country": country_code},
                "timestamp": timestamp,
            }

            self.logger.info(f"[update_alfursan_nationality] Built payload with country_code: {country_code}")

            # Step 3: Call encryption API to get encrypted payload
            self.logger.info("[update_alfursan_nationality] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(f"[update_alfursan_nationality] Encryption API response status: {encryption_status}")

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[update_alfursan_nationality] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[update_alfursan_nationality] Got encrypted payload")

                # Step 4: Call profile update API with encrypted payload
                self.logger.info("[update_alfursan_nationality] Calling profile update API")

                # Determine language code for API
                lang_code = "en-IN" if lang.lower() == "english" else "ar-IN"

                profile_update_url = f"{base_url}/customer/web/profile"
                profile_update_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                profile_update_params = {"useTest": "true", "lang": lang_code}

                profile_response = await client.patch(
                    profile_update_url,
                    headers=profile_update_headers,
                    params=profile_update_params,
                    json=json.loads(encrypted_payload),
                )

                profile_status = profile_response.status_code
                self.logger.info(f"[update_alfursan_nationality] Profile update API response status: {profile_status}")

                # Step 5: Check response and return appropriate message
                if profile_status in [200, 201]:
                    self.logger.info("[update_alfursan_nationality] Nationality updated successfully")
                    return {"next_action": "Tell the user Your nationality has been updated successfully."}
                else:
                    self.logger.error(f"[update_alfursan_nationality] Profile update API failed: {profile_status}")
                    return {"next_action": "Failed to update your nationality. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan_nationality] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while updating your nationality. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan_nationality] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while updating your nationality. Please try again."}

    async def update_phone_number_with_otp(
        self, thread_id: str, session_data: dict, phone_number: str, otp: str, lang: str = "English"
    ) -> dict:
        """Service function to update Alfursan phone number with OTP verification.

        This function follows a different workflow than passport/DOB updates:
        1. Get session variables (access_token, session_id, base_url, jwt_token)
        2. Clean phone number (remove spaces and dashes)
        3. Build OTP verification payload
        4. Call encryption API to get encrypted payload
        5. Call OTP update API (POST to /customer/web/otp/update)
        6. Check response and return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            phone_number: The new phone number to update
            otp: OTP code for verification
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info(
            f"[update_alfursan_phone_number] Starting for thread {thread_id}, phone_number: {phone_number}, lang: {lang}"
        )

        try:
            store = get_store()

            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info("[update_alfursan_phone_number] Retrieved session variables")

            # Check if required session variables are available
            if not access_token or not session_id or not base_url:
                self.logger.error("[update_alfursan_phone_number] Missing required session variables")
                return {"next_action": "Unable to update phone number. Please ensure you are logged in."}

            # Step 2: Clean phone number - remove spaces and dashes
            cleaned_phone_number = phone_number.replace(" ", "").replace("-", "")
            self.logger.info("[update_alfursan_phone_number] Cleaned phone number")

            # Step 3: Build OTP verification payload
            payload = {"code": otp, "flow": "forceProfileUpdate", "identifier": cleaned_phone_number, "realm": "sms"}

            self.logger.info("[update_alfursan_phone_number] Built OTP verification payload")

            # Step 4: Call encryption API to get encrypted payload
            self.logger.info("[update_alfursan_phone_number] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(f"[update_alfursan_phone_number] Encryption API response status: {encryption_status}")

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[update_alfursan_phone_number] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[update_alfursan_phone_number] Got encrypted payload")

                # Step 5: Call OTP update API with encrypted payload
                self.logger.info("[update_alfursan_phone_number] Calling OTP update API")

                # Determine language code for API
                # lang_code = "en-IN" if lang.lower() == "english" else "ar-IN"
                lang_code = "en-IN"

                otp_update_url = f"{base_url}/customer/web/otp/update"
                otp_update_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                otp_update_params = {"useTest": "true", "lang": lang_code}

                otp_response = await client.post(
                    otp_update_url,
                    headers=otp_update_headers,
                    params=otp_update_params,
                    json=json.loads(encrypted_payload),
                )

                otp_status = otp_response.status_code
                self.logger.info(f"[update_alfursan_phone_number] OTP update API response status: {otp_status}")

                # Step 6: Check response and return appropriate message
                if otp_status in [200, 201]:
                    self.logger.info("[update_alfursan_phone_number] Phone number updated successfully")
                    return {"next_action": "Your phone number has been updated"}
                else:
                    self.logger.error(f"[update_alfursan_phone_number] OTP update API failed: {otp_status}")
                    return {"next_action": "Failed to update your phone number. Please verify the OTP and try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan_phone_number] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while updating your phone number. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan_phone_number] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while updating your phone number. Please try again."}

    async def update_email_with_otp(
        self, thread_id: str, session_data: dict, email: str, otp: str, lang: str = "English"
    ) -> dict:
        """Service function to update Alfursan email with OTP verification.

        This function follows the same workflow as phone number update:
        1. Get session variables (access_token, session_id, base_url, jwt_token)
        2. Build OTP verification payload with email
        3. Call encryption API to get encrypted payload
        4. Call OTP update API (POST to /customer/web/otp/update)
        5. Check response and return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            email: The new email address to update
            otp: OTP code for verification
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info(f"[update_alfursan_email] Starting for thread {thread_id}, email: {email}, lang: {lang}")

        try:
            store = get_store()

            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info("[update_alfursan_email] Retrieved session variables")

            # Check if required session variables are available
            if not access_token or not session_id or not base_url:
                self.logger.error("[update_alfursan_email] Missing required session variables")
                return {"next_action": "Unable to update email. Please ensure you are logged in."}

            # Step 2: Build OTP verification payload with email
            payload = {"code": otp, "flow": "forceProfileUpdate", "identifier": email, "realm": "email"}

            self.logger.info("[update_alfursan_email] Built OTP verification payload")

            # Step 3: Call encryption API to get encrypted payload
            self.logger.info("[update_alfursan_email] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(f"[update_alfursan_email] Encryption API response status: {encryption_status}")

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[update_alfursan_email] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[update_alfursan_email] Got encrypted payload")

                # Step 4: Call OTP update API with encrypted payload
                self.logger.info("[update_alfursan_email] Calling OTP update API")

                otp_update_url = f"{base_url}/customer/web/otp/update"
                otp_update_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                otp_update_params = {"useTest": "true", "lang": "en-IN"}

                otp_response = await client.post(
                    otp_update_url,
                    headers=otp_update_headers,
                    params=otp_update_params,
                    json=json.loads(encrypted_payload),
                )

                otp_status = otp_response.status_code
                self.logger.info(f"[update_alfursan_email] OTP update API response status: {otp_status}")

                # Step 5: Check response and return appropriate message
                if otp_status in [200, 201]:
                    self.logger.info("[update_alfursan_email] Email updated successfully")
                    return {"next_action": "Your email has been updated"}
                else:
                    self.logger.error(f"[update_alfursan_email] OTP update API failed: {otp_status}")
                    return {"next_action": "Failed to update your email. Please verify the OTP and try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[update_alfursan_email] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while updating your email. Please try again."}

        except Exception as e:
            self.logger.error(f"[update_alfursan_email] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while updating your email. Please try again."}

    async def send_email_otp(self, thread_id: str, session_data: dict, email: str, lang: str = "English") -> dict:
        """Service function to send OTP to email for Alfursan profile update.

        This function sends an OTP code to the provided email address:
        1. Get session variables (access_token, session_id, base_url, jwt_token)
        2. Build payload with email and language
        3. Call encryption API to get encrypted payload
        4. Call send OTP API (POST to /customer/web/otp/send-code)
        5. Check response and return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            email: The email address to send OTP to
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info(f"[send_email_otp] Starting for thread {thread_id}, email: {email}, lang: {lang}")

        try:
            store = get_store()

            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info("[send_email_otp] Retrieved session variables")

            # Check if required session variables are available
            if not access_token or not session_id or not base_url:
                self.logger.error("[send_email_otp] Missing required session variables")
                return {"next_action": "Unable to send OTP. Please ensure you are logged in."}

            payload = {"email": email, "lang": "en-IN"}

            self.logger.info("[send_email_otp] Built send OTP payload")

            # Step 3: Call encryption API to get encrypted payload
            self.logger.info("[send_email_otp] Calling encryption API")

            encryption_headers = {"Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=30.0) as client:
                encryption_response = await client.post(self.encryption_url, headers=encryption_headers, json=payload)

                encryption_status = encryption_response.status_code
                self.logger.info(f"[send_email_otp] Encryption API response status: {encryption_status}")

                if encryption_status not in [200, 201]:
                    self.logger.error(f"[send_email_otp] Encryption API failed: {encryption_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                # Get encrypted payload from response body
                encrypted_payload = encryption_response.text

                self.logger.info("[send_email_otp] Got encrypted payload")

                # Step 4: Call send OTP API with encrypted payload
                self.logger.info("[send_email_otp] Calling send OTP API")

                send_otp_url = f"{base_url}/customer/web/otp/send-code"
                send_otp_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                send_otp_params = {"useTest": "true", "lang": "en-IN"}

                otp_response = await client.post(
                    send_otp_url, headers=send_otp_headers, params=send_otp_params, json=json.loads(encrypted_payload)
                )

                otp_status = otp_response.status_code
                self.logger.info(f"[send_email_otp] Send OTP API response status: {otp_status}")

                # Step 5: Check response and return appropriate message
                if otp_status == 201:
                    self.logger.info("[send_email_otp] OTP sent successfully")
                    return {"next_action": "OTP has been sent to your email."}
                else:
                    self.logger.error(f"[send_email_otp] Send OTP API failed: {otp_status}")
                    return {"next_action": "Failed to send OTP. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[send_email_otp] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while sending OTP. Please try again."}

        except Exception as e:
            self.logger.error(f"[send_email_otp] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while sending OTP. Please try again."}

    async def send_phone_otp(self, thread_id: str, session_data: dict, phone_number: str, lang: str) -> dict:
        """
        Send OTP to phone number for Alfursan profile update.

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url, jwt_token
            phone_number: Phone number to send OTP to
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info("[send_phone_otp] Starting send phone OTP process")

        try:
            # Step 1: Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            jwt_token = session_data.get("jwt_token", "")

            self.logger.info(
                f"[send_phone_otp] Retrieved session variables - base_url: {base_url}, has_access_token: {bool(access_token)}, has_session_id: {bool(session_id)}, has_jwt_token: {bool(jwt_token)}"
            )

            # Clean phone number - remove spaces and hyphens
            clean_phone = phone_number.replace(" ", "").replace("-", "")
            self.logger.info(f"[send_phone_otp] Cleaned phone number: {clean_phone}")

            # Step 2: Determine language code
            lang_code = "en-IN" if lang.lower() == "english" else "ar-IN"
            self.logger.info(f"[send_phone_otp] Using language code: {lang_code}")

            # Step 3: Build send OTP payload
            send_otp_payload = {"lang": lang_code, "phoneNumber": clean_phone}

            self.logger.info(f"[send_phone_otp] Send OTP payload: {send_otp_payload}")

            # Call encryption API and send OTP API
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Step 3a: Call encryption API
                self.logger.info("[send_phone_otp] Calling encryption API")

                encrypt_response = await client.post(
                    self.encryption_url, json=send_otp_payload, headers={"Content-Type": "application/json"}
                )

                encrypt_status = encrypt_response.status_code
                self.logger.info(f"[send_phone_otp] Encryption API response status: {encrypt_status}")

                if encrypt_status != 200:
                    self.logger.error(f"[send_phone_otp] Encryption API failed: {encrypt_status}")
                    return {"next_action": "Failed to process your request. Please try again."}

                encrypted_payload = encrypt_response.text
                self.logger.info("[send_phone_otp] Successfully encrypted payload")

                # Step 4: Call send OTP API
                self.logger.info("[send_phone_otp] Calling send OTP API")

                send_otp_url = f"{base_url}/customer/web/otp/send-code"
                send_otp_headers = {
                    "saa-session-id": session_id,
                    "idToken": jwt_token,
                    "Authorization": f"Bearer {access_token}",
                    "X-Api-Version": "2",
                    "Content-Type": "application/json",
                }

                send_otp_params = {"useTest": "true", "lang": lang_code}

                otp_response = await client.post(
                    send_otp_url, headers=send_otp_headers, params=send_otp_params, json=json.loads(encrypted_payload)
                )

                otp_status = otp_response.status_code
                self.logger.info(f"[send_phone_otp] Send OTP API response status: {otp_status}")

                # Step 5: Check response and return appropriate message
                if otp_status == 201:
                    self.logger.info("[send_phone_otp] OTP sent successfully")
                    return {"next_action": "Tell the user that the OTP has been sent to the provided phone number"}
                else:
                    self.logger.error(f"[send_phone_otp] Send OTP API failed: {otp_status}")
                    return {"next_action": "Failed to send OTP. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[send_phone_otp] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while sending OTP. Please try again."}

        except Exception as e:
            self.logger.error(f"[send_phone_otp] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while sending OTP. Please try again."}

    async def hotel_recommendations(
        self, thread_id: str, session_data: dict, city_names: str, landmark: str = None, lang: str = "English"
    ) -> dict:
        """
        Get hotel recommendations for specified cities.

        Args:
            thread_id: Thread ID
            session_data: Session data
            city_names: JSON string of city names list
            landmark: Optional nearby landmark
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with card_widget and hotel_list
        """
        self.logger.info("[hotel_recommendations] Starting hotel recommendations process")
        self.logger.info(f"[hotel_recommendations] city_names: {city_names}, landmark: {landmark}, lang: {lang}")

        try:
            # Parse city names from JSON
            city_names_list = json.loads(city_names)
            self.logger.info(f"[hotel_recommendations] Parsed {len(city_names_list)} cities")

            # Build check-in/check-out dates
            check_in_date = datetime.now().strftime("%Y-%m-%d")
            check_out_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

            lang_code = "en" if lang.lower() == "english" else "ar"

            # Iteration 1: Get hotel results for each city
            all_hotel_results = []

            async with httpx.AsyncClient(timeout=60.0) as client:
                for city_name in city_names_list:
                    # Build search query
                    query = f"Top hotels {'nearby ' + landmark + ' ' if landmark else ''}in {city_name}"

                    self.logger.info(f"[hotel_recommendations] Searching hotels for: {query}")

                    # Call SerpAPI for hotel search
                    response = await client.get(
                        "https://serpapi.com/search.json",
                        params={
                            "engine": "google_hotels",
                            "hl": lang_code,
                            "currency": "SAR",
                            "check_in_date": check_in_date,
                            "check_out_date": check_out_date,
                            "api_key": SERPAPI_KEY,
                            "q": query,
                        },
                    )

                    if response.status_code == 200:
                        result = response.json()
                        all_hotel_results.append((city_name, result))
                    else:
                        self.logger.error(
                            f"[hotel_recommendations] Failed to fetch hotels for {city_name}: {response.status_code}"
                        )

                self.logger.info(f"[hotel_recommendations] Fetched results for {len(all_hotel_results)} cities")

                # Filter and sample hotels
                hotel_options = []
                city_names_expanded = []
                all_api_requests = []

                for city_name, result in all_hotel_results:
                    properties = result.get("properties", [])

                    # Filter hotels with description
                    hotels = [p for p in properties if p.get("type") == "hotel" and "description" in p]

                    # Sample up to 5 hotels
                    num_samples = min(len(hotels), 5)
                    sampled_hotels = random.sample(hotels, num_samples) if num_samples > 0 else []

                    self.logger.info(
                        f"[hotel_recommendations] Found {len(hotels)} hotels in {city_name}, sampled {num_samples}"
                    )

                    hotel_options.extend(sampled_hotels)
                    city_names_expanded.extend([city_name] * num_samples)

                # Iteration 2: Get property details for each hotel
                property_details = []

                for hotel in hotel_options:
                    property_token = hotel.get("property_token")
                    if not property_token:
                        continue

                    # Call SerpAPI for property details
                    detail_response = await client.get(
                        "https://serpapi.com/search.json",
                        params={"api_key": SERPAPI_KEY, "property_token": property_token},
                    )

                    if detail_response.status_code == 200:
                        property_details.append(detail_response.json())
                    else:
                        property_details.append({})

                self.logger.info(f"[hotel_recommendations] Collected {len(property_details)} property details")

                # Build hotel list
                hotel_list = []
                for idx, hotel in enumerate(hotel_options):
                    if idx >= len(property_details):
                        break

                    property_detail = property_details[idx]

                    hotel_item = {
                        "id": hotel.get("property_token", ""),
                        "name": hotel.get("name", "N/A"),
                        "address": property_detail.get("address", "N/A"),
                        "details": hotel.get("description", "N/A"),
                        "city_name": city_names_expanded[idx] if idx < len(city_names_expanded) else "N/A",
                        "rating": hotel.get("overall_rating", 0),
                        "price": {
                            "currency": "SAR",
                            "amount": hotel.get("rate_per_night", {}).get("extracted_lowest", 0),
                        },
                        "amenities": hotel.get("amenities", []),
                        "hotel_image_url": "",
                    }

                    # Get random hotel image if available
                    images = hotel.get("images", [])
                    if images:
                        random_image = random.choice(images)
                        hotel_item["hotel_image_url"] = random_image.get("original_image", "")

                    hotel_list.append(hotel_item)

                self.logger.info(f"[hotel_recommendations] Built hotel list with {len(hotel_list)} hotels")

                # Build card widget
                card_widget = card_widgets_service.hotel_recommendations_card_widget(
                    hotel_list=hotel_list, city_names=city_names_list, landmark=landmark, lang=lang
                )

                self.logger.info("[hotel_recommendations] Card widget created")

                return {"card_widget": card_widget, "hotel_list": hotel_list}

        except json.JSONDecodeError as e:
            self.logger.error(f"[hotel_recommendations] JSON decode error: {e}")
            self.logger.error(traceback.format_exc())
            return {"card_widget": {}, "hotel_list": []}

        except httpx.HTTPError as e:
            self.logger.error(f"[hotel_recommendations] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"card_widget": {}, "hotel_list": []}

        except Exception as e:
            self.logger.error(f"[hotel_recommendations] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"card_widget": {}, "hotel_list": []}

    # ==========================================================================
    # GET ALFURSAN ID METHOD
    # ==========================================================================

    async def get_alfursan_id(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """
        Retrieve user's Alfursan ID.

        Workflow:
        1. Get alfursan_id from session
        2. If alfursan_id exists and not empty:
           - Return success message with alfursan ID
        3. If alfursan_id is empty:
           - Call helper function to get phone number
           - Fetch phone codes and generate card widget
           - Return next action instruction with card widget

        Args:
            thread_id: Thread ID
            session_data: Session data containing alfursan_id
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if applicable)
        """
        self.logger.info("[get_alfursan_id] Starting Alfursan ID retrieval")

        try:
            # Get alfursan_id from session
            alfursan_id = session_data.get("alfursan_id", "")
            self.logger.info(f"[get_alfursan_id] alfursan_id from session: {alfursan_id}")

            # Check if alfursan_id exists and is not empty
            if alfursan_id and alfursan_id.strip():
                self.logger.info(f"[get_alfursan_id] Alfursan ID found: {alfursan_id}")
                return {
                    "next_action": f"Tell user that We found your account linked to this alfursan account {alfursan_id}",
                    "alfursan_id": alfursan_id,
                }

            # alfursan_id is empty - need to get phone number
            self.logger.info("[get_alfursan_id] Alfursan ID not found, initiating phone number collection")

            # Call helper function to get phone number card widget
            card_widget = await self._get_phone_number_for_alfursan_id(
                thread_id=thread_id, session_data=session_data, lang=lang
            )

            if card_widget:
                self.logger.info("[get_alfursan_id] Card widget generated successfully")

                # Return next action instruction with card widget
                return {
                    "next_action": "Follow these steps:\n\nStep 1: Send OTP to retrieve Alfursan ID - call send_otp_for_alfursan tool to send OTP to retrieve Alfursan ID\n\nStep 2: Verify OTP to retrieve Alfursan ID - call verify_otp_for_alfursan tool to verify OTP and retrieve Alfursan ID",
                    "card_widget": card_widget,
                }
            else:
                return {"next_action": "Failed to generate phone number form. Please try again."}

        except Exception as e:
            self.logger.error(f"[get_alfursan_id] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while retrieving Alfursan ID. Please try again."}

    async def send_otp_for_alfursan(
        self, thread_id: str, session_data: dict, phone_number: str, lang: str = "English"
    ) -> dict:
        """
        Send OTP to retrieve Alfursan ID.

        Workflow:
        1. Get session_id, access_token, base_url from session
        2. Check if base_url is not empty:
           - If empty: Return instruction to call session_initialisation tool
        3. Make POST request to /customer/virtual-agent/otp/crm/send
        4. Check if status code == 201:
           - If TRUE: Generate OTP card widget, store phone_number, return card_widget
           - If FALSE: End (error case)

        Args:
            thread_id: Thread ID
            session_data: Session data containing session_id, access_token, base_url
            phone_number: Phone number to send OTP to
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if applicable)
        """
        self.logger.info("[send_otp_for_alfursan] Starting send OTP for Alfursan")
        self.logger.info(f"[send_otp_for_alfursan] phone_number: {phone_number}, lang: {lang}")

        try:
            store = get_store()

            # Get session variables
            session_id = session_data.get("session_id", "")
            access_token = session_data.get("access_token", "")
            base_url = session_data.get("base_url", "")

            self.logger.info(f"[send_otp_for_alfursan] base_url: {base_url}")

            # Make POST request to send OTP
            url = f"{base_url}/customer/virtual-agent/otp/crm/send"

            headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
            }

            body = {"getOtpBy": "phoneNumber", "phoneNumber": phone_number}

            self.logger.info(f"[send_otp_for_alfursan] Making POST request to: {url}")

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=body)
                status_code = response.status_code

                self.logger.info(f"[send_otp_for_alfursan] API response status: {status_code}")

                # Check if status code == 201
                if status_code == 201:
                    self.logger.info("[send_otp_for_alfursan] OTP sent successfully")

                    # Generate card widget for OTP input
                    card_widget = card_widgets_service.alfursan_otp_form_card_widget(
                        phone_number=phone_number, lang=lang
                    )

                    # Store phone number in session (needed for verify_otp)
                    session_data["phoneNumber"] = phone_number
                    await set_session(store, thread_id, session_data)

                    self.logger.info("[send_otp_for_alfursan] Card widget created and phone number stored")

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = f"رائع! للمتابعة، يرجى إدخال رمز التحقق المكوّن من 6 أرقام والذي تم إرساله إلى رقمك {phone_number}."
                    else:
                        voice_summary = f"Great! To proceed, please enter the 6-digit verification code that was sent to your number {phone_number}."

                    # Return next action with card widget
                    return {
                        "next_action": f"OTP has been sent to {phone_number}. Please ask the user to provide the 6-digit OTP code, then call verify_otp_for_alfursan tool to verify and retrieve Alfursan ID",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }
                else:
                    # API call failed
                    self.logger.error(f"[send_otp_for_alfursan] API failed with status: {status_code}")
                    response_text = response.text
                    self.logger.error(f"[send_otp_for_alfursan] Error response: {response_text}")
                    return {"next_action": f"Failed to send OTP. Error: {response_text}"}

        except httpx.HTTPError as e:
            self.logger.error(f"[send_otp_for_alfursan] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": f"An error occurred while sending OTP: {e}"}
        except Exception as e:
            self.logger.error(f"[send_otp_for_alfursan] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while sending OTP. Please try again."}

    async def _get_phone_number_for_alfursan_id(self, thread_id: str, session_data: dict, lang: str = "English") -> str:
        """
        Helper function: Get phone number card widget for Alfursan ID retrieval.

        This is the implementation of "get phone number for fetching alfursan ID" workflow.

        Workflow:
        1. Get redirection_base_url from session
        2. Call GetCountriesList API to get phone codes
        3. Generate card widget for phone number input
        4. Return card widget as JSON string

        Args:
            thread_id: Thread ID
            session_data: Session data containing redirection_base_url
            lang: Language (English or Arabic)

        Returns:
            str: Card widget JSON string or None on error
        """
        self.logger.info("[_get_phone_number_for_alfursan_id] Starting phone number card generation")

        try:
            # Get redirection_base_url from session
            redirection_base_url = session_data.get("redirection_base_url", "")
            self.logger.info(f"[_get_phone_number_for_alfursan_id] redirection_base_url: {redirection_base_url}")

            if not redirection_base_url:
                self.logger.error("[_get_phone_number_for_alfursan_id] Missing redirection_base_url")
                return None

            # Call GetCountriesList API to get phone codes
            async with httpx.AsyncClient(timeout=30.0) as client:
                countries_response = await client.get(
                    f"{redirection_base_url}/api/Common/GetCountriesList",
                    params={"theme": "Green", "lang": "en-SA"},
                    headers={"Content-Type": "application/json"},
                )

                if countries_response.status_code != 200:
                    self.logger.error(
                        f"[_get_phone_number_for_alfursan_id] Failed to fetch countries: {countries_response.status_code}"
                    )
                    return None

                countries = countries_response.json()
                phone_codes = [country.get("code") for country in countries if country.get("code")]
                self.logger.info(f"[_get_phone_number_for_alfursan_id] Fetched {len(phone_codes)} phone codes")

                # Generate card widget for phone number input
                card_widget = card_widgets_service.alfursan_id_phone_number_card_widget(
                    phone_codes=phone_codes, lang=lang
                )

                self.logger.info("[_get_phone_number_for_alfursan_id] Card widget generated successfully")

                return card_widget

        except httpx.HTTPError as e:
            self.logger.error(f"[_get_phone_number_for_alfursan_id] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return None

        except Exception as e:
            self.logger.error(f"[_get_phone_number_for_alfursan_id] Error: {e}")
            self.logger.error(traceback.format_exc())
            return None

    # ==========================================================================
    # EMD TICKET INQUIRY METHODS
    # ==========================================================================

    async def get_phone_number_for_emd(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """
        Step 1: Collect phone number for EMD ticket inquiry.

        Workflow:
        1. Get redirection_base_url from session
        2. Call GetCountriesList API to get phone codes
        3. Generate card widget for phone number input
        4. Return card widget and next action instruction

        Args:
            thread_id: Thread ID
            session_data: Session data containing redirection_base_url
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        self.logger.info(f"[get_phone_number_for_emd] Starting EMD phone number collection and lang: {lang}")

        try:
            # Get redirection_base_url from session
            redirection_base_url = session_data.get("redirection_base_url", "")
            self.logger.info(f"[get_phone_number_for_emd] redirection_base_url: {redirection_base_url}")
            # Call GetCountriesList API to get phone codes
            async with httpx.AsyncClient(timeout=30.0) as client:
                countries_response = await client.get(
                    f"{redirection_base_url}/api/Common/GetCountriesList",
                    params={"theme": "Green", "lang": "en-SA"},
                    headers={"Content-Type": "application/json"},
                )

                if countries_response.status_code != 200:
                    self.logger.error(
                        f"[get_phone_number_for_emd] Failed to fetch countries: {countries_response.status_code}"
                    )
                    return {"next_action": "Failed to fetch phone codes. Please try again."}

                countries = countries_response.json()
                phone_codes = [country.get("code") for country in countries if country.get("code")]
                self.logger.info(f"[get_phone_number_for_emd] Fetched {len(phone_codes)} phone codes")

                # Generate card widget for phone number input
                card_widget = card_widgets_service.emd_phone_number_card_widget(phone_codes=phone_codes, lang=lang)

                self.logger.info("[get_phone_number_for_emd] Card widget created")

                # Return card widget and next action instruction
                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "أحتاج فقط إلى رقم الهاتف المرتبط بمعرف الفرسان الخاص بك للعثور على حسابك. الرجاء إدخال رقمك مع رمز الدولة أدناه."
                else:
                    voice_summary = "I just need the phone number linked to your AlFursan ID to find your account. Please enter your number with country code below."

                return {
                    "next_action": "Ask the user to provide their phone number. Once the user provides the phone number, proceed with calling send_otp_for_emd tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

        except httpx.HTTPError as e:
            self.logger.error(f"[get_phone_number_for_emd] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred. Please try again."}

        except Exception as e:
            self.logger.error(f"[get_phone_number_for_emd] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred. Please try again."}

    async def send_otp_for_emd(
        self, thread_id: str, session_data: dict, phone_number: str, lang: str = "English"
    ) -> dict:
        """
        Step 2: Send OTP to phone number for EMD inquiry.

        Workflow:
        1. Get session variables (access_token, session_id, base_url)
        2. Clean phone number (remove spaces and dashes)
        3. Call POST /customer/virtual-agent/otp/crm/send
        4. If successful, store phoneNumber and vToken in session, generate OTP card widget
        5. Return card widget and next action instruction

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url
            phone_number: Phone number to send OTP to
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if successful)
        """
        self.logger.info(f"[send_otp_for_emd] Starting OTP send for phone: {phone_number}")

        try:
            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            self.logger.info("[send_otp_for_emd] Retrieved session variables")

            # Clean phone number - remove spaces and dashes
            cleaned_phone = phone_number.replace(" ", "").replace("-", "")
            self.logger.info("[send_otp_for_emd] Cleaned phone number")

            # Call send OTP API
            async with httpx.AsyncClient(timeout=30.0) as client:
                send_otp_payload = {"getOtpBy": "phoneNumber", "phoneNumber": cleaned_phone}

                send_otp_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                }

                otp_response = await client.post(
                    f"{base_url}/customer/virtual-agent/otp/crm/send", headers=send_otp_headers, json=send_otp_payload
                )

                otp_status = otp_response.status_code
                self.logger.info(f"[send_otp_for_emd] Send OTP API response status: {otp_status}")

                if otp_status == 201:
                    # Store phoneNumber and vToken in session
                    store = get_store()
                    session_data["phoneNumber"] = cleaned_phone

                    # Store vToken from response if available
                    try:
                        response_data = otp_response.json()
                        if "vToken" in response_data:
                            session_data["vToken"] = response_data["vToken"]
                            self.logger.info("[send_otp_for_emd] Stored vToken in session")
                    except Exception as e:
                        self.logger.warning(f"[send_otp_for_emd] Could not extract vToken: {e}")

                    await set_session(store, thread_id, session_data)

                    self.logger.info("[send_otp_for_emd] Phone number and vToken stored in session")

                    # Generate OTP input card widget
                    card_widget = card_widgets_service.emd_otp_card_widget(phone_number=cleaned_phone, lang=lang)

                    self.logger.info("[send_otp_for_emd] OTP card widget created")

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = f"رائع! للمتابعة، يرجى إدخال رمز التحقق المكوّن من 6 أرقام والذي تم إرساله إلى رقمك {cleaned_phone}."
                    else:
                        voice_summary = f"Great! To proceed, please enter the 6-digit verification code that was sent to your number {cleaned_phone}."

                    # Return card widget and next action (don't store card widget in session)
                    return {
                        "next_action": "Ask the user to enter the OTP. Once the user provides the OTP, proceed with calling verify_phone_for_emd tool.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }
                else:
                    self.logger.error(f"[send_otp_for_emd] Failed to send OTP: {otp_status}")
                    return {"next_action": "Failed to send OTP. Please try again."}

        except httpx.HTTPError as e:
            self.logger.error(f"[send_otp_for_emd] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while sending OTP. Please try again."}

        except Exception as e:
            self.logger.error(f"[send_otp_for_emd] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while sending OTP. Please try again."}

    async def verify_phone_for_emd(self, thread_id: str, session_data: dict, otp: str, lang: str = "English") -> dict:
        """
        Step 3: Verify OTP for EMD ticket inquiry.

        Workflow:
        1. Get session variables (access_token, session_id, base_url, vToken)
        2. Call POST /customer/virtual-agent/otp/login with OTP
        3. If successful, return success message and next action
        4. If failed, return failure message

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url, vToken
            otp: OTP code entered by user
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action
        """
        self.logger.info("[verify_phone_for_emd] Starting OTP verification")

        try:
            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            vToken = session_data.get("vToken", "")

            self.logger.info("[verify_phone_for_emd] Retrieved session variables")

            # Call OTP verification API
            async with httpx.AsyncClient(timeout=30.0) as client:
                verify_payload = {"vToken": vToken, "code": otp}

                verify_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                }

                verify_response = await client.post(
                    f"{base_url}/customer/virtual-agent/otp/login", headers=verify_headers, json=verify_payload
                )

                verify_status = verify_response.status_code
                self.logger.info(f"[verify_phone_for_emd] Verify OTP API response status: {verify_status}")

                if verify_status == 201:
                    self.logger.info("[verify_phone_for_emd] OTP verification successful")

                    # Determine success message based on language
                    if lang.lower() == "arabic":
                        success_msg = "تم التحقق بنجاح! كل شيء جاهز. 👏"
                    else:
                        success_msg = "You're all set! Verification successful. 👏"

                    return {"next_action": f"{success_msg} Now call ticket_emd tool to fetch EMD ticket details"}
                else:
                    self.logger.error(f"[verify_phone_for_emd] OTP verification failed: {verify_status}")

                    # Determine failure message based on language
                    if lang.lower() == "arabic":
                        failure_msg = "عذرًا! فشل التحقق. 😕"
                    else:
                        failure_msg = "Oops! Verification failed. 😕"

                    return {"next_action": failure_msg}

        except httpx.HTTPError as e:
            self.logger.error(f"[verify_phone_for_emd] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while verifying OTP. Please try again."}

        except Exception as e:
            self.logger.error(f"[verify_phone_for_emd] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while verifying OTP. Please try again."}

    async def ticket_emd(self, thread_id: str, session_data: dict, phone_number: str, lang: str = "English") -> dict:
        """
        Step 4: Fetch EMD ticket details after verification.

        Workflow:
        1. Get session variables (access_token, session_id, base_url)
        2. Call POST /purchase/webservice/retrieve-emd-eticket/by-phone-number
        3. Parse response to extract voucher details
        4. Generate card widget with voucher list or "not found" message
        5. Return card widget and next action

        Args:
            thread_id: Thread ID
            session_data: Session data containing access_token, session_id, base_url
            phone_number: Phone number to fetch EMD tickets for
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if applicable)
        """
        self.logger.info(f"[ticket_emd] Starting EMD ticket fetch for phone: {phone_number}")

        try:
            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            self.logger.info("[ticket_emd] Retrieved session variables")

            # Call EMD ticket retrieval API
            async with httpx.AsyncClient(timeout=60.0) as client:
                ticket_payload = {"phoneNumber": phone_number}

                ticket_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "x-api-version": "2",
                    "Authorization": f"Bearer {access_token}",
                }

                ticket_response = await client.post(
                    f"{base_url}/purchase/webservice/retrieve-emd-eticket/by-phone-number",
                    headers=ticket_headers,
                    params={"guestOfficeId": "JEDSV08SN"},
                    json=ticket_payload,
                )

                ticket_status = ticket_response.status_code
                self.logger.info(f"[ticket_emd] EMD ticket API response status: {ticket_status}")

                if ticket_status != 200:
                    self.logger.error(f"[ticket_emd] Failed to fetch EMD tickets: {ticket_status}")
                    return {"next_action": "Failed to fetch EMD tickets. Please try again."}

                # Parse response
                response_data = ticket_response.json()
                self.logger.info("[ticket_emd] Received EMD ticket response")

                # Use card_widgets_service to generate the card widget
                # The service will handle parsing and formatting
                card_widget = card_widgets_service.emd_vouchers_card_widget(response_data=response_data, lang=lang)

                self.logger.info("[ticket_emd] EMD vouchers card widget created")

                # Generate response message with voucher details
                vouchers = self._parse_emd_response(response_data)

                if not vouchers:
                    # Voice summary for no vouchers found
                    if lang.lower() == "arabic":
                        voice_summary = "أنا آسف، لم أتمكن من العثور على أي قسيمة أو تذكرة إلكترونية مرتبطة برقمك."
                    else:
                        voice_summary = "I'm sorry, I couldn't find any voucher or e-ticket associated with your number."

                    return {
                        "next_action": "I'm sorry, I couldn't find any voucher or e-ticket associated with your number. 😕",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                # Voice summary for vouchers found
                if lang.lower() == "arabic":
                    voice_summary = "تم العثور على قسائم مرتبطة بحسابك. يرجى مراجعة الخيارات أدناه."
                else:
                    voice_summary = "Found vouchers associated with your account. Please review the options below."

                # Return card widget and next action
                return {
                    "next_action": "Found vouchers associated with your account. Please review the options below.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

        except httpx.HTTPError as e:
            self.logger.error(f"[ticket_emd] HTTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "A network error occurred while fetching EMD tickets. Please try again."}

        except Exception as e:
            self.logger.error(f"[ticket_emd] Error: {e}")
            self.logger.error(traceback.format_exc())
            return {"next_action": "An unexpected error occurred while fetching EMD tickets. Please try again."}

    def _parse_emd_response(self, response_data: dict) -> list:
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
            if (
                emd_data
                in ["ITEM/DATA NOT FOUND OR DATA NOT EXISTING", "RESPONSE TOO LONG - USE ADDITIONAL QUALIFIERS"]
                or isinstance(emd_data, dict)
                and "error" in emd_data
            ):
                emd_data = {}

            if (
                eticket_data
                in ["ITEM/DATA NOT FOUND OR DATA NOT EXISTING", "RESPONSE TOO LONG - USE ADDITIONAL QUALIFIERS"]
                or isinstance(eticket_data, dict)
                and "error" in eticket_data
            ):
                eticket_data = {}

            # Parse eticket data
            if isinstance(eticket_data, dict):
                for voucher_no, voucher_data in eticket_data.items():
                    voucher = self._extract_voucher_info(voucher_no, voucher_data)
                    if voucher:
                        result.append(voucher)

            # Parse EMD data
            if isinstance(emd_data, dict):
                for voucher_no, voucher_data in emd_data.items():
                    voucher = self._extract_voucher_info(voucher_no, voucher_data)
                    if voucher:
                        result.append(voucher)

            # Filter out expired vouchers and sort by expiry date
            result = self._filter_and_sort_vouchers(result)

            return result

        except Exception as e:
            self.logger.error(f"[_parse_emd_response] Error parsing EMD response: {e}")
            return []

    def _extract_voucher_info(self, voucher_no: str, voucher_data: dict) -> dict:
        """
        Extract voucher information from voucher data.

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
                amount_value = amount_entry.get("amount", "0")
                currency = amount_entry.get("currency", "")
                price = {"currency": currency, "amount": str(amount_value).replace(",", "")}
            else:
                price = {"currency": "", "amount": ""}

            # Get expiry date
            expiry_date = self._extract_expiry_date(doc_group)

            # Extract voucher ID (remove first 3 characters if present)
            voucher_id = voucher_no[3:] if len(voucher_no) > 3 else voucher_no

            return {
                "id": voucher_id,
                "voucherNo": voucher_id,
                "price": price,
                "expiryDate": expiry_date,
                "amount": price,  # For backward compatibility
            }

        except Exception as e:
            self.logger.error(f"[_extract_voucher_info] Error extracting voucher info: {e}")
            return None

    def _extract_expiry_date(self, doc_group: dict) -> str:
        """
        Extract expiry date from document group.

        Args:
            doc_group: Document group dictionary

        Returns:
            Formatted expiry date string or "Expiry date is unavailable"
        """
        try:
            doc_details_group = doc_group.get("docDetailsGroup", [])

            # Handle both list and single object
            if isinstance(doc_details_group, list):
                for doc in doc_details_group:
                    coupon_group = doc.get("couponGroup", {})
                    if isinstance(coupon_group, list):
                        coupon_group = coupon_group[0] if coupon_group else {}

                    validity_dates = coupon_group.get("validityDates", {})
                    if validity_dates:
                        date_details = validity_dates.get("dateAndTimeDetails", [])
                        if not isinstance(date_details, list):
                            date_details = [date_details]

                        expiry_detail = next((d for d in date_details if d.get("qualifier") == "A"), None)
                        if expiry_detail and "date" in expiry_detail:
                            return self._format_expiry_date(expiry_detail["date"])
            else:
                coupon_group = doc_details_group.get("couponGroup", {})
                if isinstance(coupon_group, list):
                    coupon_group = coupon_group[0] if coupon_group else {}

                validity_dates = coupon_group.get("validityDates", {})
                if validity_dates:
                    date_details = validity_dates.get("dateAndTimeDetails", [])
                    if not isinstance(date_details, list):
                        date_details = [date_details]

                    expiry_detail = next((d for d in date_details if d.get("qualifier") == "A"), None)
                    if expiry_detail and "date" in expiry_detail:
                        return self._format_expiry_date(expiry_detail["date"])

            return "Expiry date is unavailable"

        except Exception as e:
            self.logger.error(f"[_extract_expiry_date] Error: {e}")
            return "Expiry date is unavailable"

    def _format_expiry_date(self, date_str: str) -> str:
        """
        Format expiry date from DDMMYY to readable format.

        Args:
            date_str: Date string in DDMMYY format

        Returns:
            Formatted date string (DD Mon, YYYY) or original string
        """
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

        except Exception as e:
            self.logger.error(f"[_format_expiry_date] Error: {e}")
            return "Expiry date is unavailable"

    def _filter_and_sort_vouchers(self, vouchers: list) -> list:
        """
        Filter out expired vouchers and sort by expiry date.

        Args:
            vouchers: List of voucher dictionaries

        Returns:
            Filtered and sorted list of vouchers
        """
        try:
            # Filter out expired vouchers
            current_date = datetime.now()
            valid_vouchers = []

            for voucher in vouchers:
                expiry_str = voucher.get("expiryDate", "")
                if expiry_str == "Expiry date is unavailable":
                    valid_vouchers.append(voucher)
                    continue

                # Parse date (format: "DD Mon, YYYY")
                try:
                    expiry_date = datetime.strptime(expiry_str, "%d %b, %Y")
                    if expiry_date >= current_date:
                        valid_vouchers.append(voucher)
                except:
                    # If parsing fails, include the voucher anyway
                    valid_vouchers.append(voucher)

            # Sort by expiry date (unavailable dates go last)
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

        except Exception as e:
            self.logger.error(f"[_filter_and_sort_vouchers] Error: {e}")
            return vouchers

    # ==========================================================================
    # PRESENT ALFURSAN PROGRAM FORM
    # ==========================================================================


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
alfursan_service = AlfursanService()
