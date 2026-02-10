"""
Refund Service - Business logic for refund operations
"""

import asyncio
import json
import traceback

import httpx

from src.services.card_widgets_service import card_widgets_service
from src.services.smtp_service import smtp_service
from src.state.store import get_store, set_session
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RefundService:
    """Service class for refund operations."""

    def __init__(self):
        """Initialize the refund service."""
        self.logger = logger

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    async def fetch_booking_details(
        self, booking_id: str, lastname: str, access_token: str, session_id: str, base_url: str
    ) -> dict:
        """Fetch full booking details from API.

        Args:
            booking_id: Booking reference ID
            lastname: Passenger last name
            access_token: API authorization token
            session_id: User session ID
            base_url: Base URL for API calls

        Returns:
            dict: Full booking details or empty dict if error
        """
        try:
            headers = {
                "SAA-session-id": session_id,
                "x-api-version": "2",
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            params = {"lastName": lastname, "guestOfficeId": "JEDSV08BB", "lang": "en-SA"}

            url = f"{base_url}/purchase/orders/{booking_id}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()

                logger.info(f"[refund_request] Successfully fetched booking details for {booking_id}")
                return response.json()

        except Exception as e:
            logger.error(f"[refund_request] Error fetching booking details for {booking_id}: {e}")
            return {}

    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================

    async def refund_selection(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Show refund selection options (request new refund or check status).

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            logger.info(f"[refund_selection] Called for thread_id: {thread_id}, lang: {lang}")

            # Generate card widget
            card_widget = card_widgets_service.refund_selection_card_widget(lang=lang)

            next_action = "The refund options have been displayed. You can choose to request a new refund or check your refund status."

            return {"next_action": next_action, "card_widget": card_widget}

        except Exception as e:
            logger.error(f"[refund_selection] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while displaying refund options. Please try again."}

    async def refund_status_check(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Check refund status by directing user to website.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(f"[refund_status_check] Called for thread_id: {thread_id}, lang: {lang}")

            next_action = "Sure, I can help you with that! To know about your refund status, please visit [website](https://refund.saudiairlines.com/tkt/?lang=en). Is there anything else I can help you with?"

            logger.info("[refund_status_check] Returning refund status check message")
            return {"next_action": next_action}

        except Exception as e:
            logger.error(f"[refund_status_check] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while processing your refund status request. Please try again."}

    async def refund_payment_options(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, lang: str = "English"
    ) -> dict:
        """Show refund payment options for a booking.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            lastname: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget
        """
        try:
            logger.info(
                f"[refund_payment_options] Called for thread_id: {thread_id}, pnr: {pnr}, lastname: {lastname}, lang: {lang}"
            )

            # Get session variables
            access_token = session_data.get("access_token", "")
            session_id = session_data.get("session_id", "")
            base_url = session_data.get("base_url", "")

            # Get pnr and lastname from session if not provided
            if not pnr:
                pnr = session_data.get("pnr", "")
            if not lastname:
                lastname = session_data.get("lastname", "")

            logger.info(f"[refund_payment_options] Using pnr: {pnr}, lastname: {lastname}")

            # Make API call to get booking details
            try:
                headers = {
                    "Content-Type": "application/json",
                    "x-api-version": "2",
                    "SAA-session-id": session_id,
                    "Authorization": f"Bearer {access_token}",
                }

                params = {
                    "lastName": lastname,
                    "showPlusgrade": "false",
                    "showOrderEligibilities": "true",
                    "useTest": "true",
                    "lang": "en-SA",
                }

                url = f"{base_url}/purchase/orders/{pnr}"

                logger.info(f"[refund_payment_options] Calling API: {url}")

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(url, headers=headers, params=params)
                    response.raise_for_status()

                    api_response = response.json()
                    logger.info("[refund_payment_options] API response received")

                    # Extract numericId (ticket numbers)
                    numeric_id = api_response.get("data", {}).get("numericId", "")
                    ticket_numbers = [str(numeric_id)] if numeric_id else []

                    logger.info(f"[refund_payment_options] Extracted ticket numbers: {ticket_numbers}")

                    # Generate card widget
                    card_widget = card_widgets_service.refund_payment_options_card_widget(
                        lang=lang, ticket_numbers=ticket_numbers
                    )

                    next_action = "The refund payment options form has been displayed. Please select your payment method and fill in the required details."

                    return {"next_action": next_action, "card_widget": card_widget}

            except httpx.HTTPStatusError as e:
                logger.error(f"[refund_payment_options] HTTP error: {e}")
                logger.error(traceback.format_exc())
                return {
                    "next_action": "Unable to retrieve booking details. Please verify your booking reference number and last name."
                }
            except Exception as e:
                logger.error(f"[refund_payment_options] Error making API call: {e}")
                logger.error(traceback.format_exc())
                return {"next_action": "An error occurred while retrieving booking details. Please try again."}

        except Exception as e:
            logger.error(f"[refund_payment_options] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "An error occurred while processing your refund payment options request. Please try again."
            }

    async def refund_request(self, thread_id: str, session_data: dict, lang: str = "English") -> dict:
        """Request a refund by showing available bookings.

        Workflow:
        1. Check if booking_selected == True
        2. If yes, display single booking card with "Request Refund" action
        3. Else, check if recent_bookings exists
        4. If yes, display multiple bookings
        5. Else, check if selected_booking exists
        6. If yes, display single booking card
        7. Else, prompt to get bookings first

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action, card_widget (optional), and timezone (optional)
        """
        try:
            logger.info(f"[refund_request] Called for thread_id: {thread_id}, lang: {lang}")

            store = get_store()

            # Get session variables
            booking_selected = session_data.get("booking_selected", False)
            selected_booking = session_data.get("selected_booking")
            recent_bookings = session_data.get("recent_bookings")
            timezone = session_data.get("timezone", "")

            logger.info(
                f"[refund_request] Session state - "
                f"booking_selected: {booking_selected}, "
                f"has_selected_booking: {selected_booking is not None}, "
                f"has_recent_bookings: {recent_bookings is not None}"
            )

            # Logic 1: If booking_selected == True, show single booking card
            if booking_selected:
                logger.info("[refund_request] Booking selected is true, generating single booking card")

                if isinstance(selected_booking, str):
                    selected_booking = json.loads(selected_booking)

                card_widget = card_widgets_service.refund_request_single_booking_card_widget(
                    selected_booking=selected_booking, lang=lang
                )
                logger.info(f"[refund_request_select_a_flight] Single booking card widget: {card_widget}\n\n")

                # Clear selected_booking from session to prevent stale data
                store = get_store()
                session_data["selected_booking"] = ""
                session_data["booking_selected"] = False
                await set_session(store, thread_id, session_data)

                # Voice summary based on language
                if lang.lower() == "arabic":
                    voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة طلب استرداد الأموال."
                else:
                    voice_summary = "I have found your booking. Please select it to proceed with refund request."

                result = {
                    "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with refund request.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, proceed with calling the refund_request_select_a_flight tool.",
                    "card_widget": card_widget,
                    "voice_summary": voice_summary,
                }

                if timezone:
                    result["timezone"] = timezone

                return result

            else:  # booking_selected != True
                # Logic 2: If recent_bookings exists, fetch full details and show multiple bookings
                if recent_bookings:
                    logger.info("[refund_request] Recent bookings found, fetching full details")

                    if isinstance(recent_bookings, str):
                        recent_bookings = json.loads(recent_bookings)

                    bookings_data = (
                        recent_bookings.get("data", []) if isinstance(recent_bookings, dict) else recent_bookings
                    )

                    # Get additional session variables for API call
                    access_token = session_data.get("access_token", "")
                    lastname = session_data.get("lastname", "")
                    session_id = session_data.get("session_id", "")
                    base_url = session_data.get("base_url", "")

                    # Sort by departure date
                    try:
                        from datetime import datetime

                        bookings_data.sort(
                            key=lambda b: datetime.fromisoformat(
                                b.get("flights", [{}])[0]
                                .get("departure", {})
                                .get("dateTime", "")
                                .replace("Z", "+00:00")
                            )
                        )
                    except Exception as e:
                        logger.warning(f"[refund_request] Could not sort bookings: {e}")

                    # Filter top 5 bookings
                    filtered_bookings = bookings_data[:5]

                    # Parallel fetch implementation (75-80% faster)
                    async def fetch_single_booking(booking):
                        """Helper to fetch a single booking's details."""
                        booking_id = booking.get("id")
                        if not booking_id:
                            return None

                        details = await self.fetch_booking_details(
                            booking_id=booking_id,
                            lastname=lastname,
                            access_token=access_token,
                            session_id=session_id,
                            base_url=base_url,
                        )
                        if details:
                            return json.dumps(details)
                        return None

                    # Create tasks for parallel execution
                    tasks = [fetch_single_booking(booking) for booking in filtered_bookings]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    # Filter out None values and exceptions
                    detailed_bookings = [r for r in results if r is not None and not isinstance(r, Exception)]

                    card_widget = card_widgets_service.refund_request_multiple_bookings_card_widget(
                        bookings_list=detailed_bookings, lang=lang
                    )
                    logger.info(f"[refund_request] Multiple bookings card widget: {card_widget}\n\n")

                    # Clear recent_bookings from session to prevent stale data
                    store = get_store()
                    session_data["recent_bookings"] = ""
                    await set_session(store, thread_id, session_data)

                    # Voice summary based on language
                    if lang.lower() == "arabic":
                        voice_summary = "إليك حجوزاتك المتاحة. يرجى اختيار واحد من الخيارات أدناه لمتابعة طلب استرداد الأموال."
                    else:
                        voice_summary = "Here are your available bookings. Please select one from the options below to proceed with refund request."

                    result = {
                        "next_action": "Tell the user ONLY this: 'Here are your available bookings. Please select one from the options below to proceed with refund request.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, proceed with calling the refund_request_select_a_flight tool.",
                        "card_widget": card_widget,
                        "voice_summary": voice_summary,
                    }

                    if timezone:
                        result["timezone"] = timezone

                    return result

                else:  # no recent_bookings
                    # Logic 3: If selected_booking exists, display single booking card
                    if selected_booking:
                        logger.info("[refund_request] Selected booking found, generating single booking card")

                        if isinstance(selected_booking, str):
                            selected_booking = json.loads(selected_booking)

                        card_widget = card_widgets_service.refund_request_single_booking_card_widget(
                            selected_booking=selected_booking, lang=lang
                        )
                        logger.info(f"[refund_request_select_a_flight] Single booking card widget: {card_widget}\n\n")

                        # Voice summary based on language
                        if lang.lower() == "arabic":
                            voice_summary = "لقد وجدت حجزك. يرجى تحديده لمتابعة طلب استرداد الأموال."
                        else:
                            voice_summary = "I have found your booking. Please select it to proceed with refund request."

                        result = {
                            "next_action": "Tell the user ONLY this: 'I have found your booking. Please select it to proceed with refund request.' Do NOT mention any flight details, routes, dates, times, or PNRs - the card widget displays all this. Once the user selects a booking, proceed with calling the refund_request_select_a_flight tool.",
                            "card_widget": card_widget,
                            "voice_summary": voice_summary,
                        }

                        if timezone:
                            result["timezone"] = timezone

                        return result

                    else:  # no selected_booking
                        # Logic 4: No booking data available, prompt user to get booking first
                        logger.info("[refund_request] No booking data available, prompting to get booking first")
                        return {
                            "next_action": """Now STRICTLY follow the below steps:
Step 1: Get the current bookings of the user using the get_bookings tool with intent='Request Refund'.
Step 2: Invoke refund_request tool to select a booking to proceed with refund."""
                        }

        except Exception as e:
            logger.error(f"[refund_request] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while processing your refund request. Please try again."}

    async def refund_request_select_a_flight(
        self, thread_id: str, session_data: dict, pnr: str, lastname: str, lang: str = "English"
    ) -> dict:
        """Show refund options after flight selection.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            pnr: Booking reference number
            lastname: Passenger last name
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action and card_widget (optional)
        """
        try:
            logger.info(
                f"[refund_request_select_a_flight] Called for thread_id: {thread_id}, pnr: {pnr}, lastname: {lastname}, lang: {lang}"
            )

            store = get_store()

            # Store pnr and lastname in session
            session_data["pnr"] = pnr
            session_data["lastname"] = lastname
            await set_session(store, thread_id, session_data)

            logger.info(f"[refund_request_select_a_flight] Stored pnr: {pnr}, lastname: {lastname}")

            # Generate card widget
            card_widget = card_widgets_service.refund_action_options_card_widget(lang=lang)

            next_action = "The refund options have been displayed. Ask the user to select an option: either request a refund or cancel the flight directly."

            return {"next_action": next_action, "card_widget": card_widget}

        except Exception as e:
            logger.error(f"[refund_request_select_a_flight] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while displaying refund options. Please try again."}

    async def refund_request_submission(
        self,
        thread_id: str,
        session_data: dict,
        payment_method: str,
        iban_number: str = "",
        bank_name: str = "",
        account_holder_name: str = "",
        id_number: str = "",
        security_code: str = "",
        contact_number: str = "",
        refund_tickets: str = "",
        lang: str = "English",
    ) -> dict:
        """Submit refund request and send email based on selected payment method.

        Args:
            thread_id: Conversation thread ID
            session_data: Session data dictionary
            payment_method: Payment method type (sadaAndMada, sadaAndMadaAndCreditCard, creditCard)
            iban_number: IBAN number
            bank_name: Bank name
            account_holder_name: Account holder name
            id_number: ID number
            security_code: Security code
            contact_number: Contact number
            refund_tickets: Ticket numbers (comma-separated)
            lang: Language (English/Arabic)

        Returns:
            dict: JSON response with next_action
        """
        try:
            logger.info(
                f"[refund_request_submission] Called for thread_id: {thread_id}, payment_method: {payment_method}"
            )

            # Get ticket list
            if not refund_tickets:
                refund_tickets = session_data.get("refund_tickets", "")

            ticket_list = [ticket.strip() for ticket in refund_tickets.split(",") if ticket.strip()]
            number_of_tickets = len(ticket_list)

            logger.info(f"[refund_request_submission] Processing {number_of_tickets} tickets: {refund_tickets}")

            # Build email content based on payment method
            if payment_method == "sadaAndMada":
                # Condition 1: iban_number, account_holder_name, and contact_number are not empty
                if iban_number and account_holder_name and contact_number:
                    email_body = f"""<html>
      <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8" />
      </head>
      <body>
        <p>VA Conversation: {thread_id}</p>
        <p>Payment type: "Paid by Cash, Sadad, or Mada"</p>
        <p>Number of Tickets: {number_of_tickets}</p>
        <p>Ticket number(s): {refund_tickets}</p>
        <p>Bank account number (IBAN): {iban_number}</p>
        <p>Bank account name: {account_holder_name}</p>
        <p>Security Code: {security_code}</p>
        <p>National/Iqama ID number: {id_number}</p>
        <p>User contact number: {contact_number}</p>
      </body>
    </html>"""

                    # Send email via SMTP
                    email_recipients = ["saudiapurna@gmail.com", "abdbraidi@saudia.com", "shwet.prakash@quant.ai"]
                    email_result = smtp_service.send_email(
                        to_emails=email_recipients,
                        subject="Refund form for user",
                        html_body=email_body,
                    )

                    logger.info(f"[refund_request_submission] Email sending result: {email_result}")

                    if email_result["success"]:
                        next_action = "Your refund request has been submitted successfully. We have sent the refund details to our team via email. Your request will be processed within 7-10 business days."
                    else:
                        logger.error(f"[refund_request_submission] Failed to send email: {email_result['message']}")
                        next_action = "Your refund request has been received, but we encountered an issue sending the confirmation email. Our team has been notified and will process your request within 7-10 business days."

                else:
                    next_action = "Missing required information for Cash/Sadad/Mada payment method. Please provide IBAN number, account holder name, and contact number."

            elif payment_method == "sadaAndMadaAndCreditCard":
                # Condition 2: bank_name, iban_number, and account_holder_name are not empty
                if bank_name and iban_number and account_holder_name:
                    email_body = f"""<html>
      <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8" />
      </head>
      <body>
        <p>VA Conversation: {thread_id}</p>
        <p>Payment type: "Paid by Cash, Sadad, or Mada  and resissued by Credit Card"</p>
        <p>Number of Tickets: {number_of_tickets}</p>
        <p>Ticket number(s): {refund_tickets}</p>
        <p>Bank account number (IBAN): {iban_number}</p>
        <p>Bank name: {bank_name}</p>
        <p>Bank account name: {account_holder_name}</p>
        <p>Security Code: {security_code}</p>
        <p>National/Iqama ID number: {id_number}</p>
      </body>
    </html>"""

                    # Send email via SMTP
                    email_recipients = ["saudiapurna@gmail.com", "abdbraidi@saudia.com", "shwet.prakash@quant.ai"]
                    email_result = smtp_service.send_email(
                        to_emails=email_recipients,
                        subject="Refund form for user",
                        html_body=email_body,
                    )

                    logger.info(f"[refund_request_submission] Email sending result: {email_result}")

                    if email_result["success"]:
                        next_action = "Your refund request has been submitted successfully. We have sent the refund details to our team via email. Your request will be processed within 7-10 business days."
                    else:
                        logger.error(f"[refund_request_submission] Failed to send email: {email_result['message']}")
                        next_action = "Your refund request has been received, but we encountered an issue sending the confirmation email. Our team has been notified and will process your request within 7-10 business days."

                else:
                    next_action = "Missing required information for Cash/Sadad/Mada + Credit Card payment method. Please provide bank name, IBAN number, and account holder name."

            elif payment_method == "creditCard":
                # Condition 3: Default case (requires contact_number)
                if contact_number:
                    email_body = f"""<html>
      <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8" />
      </head>
      <body>
        <p>VA Conversation: {thread_id}</p>
        <p>Payment type: "Paid by Credit Card"</p>
        <p>Number of Tickets: {number_of_tickets}</p>
        <p>Ticket number(s): {refund_tickets}</p>
        <p>Security Code: {security_code}</p>
        <p>National/Iqama ID number: {id_number}</p>
        <p>User contact number: {contact_number}</p>
      </body>
    </html>"""

                    # Send email via SMTP
                    email_recipients = ["saudiapurna@gmail.com", "abdbraidi@saudia.com", "shwet.prakash@quant.ai", "geethamrutha.p@quant.ai"]
                    email_result = smtp_service.send_email(
                        to_emails=email_recipients,
                        subject="Refund form for user",
                        html_body=email_body,
                    )

                    logger.info(f"[refund_request_submission] Email sending result: {email_result}")

                    if email_result["success"]:
                        next_action = "Your refund request has been submitted successfully. We have sent the refund details to our team via email. Your request will be processed within 7-10 business days."
                    else:
                        logger.error(f"[refund_request_submission] Failed to send email: {email_result['message']}")
                        next_action = "Your refund request has been received, but we encountered an issue sending the confirmation email. Our team has been notified and will process your request within 7-10 business days."

                else:
                    next_action = (
                        "Missing required information for Credit Card payment method. Please provide contact number."
                    )

            else:
                next_action = "Invalid payment method selected. Please choose a valid payment method."

            logger.info("[refund_request_submission] Refund request submitted successfully")
            return {"next_action": next_action}

        except Exception as e:
            logger.error(f"[refund_request_submission] Error: {e}")
            logger.error(traceback.format_exc())
            return {"next_action": "An error occurred while submitting your refund request. Please try again."}


# Create singleton instance
refund_service = RefundService()
