import datetime
import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from src.prompts.swarm_prompts.alfursan_prompt import ALFURSAN_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.tools.alfursan_tools import (
    add_alfursan_to_booking,
    alfursan_fields_to_update,
    check_if_alfursan_present,
    get_alfursan_id,
    get_booking_by_lastname_pnr,
    # AlFursan booking management tools
    get_bookings,
    get_phone_number_for_emd,
    hotel_recommendations,
    plan_itinerary,
    present_alfursan_program_form,
    select_government_service,
    select_specific_government_service,
    send_email_otp,
    send_otp_for_alfursan,
    send_otp_for_emd,
    send_phone_otp,
    ticket_emd,
    update_alfursan,
    update_alfursan_date_of_birth,
    update_alfursan_email,
    update_alfursan_nationality,
    update_alfursan_passport_number,
    update_alfursan_phone_number,
    verify_phone_for_emd,
)
from src.tools.handoff_tools import (
    transfer_to_booking_agent,
    transfer_to_booking_management_agent,
    transfer_to_faq_agent,
)
from src.tools.supervisor_tools import request_human_handoff
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_current_date_string() -> str:
    """Get current date as formatted string for prompts."""
    return datetime.datetime.now().strftime("%B %d, %Y (%A)")


# Initialize LLM for AlFursan Agent
alfursan_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
    temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
)


def create_alfursan_agent(checkpointer=None, store=None):
    """
    Create the AlFursan Agent with handoff capability.

    Args:
        checkpointer: Optional checkpointer for conversation memory
        store: Optional store for session data

    Returns:
        Compiled AlFursan agent graph
    """
    current_date = get_current_date_string()
    system_prompt = ALFURSAN_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)

    # Create AlFursan agent with all AlFursan tools and handoff tools
    agent = create_agent(
        model=alfursan_llm,
        tools=[
            # Profile update tools
            alfursan_fields_to_update,
            update_alfursan,
            update_alfursan_passport_number,
            update_alfursan_date_of_birth,
            update_alfursan_nationality,
            update_alfursan_phone_number,
            update_alfursan_email,
            # OTP verification tools
            send_email_otp,
            send_phone_otp,
            # AlFursan services
            get_alfursan_id,
            send_otp_for_alfursan,
            hotel_recommendations,
            plan_itinerary,
            # EMD ticketing tools
            get_phone_number_for_emd,
            send_otp_for_emd,
            verify_phone_for_emd,
            ticket_emd,
            # AlFursan booking management tools
            get_bookings,
            get_booking_by_lastname_pnr,
            check_if_alfursan_present,
            present_alfursan_program_form,
            add_alfursan_to_booking,
            # Government services
            select_government_service,
            select_specific_government_service,
            # Handoff tools
            transfer_to_booking_agent,
            transfer_to_booking_management_agent,
            transfer_to_faq_agent,
            request_human_handoff,  # Escalate to human agent when needed
        ],
        system_prompt=system_prompt,
        name="AlFursanAgent",
        checkpointer=checkpointer,
        store=store,
    )

    logger.info("AlFursan Agent created successfully")
    return agent
