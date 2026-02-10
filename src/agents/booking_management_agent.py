import datetime
import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from src.prompts.swarm_prompts.booking_management_prompt import BOOKING_MANAGEMENT_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.tools.booking_management_tools import (
    add_baggage,
    add_meal,
    add_special_assistance,
    cancel_flight,
    check_checkin_eligibility,
    check_disruptions,
    check_eligibility_for_change_flight,
    check_in,
    disruption_management,
    get_booking_by_lastname_pnr,
    get_bookings,
    get_meal_options,
    get_special_assistance_services,
    refund_payment_options,
    refund_request,
    refund_request_select_a_flight,
    refund_request_submission,
    refund_selection,
    refund_status_check,
    search_alternative_flights_for_change_flight,
    seat_change,
    select_booking_for_change_flight,
    select_booking_meal,
    select_booking_special_assistance,
    select_booking_to_upgrade_cabin_class,
    select_contact_details_to_update_on_booking,
    select_ticket_to_send_in_mail,
    select_ticket_update_contact_info,
    send_otp,
    send_ticket_to_mail,
    terms_and_conditions_check_in,
    update_contact_details_on_booking,
    upgrade_cabin_class,
    verify_email_sms_card,
    verify_otp,
)
from src.tools.booking_tools import add_to_cart, get_fare_options, reserve_flight
from src.tools.handoff_tools import transfer_to_alfursan_agent, transfer_to_booking_agent, transfer_to_faq_agent
from src.tools.supervisor_tools import request_human_handoff
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_current_date_string() -> str:
    """Get current date as formatted string for prompts."""
    return datetime.datetime.now().strftime("%B %d, %Y (%A)")


# Initialize LLM for Booking Management Agent
booking_management_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
    temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
)


def create_booking_management_agent(checkpointer=None, store=None):
    """
    Create the Booking Management Agent with handoff capability.

    Args:
        checkpointer: Optional checkpointer for conversation memory
        store: Optional store for session data

    Returns:
        Compiled Booking Management agent graph
    """
    current_date = get_current_date_string()
    system_prompt = BOOKING_MANAGEMENT_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)

    # Create Booking Management agent with booking management tools and handoff tools
    agent = create_agent(
        model=booking_management_llm,
        tools=[
            get_bookings,
            get_booking_by_lastname_pnr,
            select_booking_to_upgrade_cabin_class,
            upgrade_cabin_class,
            add_baggage,
            check_in,
            check_checkin_eligibility,
            terms_and_conditions_check_in,
            select_booking_special_assistance,
            get_special_assistance_services,
            add_special_assistance,
            cancel_flight,
            select_booking_meal,
            get_meal_options,
            add_meal,
            seat_change,
            disruption_management,
            check_disruptions,
            select_ticket_to_send_in_mail,
            send_ticket_to_mail,
            select_ticket_update_contact_info,
            verify_email_sms_card,
            send_otp,
            verify_otp,
            select_contact_details_to_update_on_booking,
            update_contact_details_on_booking,
            # refund_selection,
            refund_status_check,
            refund_payment_options,
            refund_request,
            refund_request_select_a_flight,
            refund_request_submission,
            select_booking_for_change_flight,  # Select booking for change flight
            check_eligibility_for_change_flight,  # Check eligibility for change flight
            search_alternative_flights_for_change_flight,  # Search alternative flights for change flight
            get_fare_options,  # Get fare options for change flight
            add_to_cart,  # Add selected flight to cart for change flight
            reserve_flight,  # Reserve/complete the flight booking for change flight
            transfer_to_booking_agent,  # Can hand off to booking agent
            transfer_to_faq_agent,  # Can hand off to FAQ agent
            transfer_to_alfursan_agent,  # Can hand off to AlFursan agent
            request_human_handoff,  # Escalate to human agent when needed
        ],
        system_prompt=system_prompt,
        name="BookingManagementAgent",
        checkpointer=checkpointer,
        store=store,
    )

    logger.info("Booking Management Agent created successfully")
    return agent
