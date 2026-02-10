import datetime
import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from src.prompts.swarm_prompts.booking_prompt import BOOKING_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.tools.booking_tools import (
    add_to_cart,
    get_fare_options,
    get_passenger_details_and_cabin_class,
    get_travel_details,
    get_weather_information,
    manage_booking,
    reserve_flight,
    search_flights,
)
from src.tools.handoff_tools import (
    transfer_to_alfursan_agent,
    transfer_to_booking_management_agent,
    transfer_to_faq_agent,
)
from src.tools.supervisor_tools import greeting, request_human_handoff
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_current_date_string() -> str:
    """Get current date as formatted string for prompts."""
    return datetime.datetime.now().strftime("%B %d, %Y (%A)")


# Initialize LLM for Booking Agent
booking_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
    temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
)


def create_booking_agent(checkpointer=None, store=None):
    """
    Create the Booking Agent with handoff capability.

    Args:
        checkpointer: Optional checkpointer for conversation memory
        store: Optional store for session data

    Returns:
        Compiled Booking agent graph
    """
    current_date = get_current_date_string()
    system_prompt = BOOKING_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)

    # Create Booking agent with booking tools and handoff tools
    # Greeting tool is included since booking agent is the default agent
    agent = create_agent(
        model=booking_llm,
        tools=[
            greeting,  # Greeting tool for first interaction
            get_passenger_details_and_cabin_class,
            get_travel_details,  # Collect travel details after passenger/cabin selection
            search_flights,
            get_fare_options,
            add_to_cart,
            reserve_flight,
            manage_booking,  # Show booking details with manage booking option
            get_weather_information,  # Weather information tool
            transfer_to_booking_management_agent,  # Can hand off to booking management agent
            transfer_to_faq_agent,  # Can hand off to FAQ agent
            transfer_to_alfursan_agent,  # Can hand off to AlFursan agent
            request_human_handoff,  # Escalate to human agent when needed
        ],
        system_prompt=system_prompt,
        name="BookingAgent",
        checkpointer=checkpointer,
        store=store,
    )

    logger.info("Booking Agent created successfully")
    return agent
