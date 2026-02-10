"""
Supervisor Tools - Greeting tool + Routing tools
"""

import traceback
from typing import Literal

from langchain_core.tools import tool
from langgraph.config import get_config

from src.services.supervisor_service import supervisor_service
from src.state.store import get_session, get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)


# =============================================================================
# ROUTING TOOLS
# =============================================================================


@tool
def route_to_faq_agent(query: str) -> str:
    """Route to FAQ Agent for general questions about policies, baggage, check-in, AlFursan, travel info.

    Use this when user asks about:
    - Baggage allowance and policies
    - Check-in procedures
    - AlFursan loyalty program
    - Travel documents and visas
    - In-flight services
    - General airline information

    Args:
        query: A brief description of what the user is asking about

    Returns:
        Signal to route to FAQ agent
    """
    return f"ROUTE_TO_FAQ|{query}"


@tool
def route_to_booking_agent(query: str) -> str:
    """Route to Booking Agent for searching flights and creating new bookings.

    Use this when user wants to:
    - Search for available flights
    - Book a new flight
    - Get flight options and pricing

    Args:
        query: A brief description of the booking request

    Returns:
        Signal to route to Booking agent
    """
    return f"ROUTE_TO_BOOKING|{query}"


@tool
def route_to_booking_management_agent(query: str) -> str:
    """Route to Booking Management Agent for managing existing bookings.

    Use when user wants to:
    - View/retrieve bookings (by PNR, lastname, or all bookings)
    - Upgrade cabin class
    - Add baggage
    - Check-in for flight
    - Add special assistance services
    - Choose/add meal preferences
    - Cancel flight
    - Change seat
    - Check flight status or disruptions

    Args:
        query: A brief description of what needs to be done with the booking

    Returns:
        Signal to route to Booking Management agent
    """
    return f"ROUTE_TO_BOOKING_MANAGEMENT|{query}"


# =============================================================================
# GREETING TOOL
# =============================================================================


@tool
async def greeting(language: str, intent: Literal["language_selection", "others"] = "others") -> dict:
    """Use this tool at the start of the conversation to greet the user.

    Args:
        language: Language used by the user. It can only be either English or Arabic. Derive from the user query, never ask the user.
        intent: Intent type - "language_selection" for initial greeting with card widget, "others" for simple greeting

    Returns:
        dict: JSON response with next_action, user_first_name, and optionally card_widget and see_more_topics
    """
    try:
        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        if not thread_id:
            return "Say EXACTLY this to the user (no additions): 'Hello, I'm Ahmed. How can I help you today?'"

        logger.info(f"Greeting user for thread {thread_id}, language: {language}, intent: {intent}")

        # Get store and session data
        store = get_store()
        session_data = await get_session(store, thread_id)

        # Get alfursan_id and jwt_token from session (stored by supervisor node)
        alfursan_id = session_data.get("alfursan_id")
        jwt_token = session_data.get("jwt_token")

        logger.info(
            f"🎫 Greeting tool started - alfursan_id: {alfursan_id} / jwt_token: {jwt_token[:20]}..."
            if jwt_token
            else f"🎫 Greeting tool started - alfursan_id: {alfursan_id} / jwt_token: None"
        )

        # Call service layer to initialize session
        greeting_message = await supervisor_service.initialize_session_and_greet(
            thread_id=thread_id, language=language, alfursan_id=alfursan_id, jwt_token=jwt_token, intent=intent
        )

        logger.info(f"[greeting] Next action: {greeting_message['next_action']}")
        return greeting_message

    except Exception as e:
        logger.error(f"Error in greeting: {e}")
        logger.error(traceback.format_exc())
        return "Say EXACTLY this to the user (no additions): 'Hello, I'm Ahmed. How can I help you today?'\n\nIf user has asked something, proceed calling the appropriate tool."


@tool
async def request_human_handoff() -> dict:
    """Escalate to human agent when user is frustrated or explicitly requests human assistance.

    Use this tool if the user appears highly frustrated, explicitly requests to speak with
    a person, or if an analysis of the conversation indicates unresolved issues or dissatisfaction.

    This tool is used to escalate the interaction to a human agent.

    Returns:
        dict: Confirmation message for human handoff
    """
    try:
        logger.info("[request_human_handoff] User requesting human agent escalation")

        # Get config and thread_id
        config = get_config()
        thread_id = config.get("configurable", {}).get("thread_id")

        # Call supervisor service for human handoff
        result = await supervisor_service.request_human_handoff(thread_id)

        return result
    except Exception as e:
        logger.error(f"[request_human_handoff] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "next_action": "I understand you'd like to speak with a human agent. I'll connect you to our team shortly."
        }


# =============================================================================
# EXPORTS
# =============================================================================

# Session tools (greeting only)
SESSION_TOOLS = [greeting]

# Routing tools for supervisor
SUPERVISOR_ROUTING_TOOLS = [route_to_faq_agent, route_to_booking_agent, route_to_booking_management_agent]

# Human handoff tool (available to all agents)
HUMAN_HANDOFF_TOOL = [request_human_handoff]

# All supervisor tools (session + routing)
SUPERVISOR_TOOLS = SESSION_TOOLS + SUPERVISOR_ROUTING_TOOLS
