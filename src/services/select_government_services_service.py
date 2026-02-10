"""
Select Government Services - Handles government service selection
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)


class SelectGovernmentServicesService:
    """Service class for selecting government services."""

    def __init__(self):
        """Initialize the select government services service."""
        self.logger = logger

    async def select_government_service(self, lang: str = "English") -> dict:
        """Display government service options card widget.

        Args:
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with card_widget and voice_summary
        """
        self.logger.info(f"[select_government_service] Called with lang: {lang}")

        try:
            # Determine language code
            language_code = "en-US" if lang.lower() == "english" else "ar-SA"

            # Set labels based on language
            if lang.lower() == "english":
                labels = {
                    "topHelperText": "Please select your government service query below",
                    "newBookingOptionLabel": "New Booking",
                    "existingBookingOptionLabel": "Existing Booking",
                    "eWalletInquiryOptionLabel": "E-Wallet Inquiry",
                    "newBookingActionPrompt": "Government Service: New Booking",
                    "existingBookingActionPrompt": "Government Service: Existing Booking",
                    "eWalletInquiryActionPrompt": "Government Service: E-Wallet Inquiry",
                }
                voice_summary = "Please select your government service query from the options below."
            else:
                labels = {
                    "topHelperText": "يرجى اختيار استفسارك عن الخدمة الحكومية أدناه",
                    "newBookingOptionLabel": "حجز جديد",
                    "existingBookingOptionLabel": "حجز قائم",
                    "eWalletInquiryOptionLabel": "استعلام عن المحفظة الإلكترونية",
                    "newBookingActionPrompt": "الخدمة الحكومية: حجز جديد",
                    "existingBookingActionPrompt": "الخدمة الحكومية: حجز قائم",
                    "eWalletInquiryActionPrompt": "الخدمة الحكومية: استعلام عن المحفظة الإلكترونية",
                }
                voice_summary = "يرجى اختيار استفسارك عن الخدمة الحكومية من الخيارات أدناه."

            # Build card widget
            card_widget = {
                "template": "custom_card",
                "type": "services_menu",
                "labels": labels,
                "payload": {},
                "actions": [
                    {
                        "id": "newBooking",
                        "label": "newBookingOptionLabel",
                        "type": "prompt",
                        "prompt": "newBookingActionPrompt",
                        "variant": "primary",
                    },
                    {
                        "id": "existingBooking",
                        "label": "existingBookingOptionLabel",
                        "type": "prompt",
                        "prompt": "existingBookingActionPrompt",
                        "variant": "primary",
                    },
                    {
                        "id": "eWalletInquiry",
                        "label": "eWalletInquiryOptionLabel",
                        "type": "prompt",
                        "prompt": "eWalletInquiryActionPrompt",
                        "variant": "primary",
                    },
                ],
                "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
            }

            self.logger.info(f"[select_government_service] Card widget created: {card_widget}\n\n")

            return {
                "next_action": "Tell the user ONLY this: 'Please select your government service query from the options below.' Do NOT read out the options - the card widget displays all this. Once the user selects the government service, proceed calling the select_specific_government_service tool.",
                "card_widget": card_widget,
                "voice_summary": voice_summary,
            }

        except Exception as e:
            self.logger.error(f"[select_government_service] Error: {e}")
            return {
                "next_action": "An error occurred while displaying government service options. Please try again."
            }

    async def select_specific_government_service(self, service_name: str, lang: str = "English") -> dict:
        """Display specific government service details card widget based on service selected.

        Args:
            service_name: Selected service name by the user (New Booking, Existing Booking, E-Wallet Inquiry)
            lang: Language (English or Arabic)

        Returns:
            dict: JSON response with card_widget and voice_summary
        """
        self.logger.info(f"[select_specific_government_service] Called with service_name: {service_name}, lang: {lang}")

        try:
            # Determine language code
            language_code = "en-US" if lang.lower() == "english" else "ar-SA"

            # Normalize service name for comparison (check both English and Arabic)
            service_normalized = service_name.strip()

            # NEW BOOKING
            if service_normalized in ["New Booking", "حجز جديد"]:
                if lang.lower() == "english":
                    labels = {
                        "topHelperText": "You can now issue a new government ticket through Etimad platform by clicking below",
                        "actionLabel": "Etimad Platform",
                    }
                    redirect_url = "https://portal.etimad.sa/en-us/services/servicedetails?ServiceGuid=3fe6dc13-76ad-4cc0-8628-00dd1de39bb6"
                    voice_summary = "You can now issue a new government ticket through Etimad platform by clicking below."
                else:
                    labels = {
                        "topHelperText": "يمكنك الآن إصدار تذكرة حكومية جديدة من خلال منصة اعتماد عبر النقر أدناه",
                        "actionLabel": "منصة اعتماد",
                    }
                    redirect_url = "https://portal.etimad.sa/ar-sa/services/servicedetails?ServiceGuid=3fe6dc13-76ad-4cc0-8628-00dd1de39bb6"
                    voice_summary = "يمكنك الآن إصدار تذكرة حكومية جديدة من خلال منصة اعتماد عبر النقر أدناه."

                card_widget = {
                    "template": "custom_card",
                    "type": "labeled_action",
                    "labels": labels,
                    "payload": {},
                    "actions": [
                        {
                            "id": "newBooking",
                            "label": "actionLabel",
                            "type": "redirect",
                            "redirectUrl": redirect_url,
                            "variant": "primary",
                        }
                    ],
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                }

            # EXISTING BOOKING
            elif service_normalized in ["Existing Booking", "حجز قائم"]:
                if lang.lower() == "english":
                    labels = {
                        "topHelperText": "You can now manage and modify your government ticket reservation and manage your government digital wallet by clicking below",
                        "actionLabel": "Manage Digital Wallet",
                    }
                    redirect_url = "https://www.saudia.com/Govt/GovernmentFares?utm_source=gcc&utm_medium=inbound_call&utm_campaign=govt_adoption&sc_lang=en&sc_country=SA"
                    voice_summary = "You can now manage and modify your government ticket reservation and manage your government digital wallet by clicking below."
                else:
                    labels = {
                        "topHelperText": "يمكنك الآن إدارة وتعديل حجز تذكرتك الحكومية وإدارة محفظتك الرقمية الحكومية من خلال النقر أدناه",
                        "actionLabel": "إدارة المحفظة الرقمية",
                    }
                    redirect_url = "https://www.saudia.com/Govt/GovernmentFares?utm_source=gcc&utm_medium=inbound_call&utm_campaign=govt_adoption&sc_lang=ar&sc_country=SA"
                    voice_summary = "يمكنك الآن إدارة وتعديل حجز تذكرتك الحكومية وإدارة محفظتك الرقمية الحكومية من خلال النقر أدناه."

                card_widget = {
                    "template": "custom_card",
                    "type": "labeled_action",
                    "labels": labels,
                    "payload": {},
                    "actions": [
                        {
                            "id": "existingBookingAction",
                            "label": "actionLabel",
                            "type": "redirect",
                            "redirectUrl": redirect_url,
                            "variant": "primary",
                        }
                    ],
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                }

            # E-WALLET INQUIRY
            elif service_normalized in ["E-Wallet Inquiry", "استعلام عن المحفظة الإلكترونية"]:
                if lang.lower() == "english":
                    labels = {
                        "topHelperText": "To view frequently asked questions regarding the Government Digital Wallet (GovClick), please click the button below",
                        "actionLabel": "e-Wallet FAQs",
                    }
                    redirect_url = "https://www.saudia.com/pages/help/faqs/governmentprogram-faq?sc_lang=en-SA"
                    voice_summary = "To view frequently asked questions regarding the Government Digital Wallet, please click the button below."
                else:
                    labels = {
                        "topHelperText": "لعرض الأسئلة الشائعة حول المحفظة الرقمية الحكومية (GovClick)، يرجى النقر على الزر أدناه",
                        "actionLabel": "الأسئلة الشائعة عن المحفظة الإلكترونية",
                    }
                    redirect_url = "https://www.saudia.com/pages/help/faqs/governmentprogram-faq?sc_lang=ar-SA"
                    voice_summary = "لعرض الأسئلة الشائعة حول المحفظة الرقمية الحكومية، يرجى النقر على الزر أدناه."

                card_widget = {
                    "template": "custom_card",
                    "type": "labeled_action",
                    "labels": labels,
                    "payload": {},
                    "actions": [
                        {
                            "id": "e-WalletFAQsAction",
                            "label": "actionLabel",
                            "type": "redirect",
                            "redirectUrl": redirect_url,
                            "variant": "primary",
                        }
                    ],
                    "config": {"language": language_code, "vertical": "airline", "customer": "saudia"},
                }

            else:
                # Invalid service name
                self.logger.error(f"[select_specific_government_service] Invalid service_name: {service_name}")
                return {
                    "next_action": "Tell the user: I couldn't find that service. Please select from: New Booking, Existing Booking, or E-Wallet Inquiry."
                }

            self.logger.info(f"[select_specific_government_service] Card widget created: {card_widget}\n\n")

            return {
                "next_action": "Tell the user ONLY this: 'Here is the information for your selected government service.' Do NOT read out the details - the card widget displays all this.",
                "card_widget": card_widget,
                "voice_summary": voice_summary,
            }

        except Exception as e:
            self.logger.error(f"[select_specific_government_service] Error: {e}")
            return {
                "next_action": "An error occurred while displaying the government service details. Please try again."
            }


# Create singleton instance
select_government_services_service = SelectGovernmentServicesService()
