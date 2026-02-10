import asyncio
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class UpdateContactInfoService:
    """Service class for handling update contact info operations."""

    def __init__(self):
        self.logger = logger

    async def select_ticket_update_contact_info(
        self, thread_id: str, session_data: dict, lang: str = "English"
    ) -> dict:
        """Handle select ticket update contact info request - select flight to update contact information.

        Workflow:
        1. Retrieve session variables (alfursan_id, selected_booking, recent_bookings, etc.)
        2. If alfursan_id is empty, initialize session (call session_initialisation)
        3. If recent_bookings exists: Fetch full details, display multiple bookings card
        4. Else if selected_booking exists: Display single booking card
        5. Else: Prompt to get bookings

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            store = get_store()
            logger.info(f"[select_ticket_update_contact_info] Called for thread_id: {thread_id}")

            # Get session variables
            alfursan_id = session_data.get("alfursan_id", "")
            selected_booking_str = session_data.get("selected_booking", "")
            recent_bookings_str = session_data.get("recent_bookings", "")
            lastname = session_data.get("lastname", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")
            redirection_base_url = session_data.get("redirection_base_url", "")

            # Check recent_bookings first
            recent_bookings = None
            if recent_bookings_str:
                try:
                    recent_bookings = json.loads(recent_bookings_str)
                except json.JSONDecodeError:
                    logger.error("[select_ticket_update_contact_info] Failed to parse recent_bookings")

            if recent_bookings and len(recent_bookings.get("data", [])) > 0:
                # Multiple bookings path
                logger.info("[select_ticket_update_contact_info] Multiple bookings found")

                bookings_data = recent_bookings.get("data", [])
                # Sort bookings by earliest departure date and take top 5
                bookings_data = sorted(
                    bookings_data, key=lambda b: min(f["departure"]["dateTime"] for f in b.get("flights", []))
                )[:5]

                # Fetch full details for each booking
                detailed_bookings = await self._fetch_multiple_booking_details(
                    bookings_data=bookings_data,
                    lastname=lastname,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )

                if not detailed_bookings:
                    return {"next_action": "❌ Unable to fetch booking details. Please try again."}

                # Generate card widget for multiple bookings
                card_widget = card_widgets_service.update_contact_info_multiple_bookings_card_widget(
                    bookings_list=detailed_bookings, lang=lang, lastname=lastname
                )
                logger.info(f"[select_ticket_update_contact_info] Multiple bookings card widget: {card_widget}\n\n")

                # Clear recent_bookings from session to prevent stale data
                store = get_store()
                session_data["recent_bookings"] = ""
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة تحديث معلومات الاتصال."
                else:
                    voice_summary = "Here are your available bookings. Please select one from the options below to proceed with updating contact information."

                return {
                    "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with updating contact information.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, call verify_email_sms_card tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # Check selected_booking
            if selected_booking_str:
                try:
                    selected_booking = json.loads(selected_booking_str)
                except json.JSONDecodeError as e:
                    logger.error(f"[select_ticket_update_contact_info] JSON parse error: {e}")
                    return {"next_action": "❌ Invalid booking data. Please try again."}

                # Generate card widget for single booking
                card_widget = card_widgets_service.update_contact_info_single_booking_card_widget(
                    booking=selected_booking, lang=lang, lastname=lastname
                )
                logger.info(f"[select_ticket_update_contact_info] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة تحديث معلومات الاتصال."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with updating contact information."

                return {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with updating contact information.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects the booking, call verify_email_sms_card tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

            # No booking data - instruct to call get_bookings first
            logger.info("[select_ticket_update_contact_info] No booking data available")
            return {
                "next_action": """Now STRICTLY follow the below steps:
Step 1: Call get_bookings to fetch the user's current bookings.
Step 2: Use select_ticket_update_contact_info tool to let the user choose which booking to update.
Step 3: Call verify_email_sms_card tool so the user can choose how they want to be verified (email or phone)."""
            }

        except Exception as e:
            logger.error(f"[select_ticket_update_contact_info] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "❌ An error occurred while processing update contact info request. Please try again."
            }

    async def verify_email_sms_card(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Display verification method selection card (Email or SMS).

        Workflow:
        1. Generate card widget with two options: SMS or Email
        2. Return next_action instructing to ask user for preferred verification method

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            logger.info(f"[verify_email_sms_card] Called for thread_id: {thread_id}")

            # Generate card widget
            card_widget = card_widgets_service.verify_email_sms_card_widget(lang=lang)

            return {
                "next_action": "Always ask user the preferred option to send the verification code. When the user provides the option either email or SMS, proceed calling send_otp tool",
                "card_widget": card_widget,
            }

        except Exception as e:
            logger.error(f"[verify_email_sms_card] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while displaying verification options. Please try again."}

    async def send_otp(
        self, thread_id: str, session_data: dict, getOtpBy: str, lastname: str, pnr: str, lang: str = "English"
    ) -> dict:
        """Send OTP to user for verification.

        Workflow:
        1. Get session variables: access_token, session_id, selected_booking, base_url
        2. Check if selected_booking is empty:
           - If empty: Fetch booking by PNR
           - If not empty: Use existing booking
        3. Normalize getOtpBy ("email" or "sms")
        4. Send OTP via API
        5. Generate OTP verification card widget
        6. Store otpPnr and checksum in session
        7. Return next_action and card_widget

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            getOtpBy: Verification method - "email" or "SMS"
            lastname: Last name of passenger
            pnr: PNR of booking
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            logger.info(f"[send_otp] Called with getOtpBy: {getOtpBy}, pnr: {pnr}, lastname: {lastname}")

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            selected_booking_str = session_data.get("selected_booking", "")
            base_url = session_data.get("base_url", "")

            store = get_store()

            # Check if selected_booking is empty
            if not selected_booking_str:
                # Fetch booking by PNR
                logger.info("[send_otp] selected_booking is empty, fetching booking")

                get_booking_url = f"{base_url}/purchase/orders/{pnr}"
                get_booking_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                    "x-api-version": "2",
                }
                get_booking_params = {
                    "lastName": lastname,
                    "showPlusgrade": "false",
                    "showOrderEligibilities": "true",
                    "useTest": "true",
                    "lang": "en-SA",
                }

                async with httpx.AsyncClient(timeout=60.0) as client:
                    booking_response = await client.get(
                        get_booking_url, headers=get_booking_headers, params=get_booking_params
                    )

                    if booking_response.status_code in [200, 201]:
                        booking_data = booking_response.json()

                        # Process booking data
                        current_booking = {}
                        if "data" in booking_data:
                            data = booking_data.get("data", {})
                            air = data.get("air", {})
                            bounds = air.get("bounds", [])

                            if bounds and len(bounds) > 0:
                                flights = bounds[0].get("flights", [])
                                if flights and len(flights) > 0:
                                    is_flown = flights[0].get("isFlown", False)

                                    if not is_flown:
                                        current_booking["id"] = data.get("id", "")
                                        current_booking["bounds"] = bounds
                                        current_booking["travelers"] = data.get("travelers", [])
                                        current_booking["contacts"] = data.get("contacts", [])
                                        current_booking["frequentFlyerCards"] = data.get("frequentFlyerCards", "")
                                        current_booking["dictionaries"] = booking_data.get("dictionaries", {})

                        # Store selected_booking in session
                        session_data["selected_booking"] = json.dumps(current_booking)
                        await set_session(store, thread_id, session_data)

                        selected_booking_str = json.dumps(current_booking)
                    else:
                        logger.error(f"[send_otp] Failed to fetch booking: {booking_response.status_code}")
                        return {
                            "next_action": "Tell the user that there was an error retrieving the booking information."
                        }

            # Normalize getOtpBy
            if getOtpBy.lower() != "email":
                getOtpBy = "sms"
            else:
                getOtpBy = "email"

            # Store otpPnr in session
            session_data["otpPnr"] = pnr

            # Send OTP API call
            send_otp_url = f"{base_url}/purchase/orders/{pnr}/otp"
            send_otp_headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }
            send_otp_params = {"lastName": lastname, "deliveryType": getOtpBy}

            async with httpx.AsyncClient(timeout=60.0) as client:
                otp_response = await client.get(send_otp_url, headers=send_otp_headers, params=send_otp_params)

                if otp_response.status_code in [200, 201]:
                    otp_data = otp_response.json()
                    checksum = otp_data.get("data", {}).get("checksum", "")
                    contact = ""

                    if getOtpBy == "sms":
                        contact = otp_data.get("data", {}).get("mobileNumber", "")
                        getOtpBy_display = "phone number"
                    else:
                        contact = otp_data.get("data", {}).get("email", "")
                        getOtpBy_display = "email"

                    # Store checksum in session
                    session_data["checksum"] = str(checksum)
                    await set_session(store, thread_id, session_data)

                    # Generate OTP verification card widget
                    card_widget = card_widgets_service.otp_verification_card_widget(
                        lang=lang, getOtpBy_display=getOtpBy_display, contact=contact
                    )

                    return {
                        "next_action": "OTP sent successfully. After the user enters the OTP, proceed calling verify_otp tool",
                        "card_widget": card_widget,
                    }
                else:
                    logger.error(f"[send_otp] Failed to send OTP: {otp_response.status_code}")
                    return {"next_action": "Tell the user that there was an error sending the OTP. Please try again."}

        except httpx.HTTPError as e:
            logger.error(f"[send_otp] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while sending OTP. Please try again."}

        except Exception as e:
            logger.error(f"[send_otp] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while sending OTP. Please try again."}

    async def verify_otp(self, thread_id: str, session_data: dict, code: str, lang: str = "English") -> dict:
        """Verify OTP entered by user to confirm identity for updating contact information.

        Workflow:
        1. Get session variables (access_token, session_id, checksum, otpPnr, selected_booking, base_url)
        2. Extract booking email and phone number from selected_booking
        3. Make POST request to /purchase/orders/{otpPnr}/otp/verify with OTP
        4. If status_code is 200 or 204:
           - Set bookingEmail, bookingPhoneNumber, isUserVerified to session
           - Generate card widget asking which contact info to update
           - Return success message
        5. Else:
           - Return error message asking if user wants to receive code again

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            code: OTP code entered by user
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (if success)
        """
        try:
            logger.info(f"[verify_otp] Called for thread_id: {thread_id}, code: {code}")

            store = get_store()

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            checksum = session_data.get("checksum", "")
            otpPnr = session_data.get("otpPnr", "")
            base_url = session_data.get("base_url", "")
            selected_booking_str = session_data.get("selected_booking", "")

            # Parse selected_booking
            try:
                selected_booking = json.loads(selected_booking_str)
            except json.JSONDecodeError:
                logger.error("[verify_otp] Failed to parse selected_booking")
                return {"next_action": "❌ Invalid booking data. Please try again."}

            # Extract booking email and phone number
            bookingEmail = ""
            bookingPhoneNumber = ""
            userName = "user"

            contacts = selected_booking.get("contacts", [])

            # First, look for notification purpose contacts
            for contact in contacts:
                contact_type = contact.get("contactType", "").lower()
                purpose = contact.get("purpose", "").lower()

                if contact_type == "email" and purpose == "notification":
                    bookingEmail = contact.get("address", "")

                if contact_type == "phone" and purpose == "notification":
                    country_ext = contact.get("countryPhoneExtension", "")
                    number = contact.get("number", "")
                    bookingPhoneNumber = f"{country_ext}{number}"

            # If not found, look for standard purpose contacts
            if not bookingEmail or not bookingPhoneNumber:
                for contact in contacts:
                    contact_type = contact.get("contactType", "").lower()
                    purpose = contact.get("purpose", "").lower()

                    if not bookingEmail and contact_type == "email" and purpose == "standard":
                        bookingEmail = contact.get("address", "")

                    if not bookingPhoneNumber and contact_type == "phone" and purpose == "standard":
                        country_ext = contact.get("countryPhoneExtension", "")
                        number = contact.get("number", "")
                        bookingPhoneNumber = f"{country_ext}{number}"

            # Get user name
            travelers = selected_booking.get("travelers", [])
            if travelers and len(travelers) > 0:
                names = travelers[0].get("names", [])
                if names and len(names) > 0:
                    userName = names[0].get("firstName", "user")

            logger.info(f"[verify_otp] Extracted email: {bookingEmail}, phone: {bookingPhoneNumber}, user: {userName}")

            # Make API call to verify OTP
            async with httpx.AsyncClient(timeout=60.0) as client:
                headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                }

                payload = {"checksum": checksum, "otp": code}

                verify_url = f"{base_url}/purchase/orders/{otpPnr}/otp/verify"
                logger.info(f"[verify_otp] Making POST request to: {verify_url}")

                response = await client.post(verify_url, headers=headers, json=payload)

                status_code = response.status_code
                logger.info(f"[verify_otp] OTP verification response status: {status_code}")

                # Check if verification successful (200 or 204)
                if status_code == 200 or status_code == 204:
                    # Store bookingEmail, bookingPhoneNumber, and isUserVerified in session
                    session_data["bookingEmail"] = bookingEmail
                    session_data["bookingPhoneNumber"] = bookingPhoneNumber
                    session_data["isUserVerified"] = "true"
                    await set_session(store, thread_id, session_data)

                    # Generate card widget
                    card_widget = card_widgets_service.contact_preference_selector_card_widget(
                        lang=lang, userName=userName, linkedEmail=bookingEmail, linkedPhone=bookingPhoneNumber
                    )

                    return {
                        "next_action": "User is verified. Go ahead and call select_contact_details_to_update_on_booking tool after when the user selects which information user wants to update",
                        "card_widget": card_widget,
                    }
                else:
                    # Verification failed
                    logger.error(f"[verify_otp] OTP verification failed with status: {status_code}")
                    return {
                        "next_action": "Tell the user there is an issue verifying otp. Would they like to receive the code again?"
                    }

        except httpx.HTTPError as e:
            logger.error(f"[verify_otp] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while verifying OTP. Please try again."}

        except Exception as e:
            logger.error(f"[verify_otp] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while verifying OTP. Please try again."}

    async def select_contact_details_to_update_on_booking(
        self, thread_id: str, session_data: dict, isUserVerified: str, infoToBeUpdated: str, lang: str = "English"
    ) -> dict:
        """Select contact details to update on booking.

        Workflow:
        1. Get isUserVerified from session variables (argument is passed but we use session value)
        2. Check if isUserVerified == "true"
        3. If true, fetch phone codes from API
        4. Based on infoToBeUpdated:
           - "email": Return email card widget with next_action
           - "phone": Return phone card widget with phone codes and next_action
           - else (both): Return both email and phone card widget with phone codes and next_action

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            isUserVerified: User verification status (passed but not used, we get from session)
            infoToBeUpdated: Information to be updated - "email", "phone", or "both"
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            # Get isUserVerified from session (not using the argument)
            isUserVerified = session_data.get("isUserVerified", "")

            logger.info(
                f"[select_contact_details_to_update_on_booking] Called with isUserVerified: {isUserVerified}, infoToBeUpdated: {infoToBeUpdated}"
            )

            # Check if user is verified
            if isUserVerified == "true":
                # Fetch phone codes from API
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.get("https://checkin-develop.dcloud.saudia.com/api/Common/GetCountriesList")

                    if response.status_code == 200:
                        countries = response.json()
                        phone_codes = [country.get("code") for country in countries if country.get("code")]
                        logger.info(
                            f"[select_contact_details_to_update_on_booking] Fetched {len(phone_codes)} phone codes"
                        )
                    else:
                        logger.error(
                            f"[select_contact_details_to_update_on_booking] Failed to fetch phone codes: {response.status_code}"
                        )
                        phone_codes = []

                # Check infoToBeUpdated and return appropriate card widget with next_action
                if infoToBeUpdated == "email":
                    # Email only
                    card_widget = card_widgets_service.contact_update_email_only_card_widget(lang=lang)
                    return {
                        "next_action": "Please enter your new email address in the form below. Once you provide the email, proceed with updating the contact information.",
                        "card_widget": card_widget,
                    }
                elif infoToBeUpdated == "phone":
                    # Phone only
                    card_widget = card_widgets_service.contact_update_phone_only_card_widget(
                        lang=lang, phone_codes=phone_codes
                    )
                    return {
                        "next_action": "Please enter your new phone number in the form below. Once you provide the phone number, proceed with updating the contact information.",
                        "card_widget": card_widget,
                    }
                else:
                    # Both email and phone
                    card_widget = card_widgets_service.contact_update_both_card_widget(
                        lang=lang, phone_codes=phone_codes
                    )
                    return {
                        "next_action": "Please enter your new email address and phone number in the form below. Once you provide both details, proceed with updating the contact information.",
                        "card_widget": card_widget,
                    }
            else:
                # User not verified
                logger.error("[select_contact_details_to_update_on_booking] User not verified")
                return {"next_action": "❌ User verification required. Please verify your identity first."}

        except httpx.HTTPError as e:
            logger.error(f"[select_contact_details_to_update_on_booking] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while fetching country codes. Please try again."}

        except Exception as e:
            logger.error(f"[select_contact_details_to_update_on_booking] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while processing contact details. Please try again."}

    async def update_contact_details_on_booking(
        self,
        thread_id: str,
        session_data: dict,
        updatedEmail: str = "",
        updatedPhoneNumber: str = "",
        pnr: str = "",
        lastname: str = "",
    ) -> dict:
        """Update contact details on booking.

        Workflow:
        1. Get session variables: selected_booking, access_token, session_id, bookingEmail, bookingPhoneNumber, base_url
        2. Check if selected_booking is not empty
        3. Parse selected_booking and get contact IDs to delete
        4. Based on updatedEmail and updatedPhoneNumber:
           - Email only: Delete old email, POST new email
           - Phone only: Validate phone, Delete old phone, POST new phone
           - Both: Validate phone, Delete old contacts, POST both
        5. Return success/failure message

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            updatedEmail: New email address (optional)
            updatedPhoneNumber: New phone number (optional)
            pnr: PNR of the booking
            lastname: Last name of the passenger

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(f"[update_contact_details_on_booking] Called with pnr: {pnr}, lastname: {lastname}")

            # Get session variables
            selected_booking_str = session_data.get("selected_booking", "")
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            bookingEmail = session_data.get("bookingEmail", "")
            bookingPhoneNumber = session_data.get("bookingPhoneNumber", "")
            base_url = session_data.get("base_url", "")

            # Check if selected_booking is empty
            if not selected_booking_str:
                logger.error("[update_contact_details_on_booking] selected_booking is empty")
                return {
                    "next_action": "Tell the user that booking information is missing. Please start the process again."
                }

            # Parse selected_booking
            try:
                selected_booking = json.loads(selected_booking_str)
            except json.JSONDecodeError:
                logger.error("[update_contact_details_on_booking] Failed to parse selected_booking")
                return {"next_action": "Tell the user that there was an error processing booking information."}

            # Get contact IDs to delete
            contactIds = []
            contacts = selected_booking.get("contacts", [])

            for contact in contacts:
                contact_type = contact.get("contactType", "").lower()

                # Check if we need to delete email contact
                if updatedEmail and contact_type == "email":
                    contact_address = contact.get("address", "").lower()
                    if contact_address == bookingEmail.lower():
                        contactIds.append(str(contact.get("id", "")))

                # Check if we need to delete phone contact
                if updatedPhoneNumber and contact_type == "phone":
                    contact_number = contact.get("number", "").lower()
                    if bookingPhoneNumber.lower() in contact_number or contact_number in bookingPhoneNumber.lower():
                        contactIds.append(str(contact.get("id", "")))

            contactIds_str = ",".join(contactIds)
            logger.info(f"[update_contact_details_on_booking] Contact IDs to delete: {contactIds_str}")

            # Determine which case: email only, phone only, or both
            if updatedEmail and not updatedPhoneNumber:
                # Email only case
                return await self._update_email_only(
                    pnr=pnr,
                    lastname=lastname,
                    updatedEmail=updatedEmail,
                    contactIds_str=contactIds_str,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )
            elif updatedPhoneNumber and not updatedEmail:
                # Phone only case
                return await self._update_phone_only(
                    pnr=pnr,
                    lastname=lastname,
                    updatedPhoneNumber=updatedPhoneNumber,
                    contactIds_str=contactIds_str,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )
            else:
                # Both email and phone case
                return await self._update_both_email_and_phone(
                    pnr=pnr,
                    lastname=lastname,
                    updatedEmail=updatedEmail,
                    updatedPhoneNumber=updatedPhoneNumber,
                    contactIds_str=contactIds_str,
                    access_token=access_token,
                    session_id=session_id,
                    base_url=base_url,
                )

        except Exception as e:
            logger.error(f"[update_contact_details_on_booking] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ An error occurred while updating contact details. Please try again."}

    async def _validate_phone_number(self, phone_number: str) -> dict:
        """Validate and parse phone number.

        Args:
            phone_number: Phone number to validate

        Returns:
            dict with validNumber, countryCode, actualNumber
        """
        validNumber = "false"
        countryCode = ""
        actualNumber = ""

        defaultCountryCode = "91"
        # Remove all whitespace
        cleaned = phone_number.replace(" ", "")

        # If number starts with default country code but no '+', prefix it
        if not cleaned.startswith("+") and cleaned.startswith(defaultCountryCode):
            cleaned = "+" + cleaned

        # Regex to extract country code and number
        import re

        regex = r"^\+(\d{1,4})(\d{6,14})$"
        match = re.match(regex, cleaned)

        if match:
            validNumber = "true"
            countryCode = match.group(1)
            actualNumber = match.group(2)

        return {"validNumber": validNumber, "countryCode": countryCode, "actualNumber": actualNumber}

    async def _update_email_only(
        self,
        pnr: str,
        lastname: str,
        updatedEmail: str,
        contactIds_str: str,
        access_token: str,
        session_id: str,
        base_url: str,
    ) -> dict:
        """Update email only."""
        try:
            # Step 1: Delete old email contact
            if contactIds_str:
                delete_url = f"{base_url}/purchase/orders/{pnr}/contacts"
                delete_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                    "x-api-version": "2",
                }
                delete_params = {"lastName": lastname, "useTest": "true", "lang": "en", "contactIds": contactIds_str}

                async with httpx.AsyncClient(timeout=60.0) as client:
                    delete_response = await client.delete(delete_url, headers=delete_headers, params=delete_params)

                    if delete_response.status_code not in [200, 201]:
                        logger.error(f"[_update_email_only] Failed to delete old email: {delete_response.status_code}")
                        return {"next_action": "Tell the user that there was an error deleting the old email."}

            # Step 2: POST new email
            post_url = f"{base_url}/purchase/orders/{pnr}/contacts"
            post_headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }
            post_params = {"lastName": lastname, "useTest": "true", "lang": "en"}
            post_body = [{"contactType": "Email", "category": "other", "purpose": "standard", "address": updatedEmail}]

            async with httpx.AsyncClient(timeout=60.0) as client:
                post_response = await client.post(post_url, headers=post_headers, params=post_params, json=post_body)

                if post_response.status_code in [200, 201]:
                    return {
                        "next_action": "Tell the user their email has been updated on the booking. Is there anything else I can do for you?"
                    }
                else:
                    logger.error(f"[_update_email_only] Failed to update email: {post_response.status_code}")
                    return {"next_action": "Tell the user that there was an error updating the email."}

        except httpx.HTTPError as e:
            logger.error(f"[_update_email_only] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while updating email."}

    async def _update_phone_only(
        self,
        pnr: str,
        lastname: str,
        updatedPhoneNumber: str,
        contactIds_str: str,
        access_token: str,
        session_id: str,
        base_url: str,
    ) -> dict:
        """Update phone number only."""
        try:
            # Validate phone number
            phone_validation = await self._validate_phone_number(updatedPhoneNumber)

            if phone_validation["validNumber"] != "true":
                return {
                    "next_action": "Tell the user that the phone number format is invalid. Please provide a valid phone number."
                }

            countryCode = phone_validation["countryCode"]
            actualNumber = phone_validation["actualNumber"]

            # Step 1: POST new phone number
            post_url = f"{base_url}/purchase/orders/{pnr}/contacts"
            post_headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }
            post_params = {"lastName": lastname, "useTest": "true", "lang": "en"}
            post_body = [
                {
                    "contactType": "Phone",
                    "category": "other",
                    "deviceType": "MOBILE",
                    "purpose": "standard",
                    "countryPhoneExtension": countryCode,
                    "number": actualNumber,
                    "freeFlowText": actualNumber,
                }
            ]

            async with httpx.AsyncClient(timeout=60.0) as client:
                post_response = await client.post(post_url, headers=post_headers, params=post_params, json=post_body)

                if post_response.status_code not in [200, 201]:
                    logger.error(f"[_update_phone_only] Failed to update phone: {post_response.status_code}")
                    return {"next_action": "Tell the user that there was an error updating the phone number."}

            # Step 2: Delete old phone contact
            if contactIds_str:
                delete_url = f"{base_url}/purchase/orders/{pnr}/contacts"
                delete_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                    "x-api-version": "2",
                }
                delete_params = {"lastName": lastname, "useTest": "true", "lang": "en", "contactIds": contactIds_str}

                async with httpx.AsyncClient(timeout=60.0) as client:
                    delete_response = await client.delete(delete_url, headers=delete_headers, params=delete_params)

                    if delete_response.status_code not in [200, 201]:
                        logger.error(f"[_update_phone_only] Failed to delete old phone: {delete_response.status_code}")

            return {
                "next_action": "Tell the user their phone number has been updated on the booking. Is there anything else I can do for you?"
            }

        except httpx.HTTPError as e:
            logger.error(f"[_update_phone_only] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while updating phone number."}

    async def _update_both_email_and_phone(
        self,
        pnr: str,
        lastname: str,
        updatedEmail: str,
        updatedPhoneNumber: str,
        contactIds_str: str,
        access_token: str,
        session_id: str,
        base_url: str,
    ) -> dict:
        """Update both email and phone number."""
        try:
            # Validate phone number
            phone_validation = await self._validate_phone_number(updatedPhoneNumber)

            if phone_validation["validNumber"] != "true":
                return {
                    "next_action": "Tell the user that the phone number format is invalid. Please provide a valid phone number."
                }

            countryCode = phone_validation["countryCode"]
            actualNumber = phone_validation["actualNumber"]

            # Step 1: POST both email and phone
            post_url = f"{base_url}/purchase/orders/{pnr}/contacts"
            post_headers = {
                "Content-Type": "application/json",
                "SAA-session-id": session_id,
                "Authorization": f"Bearer {access_token}",
                "x-api-version": "2",
            }
            post_params = {"lastName": lastname, "useTest": "true", "lang": "en"}
            post_body = [
                {"contactType": "Email", "category": "other", "purpose": "standard", "address": updatedEmail},
                {
                    "contactType": "Phone",
                    "category": "other",
                    "deviceType": "MOBILE",
                    "purpose": "standard",
                    "countryPhoneExtension": countryCode,
                    "number": actualNumber,
                    "freeFlowText": actualNumber,
                },
            ]

            async with httpx.AsyncClient(timeout=60.0) as client:
                post_response = await client.post(post_url, headers=post_headers, params=post_params, json=post_body)

                if post_response.status_code not in [200, 201]:
                    logger.error(
                        f"[_update_both_email_and_phone] Failed to update contacts: {post_response.status_code}"
                    )
                    return {"next_action": "Tell the user that there was an error updating the contact details."}

            # Step 2: Delete old contacts
            if contactIds_str:
                delete_url = f"{base_url}/purchase/orders/{pnr}/contacts"
                delete_headers = {
                    "Content-Type": "application/json",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                    "x-api-version": "2",
                }
                delete_params = {"lastName": lastname, "useTest": "true", "lang": "en", "contactIds": contactIds_str}

                async with httpx.AsyncClient(timeout=60.0) as client:
                    delete_response = await client.delete(delete_url, headers=delete_headers, params=delete_params)

                    if delete_response.status_code not in [200, 201]:
                        logger.error(
                            f"[_update_both_email_and_phone] Failed to delete old contacts: {delete_response.status_code}"
                        )

            return {
                "next_action": "Tell the user their email and phone number have been updated on the booking. Is there anything else I can do for you?"
            }

        except httpx.HTTPError as e:
            logger.error(f"[_update_both_email_and_phone] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "❌ A network error occurred while updating contact details."}

    async def _fetch_multiple_booking_details(
        self, bookings_data: list, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> list:
        """Fetch full booking details for multiple bookings.

        Args:
            bookings_data: List of booking objects with ids
            lastname: Last name for booking lookup
            access_token: Authorization token
            session_id: Session ID
            base_url: API base URL

        Returns:
            list: List of detailed booking objects
        """
        try:
            # Old sequential code (commented out as backup):
            # detailed_bookings = []
            #
            # async with httpx.AsyncClient(timeout=60.0) as client:
            #     for booking in bookings_data:
            #         booking_id = booking.get("id", "")
            #         if not booking_id:
            #             continue
            #
            #         # Make API call to get full booking details
            #         headers = {
            #             "SAA-session-id": session_id,
            #             "x-api-version": "2",
            #             "Authorization": f"Bearer {access_token}",
            #             "Content-Type": "application/json"
            #         }
            #
            #         params = {
            #             "lastName": lastname,
            #             "guestOfficeId": "JEDSV08BB",
            #             "lang": "en-SA"
            #         }
            #
            #         response = await client.get(
            #             f"{base_url}/purchase/orders/{booking_id}",
            #             headers=headers,
            #             params=params
            #         )
            #
            #         if response.status_code == 200:
            #             booking_detail = response.json()
            #             # Only include ticketed bookings
            #             if (booking_detail.get("data") and
            #                 booking_detail.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True):
            #                 detailed_bookings.append(booking_detail)
            #         else:
            #             logger.error(f"[_fetch_multiple_booking_details] Failed to fetch booking {booking_id}: {response.status_code}")

            # Parallel fetch implementation (75-80% faster)
            async def fetch_single_booking_details(booking, client):
                """Helper to fetch a single booking's details."""
                booking_id = booking.get("id", "")
                if not booking_id:
                    return None

                # Make API call to get full booking details
                headers = {
                    "SAA-session-id": session_id,
                    "x-api-version": "2",
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                }

                params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

                try:
                    response = await client.get(
                        f"{base_url}/purchase/orders/{booking_id}", headers=headers, params=params
                    )

                    if response.status_code == 200:
                        booking_detail = response.json()
                        # Only include ticketed bookings
                        if (
                            booking_detail.get("data")
                            and booking_detail.get("data", {}).get("orderEligibilities", {}).get("isTicketed") == True
                        ):
                            return booking_detail
                    else:
                        logger.error(
                            f"[_fetch_multiple_booking_details] Failed to fetch booking {booking_id}: {response.status_code}"
                        )
                    return None
                except Exception as e:
                    logger.error(f"[_fetch_multiple_booking_details] Error fetching booking {booking_id}: {e}")
                    return None

            # Create tasks for parallel execution
            async with httpx.AsyncClient(timeout=60.0) as client:
                tasks = [fetch_single_booking_details(booking, client) for booking in bookings_data]
                results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out None values and exceptions
            detailed_bookings = [r for r in results if r is not None and not isinstance(r, Exception)]

            return detailed_bookings

        except Exception as e:
            logger.error(f"[_fetch_multiple_booking_details] Error: {e}")
            logger.error(traceback.format_exc())
            return []


# Create service instance
update_contact_info_service = UpdateContactInfoService()
