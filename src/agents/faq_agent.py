import datetime
import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from src.prompts.swarm_prompts.faq_prompt import FAQ_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.tools.faq_tools import get_faq_answer
from src.tools.handoff_tools import (
    transfer_to_alfursan_agent,
    transfer_to_booking_agent,
    transfer_to_booking_management_agent,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_current_date_string() -> str:
    """Get current date as formatted string for prompts."""
    return datetime.datetime.now().strftime("%B %d, %Y (%A)")


# Initialize LLM for FAQ Agent
faq_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
    temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
)


def create_faq_agent(checkpointer=None, store=None):
    """
    Create the FAQ Agent with handoff capability.

    Args:
        checkpointer: Optional checkpointer for conversation memory
        store: Optional store for session data

    Returns:
        Compiled FAQ agent graph
    """
    current_date = get_current_date_string()
    system_prompt = FAQ_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)

    # Create FAQ agent with FAQ tools and handoff tools
    agent = create_agent(
        model=faq_llm,
        tools=[
            get_faq_answer,
            transfer_to_booking_agent,  # Can hand off to booking agent
            transfer_to_booking_management_agent,  # Can hand off to booking management agent
            transfer_to_alfursan_agent,  # Can hand off to AlFursan agent
        ],
        system_prompt=system_prompt,
        name="FAQAgent",
        checkpointer=checkpointer,
        store=store,
    )

    logger.info("FAQ Agent created successfully")
    return agent
