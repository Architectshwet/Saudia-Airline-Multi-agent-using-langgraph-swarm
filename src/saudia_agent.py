"""
Main Saudia TC Agent module - Initializes and manages the agent lifecycle
"""

from langgraph.checkpoint.memory import MemorySaver

from src.agents.orchestrator import create_saudia_orchestrator
from src.state.checkpointer import get_checkpointer
from src.state.store import get_store
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global agent instance
_saudia_agent = None


def create_saudia_agent(use_memory_checkpointer: bool = False):
    """Create and compile the Saudia TC agent with checkpointer and store.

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

    # Create the orchestrator with StateGraph (pass both checkpointer and store)
    saudia_agent = create_saudia_orchestrator(checkpointer=checkpointer, store=store)

    logger.info("Saudia TC Agent compiled successfully with checkpointer and store")
    return saudia_agent


def initialize_saudia_agent(use_memory_checkpointer: bool = False):
    """Initialize the global Saudia TC agent instance.

    Args:
        use_memory_checkpointer: If True, uses in-memory checkpointer (for dev/testing/fallback).
        If False, uses PostgreSQL checkpointer (for production).
        Default is False.

    Must be called after checkpointer.setup() has been awaited (when using PostgreSQL).
    This is typically called during application lifespan startup.

    Raises:
        Exception: If agent creation fails, the exception is propagated to the caller.
    """
    global _saudia_agent
    if _saudia_agent is None:
        _saudia_agent = create_saudia_agent(use_memory_checkpointer=use_memory_checkpointer)
    return _saudia_agent


def get_saudia_agent():
    """Get the Saudia TC agent instance.

    Raises:
        RuntimeError: If the agent hasn't been initialized yet.
    """
    if _saudia_agent is None:
        raise RuntimeError(
            "Saudia TC agent has not been initialized. "
            "Call initialize_saudia_agent() after checkpointer.setup() in application lifespan."
        )
    return _saudia_agent


def reset_saudia_agent():
    """Reset the global Saudia TC agent instance.

    This allows re-initialization with different settings (e.g., fallback to memory checkpointer).
    Should be called before re-initializing if the first initialization attempt failed.
    """
    global _saudia_agent
    _saudia_agent = None
    logger.info("Saudia TC Agent reset")


def create_saudia_agent_dev():
    """Create the Saudia TC agent for LangGraph dev server.

    This uses an in-memory checkpointer that doesn't require async setup,
    making it suitable for use with `langgraph dev` command.
    """
    return create_saudia_agent(use_memory_checkpointer=True)
