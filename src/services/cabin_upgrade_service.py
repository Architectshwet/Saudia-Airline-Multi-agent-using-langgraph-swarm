"""
Cabin Upgrade Service - Handles cabin class upgrade operations
Organized as a class for better maintainability and code organization.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.services.supervisor_service import supervisor_service
from src.state.store import get_session, get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CabinUpgradeService:
    """Service class for handling cabin upgrade operations."""

    def __init__(self):
        """Initialize the cabin upgrade service."""
        self.logger = logger

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    @staticmethod
    def generate_x_v_token(alfursan_id: str, lastname: str) -> str:
        """Generate x-v-token using HMAC SHA-512.

        Args:
            alfursan_id: Alfursan loyalty program ID
            lastname: Passenger last name

        Returns:
            Generated x-v-token string
        """
        try:
            data = str(alfursan_id) + lastname
            secret_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"

            hmac_hash = hmac.new(secret_key.encode("utf-8"), data.encode("utf-8"), hashlib.sha512)

            hex_digest = hmac_hash.hexdigest()
            x_v_token = base64.b64encode(hex_digest.encode("utf-8")).decode("utf-8")

            logger.info("[upgrade_cabin_class] Generated x-v-token")
            return x_v_token

        except Exception as e:
            logger.error(f"[upgrade_cabin_class] Error generating x-v-token: {e}")
            return ""

    @staticmethod
    def clean_pnr(pnr: str) -> str:
        """Clean PNR by removing spaces and dashes.

        Args:
            pnr: Raw PNR string

        Returns:
            Cleaned PNR string
        """
        return pnr.replace(" ", "").replace("-", "")

    @staticmethod
    def format_lastname(lastname: str) -> str:
        """Format lastname with first letter capitalized.

        Args:
            lastname: Raw lastname string

        Returns:
            Formatted lastname
        """
        if lastname:
            return lastname[0].upper() + lastname[1:] if len(lastname) > 1 else lastname.upper()
        return lastname

    async def fetch_booking_details(
        self, booking_id: str, lastname: str, access_token: str, session_id: str, base_url: str, lang: str
    ) -> dict:
        """Fetch full booking details from API.

        Args:
            booking_id: Booking reference ID
            lastname: Passenger last name
            access_token: API authorization token
            session_id: Session ID
            base_url: API base URL
            lang: Language (english/arabic)

        Returns:
            Booking data dictionary or empty dict on error
        """
        try:
            url = f"{base_url}/purchase/orders/{booking_id}"

            headers = {
                "Content-Type": "application/json",
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "SAA-session-id": session_id,
            }

            params = {
                "lastName": lastname,
                "guestOfficeId": "JEDSV08BB",
                "lang": "ar-SA" if lang.lower() == "arabic" else "en-SA",
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.warning(f"[upgrade_cabin_class] Booking details fetch failed: {response.status_code}")
                    return {}

        except Exception as e:
            logger.error(f"[upgrade_cabin_class] Error fetching booking details: {e}")
            return {}

    # ==========================================================================
    # SELECT BOOKING FOR UPGRADE
    # ==========================================================================

    async def select_booking_for_upgrade(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Select a booking for cabin upgrade.

        This implements the complete workflow for selecting a booking:
        1. Check if booking already selected
        2. Fetch booking details if needed
        3. Generate appropriate card widget
        4. Return next action

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        logger.info(f"[CabinUpgradeService.select_booking_for_upgrade] Starting for thread {thread_id} and lang: {lang}")

        try:
            # Get session variables
            recent_bookings = session_data.get("recent_bookings", "")
            selected_booking = session_data.get("selected_booking", "")
            booking_selected = session_data.get("booking_selected", False)
            lastname = session_data.get("lastname", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")

            logger.info("[select_booking_to_upgrade_cabin_class] Retrieved session variables")

            # Check if booking already selected
            if booking_selected:
                logger.info("[select_booking_to_upgrade_cabin_class] Booking already selected")

                # Single booking selected - create card
                logger.info("[select_booking_to_upgrade_cabin_class] Creating single booking card")

                card_widget = card_widgets_service.upgrade_cabin_class_single_booking_card_widget(
                    selected_booking=selected_booking,
                    lastname=lastname,
                    lang=lang,
                    redirection_base_url=redirection_base_url,
                )
                logger.info(f"[select_booking_to_upgrade_cabin_class] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة ترقية الدرجة."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with cabin upgrade."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with cabin upgrade.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call upgrade_cabin_class tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            else:
                # Booking not selected - check recent_bookings
                if recent_bookings:
                    logger.info("[select_booking_to_upgrade_cabin_class] Recent bookings found")

                    # Parse recent_bookings
                    recent_bookings_data = (
                        json.loads(recent_bookings) if isinstance(recent_bookings, str) else recent_bookings
                    )
                    bookings_list = recent_bookings_data.get("data", [])

                    # Fetch full details for bookings
                    logger.info(
                        f"[select_booking_to_upgrade_cabin_class] Fetching details for {len(bookings_list)} bookings"
                    )

                    # Sort and filter
                    bookings_list.sort(key=lambda x: x.get("flights", [{}])[0].get("departure", {}).get("dateTime", ""))
                    filtered_bookings = bookings_list[:5]

                    # Fetch full details in parallel (optimized with asyncio.gather)
                    # Old sequential code (commented out as backup):
                    # current_bookings_list = []
                    # for booking in filtered_bookings:
                    #     booking_id = booking.get("id", "")
                    #
                    #     booking_data = await self.fetch_booking_details(
                    #         booking_id=booking_id,
                    #         lastname=lastname,
                    #         access_token=access_token,
                    #         session_id=session_id,
                    #         base_url=base_url,
                    #         lang=lang
                    #     )
                    #
                    #     # Check if ticketed
                    #     if (booking_data.get("data") and
                    #         booking_data["data"].get("orderEligibilities", {}).get("isTicketed") == True):
                    #         current_bookings_list.append(booking_data)

                    # Parallel fetch implementation (75-80% faster)
                    async def fetch_single_booking(booking):
                        """Helper to fetch a single booking's details."""
                        booking_id = booking.get("id", "")
                        booking_data = await self.fetch_booking_details(
                            booking_id=booking_id,
                            lastname=lastname,
                            access_token=access_token,
                            session_id=session_id,
                            base_url=base_url,
                            lang=lang,
                        )
                        # Check if ticketed
                        if (
                            booking_data.get("data")
                            and booking_data["data"].get("orderEligibilities", {}).get("isTicketed") == True
                        ):
                            return booking_data
                        return None

                    # Create tasks for parallel execution
                    tasks = [fetch_single_booking(booking) for booking in filtered_bookings]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    current_bookings_list = [r for r in results if r is not None and not isinstance(r, Exception)]

                    # Check if we have valid bookings
                    if len(current_bookings_list) > 0:
                        logger.info(
                            f"[select_booking_to_upgrade_cabin_class] Found {len(current_bookings_list)} valid bookings"
                        )

                        # Create card widget
                        card_widget = card_widgets_service.upgrade_cabin_class_multiple_bookings_card_widget(
                            current_bookings_list=current_bookings_list, lastname=lastname, lang=lang
                        )
                        logger.info(f"[select_booking_to_upgrade_cabin_class] Multiple bookings card widget: {card_widget}\n\n")

                        # Clear recent_bookings from session to prevent stale data
                        store = get_store()
                        session_data["recent_bookings"] = ""
                        await set_session(store, thread_id, session_data)

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة ترقية الدرجة."
                        else:
                            voice_summary = "Here are your available bookings. Please select one from the options below to proceed with cabin upgrade."

                        return {
                            "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with cabin upgrade.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call upgrade_cabin_class tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                    else:
                        # No valid bookings
                        logger.info("[select_booking_to_upgrade_cabin_class] No valid bookings found")

                        return {"next_action": "No eligible bookings found. Ask the user if they want to try again."}

                else:
                    # No recent_bookings - check if selected_booking exists
                    logger.info("[select_booking_to_upgrade_cabin_class] No recent bookings")

                    if selected_booking:
                        # We have a selected booking - create single booking card
                        logger.info("[select_booking_to_upgrade_cabin_class] Selected booking found, creating card")

                        card_widget = card_widgets_service.upgrade_cabin_class_single_booking_card_widget(
                            selected_booking=selected_booking,
                            lastname=lastname,
                            lang=lang,
                            redirection_base_url=redirection_base_url,
                        )
                        logger.info(f"[select_booking_to_upgrade_cabin_class] Single booking card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة ترقية درجة المقصورة."
                        else:
                            voice_summary = "I have found your booking. Please select it to proceed with cabin upgrade."

                        return {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with cabin upgrade.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call upgrade_cabin_class tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }
                    else:
                        # No selected_booking either - need to get bookings first
                        logger.info(
                            "[select_booking_to_upgrade_cabin_class] No selected booking, need to fetch bookings"
                        )
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool.
Step 2: Invoke select_booking_to_upgrade_cabin_class to Choose a Booking for Cabin Upgrade"""
                        }

        except Exception as e:
            logger.error(f"[CabinUpgradeService.select_booking_for_upgrade] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while selecting booking for cabin upgrade. Please try again."}

    # ==========================================================================
    # UPGRADE CABIN CLASS
    # ==========================================================================

    async def upgrade_cabin_class(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, lang: str = "English"
    ) -> dict:
        """Process cabin class upgrade for a booking.

        This implements the complete upgrade workflow:
        1. Generate x-v-token if needed
        2. Clean and format input data
        3. Call Plusgrade API to check eligibility
        4. Generate appropriate card widget
        5. Return completion message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            lastname: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        logger.info(f"[CabinUpgradeService.upgrade_cabin_class] Starting for thread {thread_id}")

        try:
            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")
            # x_v_token = session_data.get("x_v_token", "")
            alfursan_id = session_data.get("alfursan_id", "")
            jwt_token = session_data.get("jwt_token", "")

            # Safety check: If base_url is not set, call initialize_session_and_greet
            if not base_url:
                logger.info("[upgrade_cabin_class] base_url not found, initializing session")
                await supervisor_service.initialize_session_and_greet(
                    thread_id=thread_id,
                    language=lang,
                    alfursan_id=alfursan_id,
                    jwt_token=jwt_token
                )
                # Retrieve session data again
                store = get_store()
                session_data = await get_session(store, thread_id)
                access_token = session_data.get("access_token", "")
                session_id = session_data.get("session_id", "")
                base_url = session_data.get("base_url", "")
                redirection_base_url = session_data.get("redirection_base_url", "")
                alfursan_id = session_data.get("alfursan_id", "")
                jwt_token = session_data.get("jwt_token", "")
                logger.info("[upgrade_cabin_class] Session initialized, base_url retrieved")

            logger.info("[upgrade_cabin_class] Retrieved session variables")

            lastname = lastname.title()
            x_v_token = self.generate_x_v_token(alfursan_id, lastname)
            self.logger.info(
                f"[upgrade_cabin_class] Generated x-v-token: {x_v_token} and lastname: {lastname} and pnr: {pnr}"
            )

            # Generate x-v-token if not set
            # if not x_v_token and alfursan_id and lastname:
            #    x_v_token = self.generate_x_v_token(alfursan_id, lastname)
            #    session_data["x_v_token"] = x_v_token

            # Clean and format inputs
            # lastname = self.format_lastname(lastname)
            # pnr = self.clean_pnr(pnr)

            # Call Plusgrade API
            logger.info("[upgrade_cabin_class] Calling Plusgrade API")
            url = f"{base_url}/plusgrade/plus-offer/pnr"

            headers = {
                "Content-Type": "application/json",
                "x-api-version": "1",
                "Authorization": f"Bearer {access_token}",
                "SAA-session-id": session_id,
                "platform": "quant",
                "x-v-token": x_v_token,
            }

            payload = {"pnr": pnr, "lastName": lastname}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                status_code = response.status_code

                logger.info(f"[upgrade_cabin_class] API response status: {status_code}")

                if status_code == 200 or status_code == 201:
                    # Parse response
                    response_data = response.json()

                    # Check eligibility
                    eligible = "false"
                    offer_url = ""

                    if response_data.get("data", {}).get("responseStatus", "").lower() == "eligible":
                        eligible = "true"
                        offer_url = response_data.get("data", {}).get("offerUrl", "")

                    logger.info(f"[upgrade_cabin_class] Eligible: {eligible}")

                    # Generate card widget based on eligibility
                    if eligible == "true":
                        # User is eligible
                        logger.info("[upgrade_cabin_class] User is eligible for upgrade")

                        card_widget = card_widgets_service.upgrade_cabin_class_eligible_card_widget(
                            offer_url=offer_url, lang=lang
                        )

                        return {
                            "next_action": "Please review the card widget below. You can click on the option to proceed with the cabin upgrade.",
                            "card_widget": card_widget,
                        }

                    else:
                        # User is not eligible
                        logger.info("[upgrade_cabin_class] User is not eligible for upgrade")

                        card_widget = card_widgets_service.upgrade_cabin_class_not_eligible_card_widget(
                            lang=lang, redirection_base_url=redirection_base_url
                        )

                        return {
                            "next_action": "Please review the card widget below. You can click on the option to proceed.",
                            "card_widget": card_widget,
                        }

                else:
                    # API call failed
                    logger.error(f"[upgrade_cabin_class] API failed with status: {status_code}")
                    logger.info(f"[upgrade_cabin_class] API response: {response.json()}")

                    card_widget = card_widgets_service.upgrade_cabin_class_not_eligible_card_widget(
                        lang=lang, redirection_base_url=redirection_base_url
                    )

                    logger.info(f"[upgrade_cabin_class] Card widget: {card_widget}\n\n")

                    return {
                        "next_action": "Please review the card widget below. You can click on the option to proceed.",
                        "card_widget": card_widget,
                    }

        except httpx.HTTPError as e:
            logger.error(f"[CabinUpgradeService.upgrade_cabin_class] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while checking upgrade eligibility. Please try again."}

        except Exception as e:
            logger.error(f"[CabinUpgradeService.upgrade_cabin_class] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while upgrading cabin class. Please try again."}


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
cabin_upgrade_service = CabinUpgradeService()
