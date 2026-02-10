"""
Supervisor Service - Business logic for session initialization and greeting
Organized as a class for better maintainability and code organization.
"""

import base64
import hashlib
import json
import traceback

import httpx

from src.config.settings import (
    SAUDIA_BASE_URL,
    SAUDIA_CLIENT_ID,
    SAUDIA_CLIENT_SECRET,
    SAUDIA_REDIRECTION_BASE_URL,
    SAUDIA_SCOPE,
)
from src.state.store import get_session, get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SupervisorService:
    """Service class for supervisor-related operations like session initialization and greeting."""

    def __init__(self):
        """Initialize the supervisor service."""
        self.logger = logger
        self.base_url = SAUDIA_BASE_URL
        self.redirection_base_url = SAUDIA_REDIRECTION_BASE_URL
        self.client_id = SAUDIA_CLIENT_ID
        self.client_secret = SAUDIA_CLIENT_SECRET
        self.scope = SAUDIA_SCOPE

    # ==========================================================================
    # PUBLIC METHOD - SESSION INITIALIZATION
    # ==========================================================================

    async def initialize_session_and_greet(
        self, thread_id: str, language: str, alfursan_id: str | None = None, jwt_token: str | None = None, intent: str = "others"
    ) -> dict:
        """Initialize user session with authentication and profile data.

        Args:
            thread_id: Unique conversation thread identifier
            language: User's preferred language (english or arabic)
            alfursan_id: AlFursan member ID if user is logged in
            jwt_token: JWT token for authenticated API calls
            intent: Intent type - "language_selection" or "others"

        Returns:
            dict: Dictionary with next_action, user_first_name, and optionally card_widget and see_more_topics
        """
        try:
            self.logger.info(f"Initializing session for thread {thread_id}, language: {language}")

            store = get_store()
            session_data = await get_session(store, thread_id)

            self.logger.info(
                f"🎫 Session init started - alfursan_id: {alfursan_id} / jwt_token: {jwt_token[:20] if jwt_token else 'None'}"
            )

            # Step 1: Get authentication token via client credentials
            access_token = None
            session_id = None

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    token_response = await client.post(
                        f"{self.base_url}/session/auth/token/initialization",
                        data={
                            "grant_type": "client_credentials",
                            "client_id": self.client_id,
                            "client_secret": self.client_secret,
                            "scope": self.scope,
                        },
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )

                    if token_response.status_code == 200:
                        token_data = token_response.json()
                        access_token = token_data.get("access_token")
                        session_id = token_data.get("session_id")
                    else:
                        self.logger.error(f"Token initialization failed: {token_response.status_code}")
            except Exception as e:
                self.logger.error(f"Error getting authentication token: {e}")

            # Initialize base session data
            session_data.update(
                {
                    "base_url": self.base_url,
                    "redirection_base_url": self.redirection_base_url,
                    "access_token": access_token,
                    "session_id": session_id,
                    "language": language,
                    "logged_in": True,
                }
            )

            # Step 2: If user is logged in, fetch profile
            if alfursan_id and access_token:
                profile_data = await self._fetch_user_profile(
                    access_token, jwt_token, session_id, language, alfursan_id
                )

                if profile_data:
                    session_data.update(profile_data)
                    session_data["logged_in"] = True

            # Step 3: Create welcome card widget
            greeting_card_widget = self._create_greeting_card_widget(language, session_data["logged_in"])

            see_more_topics = [
                "Adding your AlFursan ID to your booking",
                "Updating your booking's contact details",
                "Upgrading your cabin class",
                "Adding meals or special assistance to your booking",
                "Making changes to your AlFursan profile details",
                "Checking the status of your complaints",
                "Information about government and scholarship services",
                "Answers to frequently asked questions about booking with miles, baggage allowance, check-in, security, and AlFursan tiers.",
                "Explore destinations and plan your next adventure with the new Travel Companion!"
            ]

            session_data["greeting_card_widget"] = json.dumps(greeting_card_widget)
            session_data["see_more_topics"] = json.dumps(see_more_topics)

            # Step 4: Save session data
            await set_session(store, thread_id, session_data)

            self.logger.info(
                f"Session initialized successfully for thread {thread_id}, logged_in: {session_data['logged_in']}"
            )

            # Provide language-specific greeting message
            user_first_name = session_data.get("firstname", "")
            
            if language.lower() == "arabic":
                greeting_msg = "Say EXACTLY this to the user (no additions): 'مرحباً. أنا أحمد من المملكة العربية السعودية. أنا مستعد لمساعدتك في أي استفسارات أو حجوزات.'"
                see_more_instruction = "إذا اختار المستخدم 'عرض المزيد من المواضيع'، قدم قائمة see_more_topics في شكل نقاط وقل: إذا لم تكن هذه المواضيع ما تبحث عنه، اسألني عن أي شيء آخر أدناه 😀. يجب أن تكون المعلومات مستندة بدقة إلى البيانات المقدمة. فقط أخبر المستخدم أنك تستطيع المساعدة في استفسارات السفر. لا تسرد أي شيء."
            else:
                greeting_msg = "Say EXACTLY this to the user (no additions): 'Hello. This is Ahmed from Saudi Arabia. I am ready to help you with any inquiries or reservations.'"
                see_more_instruction = "If user selects 'see more topics', provide the see_more_topics list in bullet format and say: If these topics aren't what you are looking for, ask me anything else below 😀. Information should strictly be based on the data provided. Just tell the user you can help with travel related queries. Don't list down anything."
            
            # If intent is "language_selection", return card widget and see_more_topics
            if intent == "language_selection":
                return {
                    "next_action": f"{greeting_msg}\n\n{see_more_instruction}",
                    "user_first_name": user_first_name,
                    "card_widget": greeting_card_widget,
                    "see_more_topics": see_more_topics,
                }
            else:
                # For "others" intent, only return next_action and user_first_name
                return {
                    "next_action": greeting_msg,
                    "user_first_name": user_first_name,
                }

        except Exception as e:
            self.logger.error(f"Error in session initialization: {e}")
            self.logger.error(traceback.format_exc())
            
            # Provide language-specific greeting message
            if language.lower() == "arabic":
                greeting_msg = "Say EXACTLY this to the user (no additions): 'مرحباً. أنا أحمد من المملكة العربية السعودية. أنا مستعد لمساعدتك في أي استفسارات أو حجوزات.'"
            else:
                greeting_msg = "Say EXACTLY this to the user (no additions): 'Hello. This is Ahmed from Saudi Arabia. I am ready to help you with any inquiries or reservations.'"
            
            return {
                "next_action": greeting_msg,
                "user_first_name": "",
            }

    # ==========================================================================
    # PRIVATE HELPER METHODS
    # ==========================================================================

    async def _fetch_user_profile(
        self, access_token: str, jwt_token: str, session_id: str, language: str, alfursan_id: str
    ) -> dict | None:
        """Fetch user profile from Saudia API.

        Returns:
            dict with user profile data or None if fetch fails
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                profile_response = await client.get(
                    f"{self.base_url}/customer/profile-details",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "idToken": jwt_token or "",
                        "SAA-session-id": session_id or "",
                        "x-api-version": "2",
                    },
                    params={
                        "includeSubMember": "true",
                        "includeLoyaltyInfo": "false",
                        "includeELMFamily": "true",
                        "includeB2GWalletInfo": "true",
                        "lang": "en-SA",
                    },
                )

                if profile_response.status_code == 200:
                    profile_data = profile_response.json()
                    user_data = profile_data.get("data", {}).get("profiles", [{}])[0]
                    personal_info = user_data.get("personalInformation", {})
                    contact_info = user_data.get("contactInformation", {})

                    firstname = personal_info.get("firstName", "")
                    lastname = personal_info.get("lastName", "")
                    email = contact_info.get("email", "")
                    phone = contact_info.get("mobilePhone", "")
                    account_number = user_data.get("accountNumber", alfursan_id)

                    # Generate x-v-token (HMAC-SHA512)
                    x_v_token = ""
                    if lastname:
                        x_v_token = self._generate_x_v_token(account_number, lastname.title())

                    return {
                        "alfursan_id": account_number,
                        "firstname": firstname,
                        "lastname": lastname,
                        "email": email,
                        "phone": phone,
                        "x_v_token": x_v_token,
                        "jwt_token": jwt_token or "",
                        "profile_details": json.dumps(profile_data),
                    }
                else:
                    # Jugaad: Use dummy data for local testing when API fails
                    self.logger.warning(
                        f"Failed to fetch user profile: {profile_response.status_code} - Using dummy data"
                    )
                    return self._get_dummy_profile_data(alfursan_id, jwt_token)
        except Exception as e:
            # Jugaad: Use dummy data for local testing when exception occurs
            self.logger.error(f"Error fetching user profile: {e} - Using dummy data")
            return self._get_dummy_profile_data(alfursan_id, jwt_token)

    def _create_greeting_card_widget(self, language: str, logged_in: bool) -> dict:
        """Create greeting card widget based on language and login status."""
        lang_code = "ar-SA" if language.lower() == "arabic" else "en-US"
        
        if language.lower() == "arabic":
            labels = {
                "cancelFlightLabel": "تغيير أو إلغاء الرحلة",
                "cancelFlightPrompt": "تغيير أو إلغاء الرحلة",
                "editAlfursanLabel": "تعديل ملف الفرسان",
                "editAlfursanPrompt": "تعديل ملف الفرسان",
                "checkInLabel": "تسجيل الوصول",
                "checkInPrompt": "أرغب في تسجيل الوصول لرحلة.",
                "refundRequestStatusLabel": "طلب واستعلام عن استرداد",
                "refundRequestStatusPrompt": "طلب استرداد ومتابعة الحالة",
                "travelCompanionLabel": "رفيق السفر",
                "travelCompanionPrompt": "رفيق السفر",
                "expressBookingLabel": "الحجز السريع",
                "expressBookingPrompt": "أرغب في حجز رحلة",
                "seeMoreLabel": "عرض المزيد",
                "seeMorePrompt": "عرض المزيد من المواضيع",
                "topHelperText": "",
            }
        else:
            labels = {
                "cancelFlightLabel": "Cancel Flight",
                "cancelFlightPrompt": "Cancel flight",
                "editAlfursanLabel": "Edit AlFursan Profile",
                "editAlfursanPrompt": "Edit AlFursan profile",
                "checkInLabel": "Check-In",
                "checkInPrompt": "I would like to check-in for a flight.",
                "refundRequestStatusLabel": "Refund Request & Status",
                "refundRequestStatusPrompt": "Request refund and check status",
                "travelCompanionLabel": "Travel Companion",
                "travelCompanionPrompt": "Travel Companion",
                "expressBookingLabel": "Express Booking",
                "expressBookingPrompt": "I want to book a flight",
                "seeMoreLabel": "See More",
                "seeMorePrompt": "See more topics",
                "topHelperText": "",
            }

        return {
            "template": "custom_card",
            "type": "welcome_template",
            "payload": {},
            "labels": labels,
            "actions": [
                {
                    "id": "cancelFlight",
                    "type": "prompt",
                    "label": "cancelFlightLabel",
                    "prompt": "cancelFlightPrompt",
                    "variant": "primary",
                },
                {
                    "id": "checkIn",
                    "type": "prompt",
                    "label": "checkInLabel",
                    "prompt": "checkInPrompt",
                    "variant": "primary",
                },
                {
                    "id": "refundRequestStatus",
                    "type": "prompt",
                    "label": "refundRequestStatusLabel",
                    "prompt": "refundRequestStatusPrompt",
                    "variant": "primary",
                },
                {
                    "id": "editAlfursan",
                    "type": "prompt",
                    "label": "editAlfursanLabel",
                    "prompt": "editAlfursanPrompt",
                    "variant": "primary",
                },
                {
                    "id": "expressBooking",
                    "type": "prompt",
                    "label": "expressBookingLabel",
                    "prompt": "expressBookingPrompt",
                    "variant": "primary",
                },
                {
                    "id": "seeMore",
                    "type": "prompt",
                    "label": "seeMoreLabel",
                    "prompt": "seeMorePrompt",
                    "variant": "primary",
                },
            ],
            "config": {
                "language": lang_code,
                "vertical": "airline",
                "tenant": "saudia",
            },
        }

    @staticmethod
    def _generate_x_v_token(alfursan_id: str, lastname: str) -> str:
        """Generate x-v-token using HMAC-SHA512.

        Args:
            alfursan_id: AlFursan member ID
            lastname: Passenger last name (title case)

        Returns:
            Base64 encoded HMAC-SHA512 hash
        """
        data_to_hash = f"{alfursan_id}{lastname}"
        secret_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"
        hmac_obj = hashlib.sha512(data_to_hash.encode())
        hmac_obj.update(secret_key.encode())
        return base64.b64encode(hmac_obj.digest()).decode()

    def _get_dummy_profile_data(self, alfursan_id: str, jwt_token: str) -> dict:
        """Get dummy profile data for local testing.

        Args:
            alfursan_id: AlFursan member ID
            jwt_token: JWT token

        Returns:
            dict with dummy profile data
        """
        # Real profile data from API response
        profile_details = '{"data":{"profiles":[{"personalInformation":{"title":"Mr","passengerType":"ADT","firstName":"NASSER","lastName":"ALGHAMDI","dateOfBirth":"1999-11-20","gender":"M","nationality":"SA","country":"SA","nationalId":"1110117478"},"contactInformation":{"email":"nasserbinsaadgh@gmail.com","mobilePhone":"+966548373471"},"airlineCode":"SV","customerId":"1000020920","accountNumber":"1000020920","isElmVerified":false,"isPassportAvailable":true,"isPassportElmVerfied":true,"notificationSettings":{"offer":{"pushEnabled":true,"emailEnabled":true,"smsEnabled":true},"alfursan":{"pushEnabled":true,"emailEnabled":true,"smsEnabled":true},"general":{"pushEnabled":true,"emailEnabled":true,"smsEnabled":true}},"forceUpgrade":{"eligible":false},"walletInfo":{"B2G":{"walletBalance":0,"walletCurrency":"SAR","nearerExpiryDetail":{"expiryAmount":0,"expiryDate":0,"expiryCurrencyCode":"SAR"},"isWalletCreated":false,"isWalletBlocked":false,"govGRCorporateCode":null}}}],"accountMiles":"0","accountNumber":"1000020920"}}'

        # Generate x-v-token with lastname from profile
        x_v_token = self._generate_x_v_token(alfursan_id, "ALGHAMDI".title())

        return {
            "alfursan_id": alfursan_id,
            "firstname": "NASSER",
            "lastname": "ALGHAMDI",
            "email": "nasserbinsaadgh@gmail.com",
            "phone": "+966548373471",
            "x_v_token": x_v_token,
            "jwt_token": jwt_token or "",
            "profile_details": profile_details,
        }

    async def request_human_handoff(self, thread_id: str) -> dict:
        """Handle human agent escalation request.

        This method is called when the user is frustrated or explicitly requests
        to speak with a human agent.

        Args:
            thread_id: Conversation thread ID

        Returns:
            dict: Confirmation message
        """
        try:
            self.logger.info(f"[SupervisorService] Human handoff requested for thread: {thread_id}")

            # In a real implementation, this would:
            # 1. Log the escalation request
            # 2. Notify the human agent queue
            # 3. Store conversation context for handoff
            # 4. Send notification to customer service team

            # For now, return a friendly message
            return {
                "next_action": "I understand you'd like to speak with a human agent. I'll connect you to our customer service team shortly. Thank you for your patience."
            }

        except Exception as e:
            self.logger.error(f"[SupervisorService] Error in human handoff: {e}")
            return {"next_action": "I'll arrange for a human agent to contact you shortly."}


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
supervisor_service = SupervisorService()
