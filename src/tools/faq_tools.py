"""
FAQ Agent Tools
"""

import traceback

from langchain_core.tools import tool

from src.services.rag_service import rag_service
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
async def get_faq_answer(question: str) -> dict:
    """
    Search the Saudia knowledge base for answers about policies, procedures, and services.

    Use this for questions about:
    - Baggage allowances and fees
    - Check-in procedures (online/airport)
    - Alfursan loyalty program (tiers, miles, benefits)
    - Travel document requirements
    - Special services (wheelchair, pets, unaccompanied minors)
    - Refund and cancellation policies
    - Cabin class features and differences

    Args:
        question: The user's question
    """
    logger.info(f"[get_faq_answer_tool] Called with question: {question}")

    try:
        # Call RAG service to search FAQ
        result = await rag_service.search_faq(question=question, top_k=3)

        logger.info("[get_faq_answer_tool] FAQ search completed successfully")
        return result

    except Exception as e:
        logger.error(f"[get_faq_answer_tool] Error: {e}")
        logger.error(traceback.format_exc())
        return {
            "next_action": "I apologize, but I encountered an error while searching for information. Please visit the Saudia website at https://www.saudia.com for assistance."
        }
