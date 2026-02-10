from langgraph.checkpoint.memory import MemorySaver
from langgraph_swarm import create_swarm

from src.agents.alfursan_agent import create_alfursan_agent
from src.agents.booking_agent import create_booking_agent
from src.agents.booking_management_agent import create_booking_management_agent
from src.agents.faq_agent import create_faq_agent
from src.state.checkpointer import get_checkpointer
from src.state.store import get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global agent instance - initialized lazily after checkpointer setup
_saudia_swarm_agent = None


def create_saudia_swarm_agent(use_memory_checkpointer: bool = False):
    """Create and compile the Saudia swarm agent with checkpointer and store.

    Args:
        use_memory_checkpointer: If True, uses in-memory checkpointer (for dev/testing).
                                 If False, uses PostgreSQL checkpointer (for production).
                                 Default is False.

    Note: When use_memory_checkpointer=False (production mode), this should only be
    called after the checkpointer has been set up (i.e., after checkpointer.setup()
    has been awaited in the lifespan).
    """
    if use_memory_checkpointer:
        checkpointer = MemorySaver()
        logger.info("Using in-memory checkpointer for development")
    else:
        checkpointer = get_checkpointer()

    store = get_store()

    # Create agents with checkpointer and store
    booking_agent = create_booking_agent(checkpointer=checkpointer, store=store)
    booking_management_agent = create_booking_management_agent(checkpointer=checkpointer, store=store)
    faq_agent = create_faq_agent(checkpointer=checkpointer, store=store)
    alfursan_agent = create_alfursan_agent(checkpointer=checkpointer, store=store)

    swarm = create_swarm(
        [booking_agent, booking_management_agent, faq_agent, alfursan_agent],
        default_active_agent="BookingAgent",  # Booking agent is the default agent
    )

    saudia_agent = swarm.compile(checkpointer=checkpointer, store=store)
    logger.info("Saudia Swarm Agent compiled successfully")
    return saudia_agent


def initialize_saudia_swarm_agent(use_memory_checkpointer: bool = False):
    """Initialize the global Saudia swarm agent instance.

    Args:
        use_memory_checkpointer: If True, uses in-memory checkpointer (for dev/testing/fallback).
        If False, uses PostgreSQL checkpointer (for production).
        Default is False.

    Must be called after checkpointer.setup() has been awaited (when using PostgreSQL).
    This is typically called during application lifespan startup.

    Raises:
        Exception: If agent creation fails, the exception is propagated to the caller.
    """
    global _saudia_swarm_agent
    if _saudia_swarm_agent is None:
        _saudia_swarm_agent = create_saudia_swarm_agent(use_memory_checkpointer=use_memory_checkpointer)
    return _saudia_swarm_agent


def get_saudia_swarm_agent():
    """Get the Saudia swarm agent instance.

    Raises:
        RuntimeError: If the agent hasn't been initialized yet.
    """
    if _saudia_swarm_agent is None:
        raise RuntimeError(
            "Saudia swarm agent has not been initialized. "
            "Call initialize_saudia_swarm_agent() after checkpointer.setup() in application lifespan."
        )
    return _saudia_swarm_agent


def reset_saudia_swarm_agent():
    """Reset the global Saudia swarm agent instance.

    This allows re-initialization with different settings (e.g., fallback to memory checkpointer).
    Should be called before re-initializing if the first initialization attempt failed.
    """
    global _saudia_swarm_agent
    _saudia_swarm_agent = None
    logger.info("Saudia Swarm Agent reset")


def create_saudia_swarm_agent_dev():
    """Create the Saudia swarm agent for LangGraph dev server.

    This uses an in-memory checkpointer that doesn't require async setup,
    making it suitable for use with `langgraph dev` command.
    """
    return create_saudia_swarm_agent(use_memory_checkpointer=True)
