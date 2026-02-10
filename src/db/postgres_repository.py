"""
PostgreSQL Repository - Database operations for Saudia TC Agent
"""

import json
import logging
from typing import Any

from src.state.checkpointer import get_pool

logger = logging.getLogger(__name__)


# SQL for conversation history table - normalized structure
_CONVERSATION_HISTORY_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS conversation_history (
    id SERIAL PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    agent_name TEXT NOT NULL DEFAULT 'SaudiaAgent',
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

_CONVERSATION_HISTORY_INDEX_CONVERSATION_ID = """
CREATE INDEX IF NOT EXISTS idx_conversation_history_conversation_id ON conversation_history(conversation_id)
"""

_CONVERSATION_HISTORY_INDEX_CREATED_AT = """
CREATE INDEX IF NOT EXISTS idx_conversation_history_created_at ON conversation_history(created_at DESC)
"""

_CONVERSATION_HISTORY_INDEX_AGENT = """
CREATE INDEX IF NOT EXISTS idx_conversation_history_agent ON conversation_history(agent_name)
"""

_CONVERSATION_HISTORY_INDEX_ROLE = """
CREATE INDEX IF NOT EXISTS idx_conversation_history_role ON conversation_history(role)
"""

# SQL for session store table - for debugging session data
_SESSION_STORE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS session_store (
    id SERIAL PRIMARY KEY,
    thread_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(thread_id, key)
)
"""

_SESSION_STORE_INDEX_THREAD_ID = """
CREATE INDEX IF NOT EXISTS idx_session_store_thread_id ON session_store(thread_id)
"""

_SESSION_STORE_INDEX_CREATED_AT = """
CREATE INDEX IF NOT EXISTS idx_session_store_created_at ON session_store(created_at DESC)
"""


async def initialize_conversation_table():
    """
    Create the conversation_history table if it doesn't exist.
    Should be called on application startup.
    """
    pool = get_pool()
    if not pool:
        logger.warning("Database pool not available. Cannot initialize conversation history table.")
        return

    async with pool.connection() as conn:
        try:
            # Execute each SQL statement separately
            await conn.execute(_CONVERSATION_HISTORY_TABLE_SQL)
            await conn.execute(_CONVERSATION_HISTORY_INDEX_CONVERSATION_ID)
            await conn.execute(_CONVERSATION_HISTORY_INDEX_CREATED_AT)
            await conn.execute(_CONVERSATION_HISTORY_INDEX_AGENT)
            await conn.execute(_CONVERSATION_HISTORY_INDEX_ROLE)
            logger.info("✅ Conversation history table initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize conversation history table: {e}")
            raise


async def initialize_session_store_table():
    """
    Create the session_store table if it doesn't exist.
    Should be called on application startup.
    """
    pool = get_pool()
    if not pool:
        logger.warning("Database pool not available. Cannot initialize session store table.")
        return

    async with pool.connection() as conn:
        try:
            # Execute each SQL statement separately
            await conn.execute(_SESSION_STORE_TABLE_SQL)
            await conn.execute(_SESSION_STORE_INDEX_THREAD_ID)
            await conn.execute(_SESSION_STORE_INDEX_CREATED_AT)
            logger.info("✅ Session store table initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize session store table: {e}")
            raise


async def append_message_to_conversation(
    conversation_id: str, role: str, content: str, agent_name: str = "SaudiaAgent"
) -> dict[str, Any]:
    """
    Insert a new message row into the conversation history table.

    Args:
        conversation_id: Unique conversation identifier (thread_id)
        role: "user", "assistant", or "tool"
        content: Message content
        agent_name: Name of the agent (default: "SaudiaAgent")

    Returns:
        Dict with operation result info
    """
    pool = get_pool()
    if not pool:
        logger.warning("Database pool not available. Cannot append message to conversation.")
        return {"success": False, "error": "Database pool not available"}

    async with pool.connection() as conn:
        try:
            # Insert new message row - psycopg style
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO conversation_history (
                        conversation_id,
                        agent_name,
                        role,
                        content,
                        created_at
                    )
                    VALUES (%s, %s, %s, %s, NOW())
                    RETURNING id, conversation_id, role, created_at
                    """,
                    (conversation_id, agent_name, role, content),
                )
                result = await cur.fetchone()

            if result:
                return {
                    "id": result[0],
                    "conversation_id": result[1],
                    "role": result[2],
                    "created_at": result[3].isoformat(),
                    "success": True,
                }
            else:
                return {"success": False, "error": "No result returned from insert"}

        except Exception as e:
            logger.error(f"Failed to append message to conversation {conversation_id}: {e}")
            # Don't raise - we don't want to break the conversation flow if DB insert fails
            return {"success": False, "error": str(e)}


async def upsert_session_data(thread_id: str, key: str, value: Any) -> dict[str, Any]:
    """
    Insert or update session data for a thread.
    Uses PostgreSQL's ON CONFLICT for atomic upsert.

    Args:
        thread_id: Unique thread/conversation identifier
        key: Field key (e.g., "alfursan_id", "jwt_token", etc.)
        value: Data to store (will be converted to JSON)

    Returns:
        Dict with operation result
    """
    pool = get_pool()
    if not pool:
        logger.warning("Database pool not available. Cannot upsert session data.")
        return {"success": False, "error": "Database pool not available"}

    async with pool.connection() as conn:
        try:
            # Convert value to JSON string for PostgreSQL JSONB
            # If value is already a dict, use it; otherwise wrap it
            if not isinstance(value, dict):
                value_json = json.dumps({"value": value})
            else:
                value_json = json.dumps(value)

            # Upsert using ON CONFLICT - psycopg style with cursor
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO session_store (thread_id, key, value, created_at, updated_at)
                    VALUES (%s, %s, %s::jsonb, NOW(), NOW())
                    ON CONFLICT (thread_id, key)
                    DO UPDATE SET
                        value = EXCLUDED.value,
                        updated_at = NOW()
                    RETURNING id, thread_id, key, created_at, updated_at
                    """,
                    (thread_id, key, value_json),
                )
                result = await cur.fetchone()

            if result:
                return {
                    "id": result[0],
                    "thread_id": result[1],
                    "key": result[2],
                    "created_at": result[3].isoformat(),
                    "updated_at": result[4].isoformat(),
                    "success": True,
                }
            else:
                return {"success": False, "error": "No result returned from upsert"}

        except Exception as e:
            logger.error(f"Failed to upsert session data for {thread_id}/{key}: {e}")
            raise
