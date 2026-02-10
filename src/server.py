"""
FastAPI server for Saudia TC Agent
"""

import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from pydantic import BaseModel

from src.agents.multi_agent import (
    initialize_saudia_swarm_agent,
    reset_saudia_swarm_agent,
)
from src.saudia_agent import get_saudia_agent, initialize_saudia_agent, reset_saudia_agent
from src.state.checkpointer import get_checkpointer, get_pool
from src.services.card_widgets_service import card_widgets_service
from src.utils.logger import get_logger

logger = get_logger(__name__)

# CORS allowlist from environment (comma-separated). Fail fast if missing.
_cors_origins_env = os.getenv("CORS_ALLOWED_ORIGINS", "").strip()
if not _cors_origins_env:
    raise RuntimeError("CORS_ALLOWED_ORIGINS environment variable is required")

ALLOWED_ORIGINS = [origin.strip() for origin in _cors_origins_env.split(",") if origin.strip()]
if not ALLOWED_ORIGINS:
    raise RuntimeError("CORS_ALLOWED_ORIGINS must contain at least one origin")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle - startup and shutdown."""
    # === STARTUP LOGIC ===
    logger.info("Starting up Saudia TC Agent API...")

    # Initialize PostgreSQL checkpointer
    checkpointer_ready = False
    checkpointer = get_checkpointer()
    if checkpointer:
        try:
            # Explicitly open the pool with timeout before setup
            pool = get_pool()
            if pool:
                await pool.open(wait=True, timeout=30)
                logger.info("PostgreSQL connection pool opened")
            await checkpointer.setup()
            logger.info("Async PostgreSQL checkpointer initialized")
            checkpointer_ready = True
        except Exception as e:
            logger.error(f"Failed to initialize checkpointer: {e}")
            logger.warning("Will use in-memory checkpointer as fallback")

    # Initialize Saudia TC agents AFTER checkpointer setup
    use_memory_fallback = not checkpointer_ready
    try:
        if use_memory_fallback:
            logger.warning("Initializing Saudia agents with in-memory checkpointer (PostgreSQL unavailable)")
        # Initialize state graph agent (for backward compatibility)
        initialize_saudia_agent(use_memory_checkpointer=use_memory_fallback)
        logger.info("Saudia TC Agent (state graph) initialized successfully")
        # Initialize swarm agent (default)
        initialize_saudia_swarm_agent(use_memory_checkpointer=use_memory_fallback)
        logger.info("Saudia Swarm Agent initialized successfully")
        if use_memory_fallback:
            logger.warning("Conversation history will NOT be persisted across restarts.")
    except Exception as e:
        logger.error(f"Failed to initialize Saudia agents: {e}")
        if not use_memory_fallback:
            # Try fallback if not already using memory checkpointer
            logger.warning("Attempting fallback to in-memory checkpointer...")
            try:
                reset_saudia_agent()
                reset_saudia_swarm_agent()
                initialize_saudia_agent(use_memory_checkpointer=True)
                initialize_saudia_swarm_agent(use_memory_checkpointer=True)
                logger.warning(
                    "Saudia agents initialized with in-memory checkpointer (fallback mode). "
                    "Conversation history will NOT be persisted across restarts."
                )
            except Exception as fallback_error:
                logger.critical(f"Failed to initialize Saudia agents even with fallback: {fallback_error}")
                raise RuntimeError(
                    "Critical: Saudia agents initialization failed. Cannot start application."
                ) from fallback_error
        else:
            logger.critical(f"Failed to initialize Saudia agents with in-memory checkpointer: {e}")
            raise RuntimeError("Critical: Saudia agents initialization failed. Cannot start application.") from e

    # Initialize conversation history and session store tables
    try:
        from src.db.postgres_repository import initialize_conversation_table, initialize_session_store_table

        await initialize_conversation_table()
        await initialize_session_store_table()
    except Exception as e:
        logger.error(f"Failed to initialize database tables: {e}")
        # Continue anyway - these are optional

    # === YIELD TO RUN THE APP ===
    yield

    # === SHUTDOWN LOGIC ===
    logger.info("Shutting down Saudia TC Agent API...")

    # Close checkpointer pool
    pool = get_pool()
    if pool:
        try:
            await pool.close()
            logger.info("Checkpointer connection pool closed")
        except Exception as e:
            logger.error(f"Error closing checkpointer pool: {e}")


app = FastAPI(
    title="Saudia TC Agent API",
    description="Saudia Travel Companion Agent with FAQ, Booking, and Booking Management",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "saudia-tc-agent"}


ROLE_TO_TYPE = {
    "user": "human",
    "assistant": "ai",
    "system": "system",
    "tool": "tool",
}


def _to_text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text" and isinstance(block.get("text"), str):
                    parts.append(block["text"])
        return " ".join(parts)
    return str(content)


def _to_lc_message(msg: dict[str, Any]) -> BaseMessage:
    msg_type = msg.get("type") or ROLE_TO_TYPE.get(str(msg.get("role", "")).lower())
    content = _to_text_content(msg.get("content"))
    if msg_type == "human":
        return HumanMessage(content=content)
    if msg_type == "ai":
        return AIMessage(content=content)
    if msg_type == "system":
        return SystemMessage(content=content)
    if msg_type == "tool":
        return ToolMessage(content=content, tool_call_id=msg.get("tool_call_id", ""))
    return HumanMessage(content=content)


def normalize_input(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload or {}
    if "input" in data:
        inner = data["input"]
        if isinstance(inner, str):
            return {"messages": [HumanMessage(content=inner)]}
        if isinstance(inner, dict):
            if "messages" in inner and isinstance(inner["messages"], list):
                lc_messages = [_to_lc_message(m) for m in inner["messages"]]
                return {"messages": lc_messages}
            if "content" in inner:
                return {"messages": [_to_lc_message(inner)]}
            return inner
    if "messages" in data and isinstance(data["messages"], list):
        lc_messages = [_to_lc_message(m) for m in data["messages"]]
        return {"messages": lc_messages}
    return {"messages": [HumanMessage(content=str(data))]}


# Pydantic models
class ChatMessage(BaseModel):
    role: str
    content: list[dict[str, Any]] | str


class ChatInput(BaseModel):
    messages: list[ChatMessage]
    alfursan_id: str | None = "1000020920"  # AlFursan member ID for logged-in users
    jwt_token: str | None = None  # JWT token for logged-in users
    channel: str = "web"  # Channel: "web" or "mobile", defaults to "web"
    agent_type: str = "swarm"  # Agent type: "swarm" or "state_graph", defaults to "swarm"


class StreamRequest(BaseModel):
    input: ChatInput
    thread_id: str | None = None


def _get_language_selection_event(conversation_id: str) -> str:
    """Generate SSE event for language selection card widget."""
    card_widget = card_widgets_service.language_selection_widget().get("card_widget")
    if card_widget:
        return f"data: {json.dumps({'thread_id': conversation_id, 'type': 'card_render', 'card_widget': card_widget, 'timestamp': time.time()})}\n\n"
    return ""


@app.post("/chat/stream")
async def chat_stream(request: StreamRequest):
    """Saudia TC Agent endpoint - supports both swarm and state_graph architectures."""
    try:
        normalized_input = normalize_input(request.input.model_dump())

        user_message_content = ""
        if normalized_input.get("messages"):
            last_message = normalized_input["messages"][-1]
            if isinstance(last_message, HumanMessage):
                user_message_content = last_message.content

        # Generate thread_id if not provided
        is_new_conversation = not request.thread_id or not request.thread_id.strip()
        if is_new_conversation:
            conversation_id = f"saudia-thread-{uuid.uuid4()}"
        else:
            conversation_id = request.thread_id

        alfursan_id = request.input.alfursan_id
        jwt_token = request.input.jwt_token
        channel = request.input.channel or "web"
        agent_type = request.input.agent_type or "swarm"  # Default to swarm

        if alfursan_id:
            logger.info(
                f"Request from AlFursan member: {alfursan_id}, thread: {conversation_id}, agent_type: {agent_type}"
            )

        # Build config with thread_id
        config = {"configurable": {"thread_id": conversation_id}}

        async def generate_stream():
            # For new web conversations, emit language selection widget and return early
            if is_new_conversation and channel == "web":
                language_event = _get_language_selection_event(conversation_id)
                if language_event:
                    yield language_event
                # Emit done event and stop - don't process message until language is selected
                done_data = {"thread_id": conversation_id, "type": "end_of_response", "content": "end of response", "timestamp": time.time()}
                yield f"data: {json.dumps(done_data)}\n\n"
                return
            
            assistant_response = ""

            # Log user message to conversation history
            if user_message_content:
                try:
                    from src.db.postgres_repository import append_message_to_conversation

                    await append_message_to_conversation(
                        conversation_id=conversation_id, role="user", content=user_message_content, agent_name="User"
                    )
                except Exception as e:
                    logger.warning(f"Failed to log user message to DB: {e}")

            try:
                if agent_type == "swarm":
                    # Use swarm architecture
                    # Store alfursan_id, jwt_token, and channel in session for swarm agents
                    if alfursan_id or jwt_token or channel:
                        try:
                            from src.state.store import get_session, get_store, set_session

                            store = get_store()
                            session_data = await get_session(store, conversation_id)

                            if alfursan_id and "alfursan_id" not in session_data:
                                session_data["alfursan_id"] = alfursan_id
                            if jwt_token and "jwt_token" not in session_data:
                                session_data["jwt_token"] = jwt_token
                            if channel and "channel" not in session_data:
                                session_data["channel"] = channel

                            if session_data:
                                await set_session(store, conversation_id, session_data)
                        except Exception as e:
                            logger.warning(f"Failed to store session data for swarm: {e}")

                    # Create swarm agent on-the-fly for each request to ensure current date in system prompts
                    # This ensures the date is always current, even if server has been running for days
                    # Agents are created fresh with current date, so system prompts always have today's date
                    from src.agents.multi_agent import create_saudia_swarm_agent
                    from src.state.checkpointer import get_checkpointer

                    checkpointer = get_checkpointer()
                    # Use memory checkpointer if PostgreSQL checkpointer is not available
                    use_memory = checkpointer is None
                    logger.info(f"use_memory: {use_memory}")
                    # Create fresh agent on-the-fly with current date in system prompts
                    agent = create_saudia_swarm_agent(use_memory_checkpointer=use_memory)

                    # Track current agent and tool execution
                    current_agent = "SaudiaAgent"

                    async for event in agent.astream_events(normalized_input, config=config, version="v2"):
                        event_type = event.get("event")
                        event_data = event.get("data", {})
                        event_name = event.get("name", "")

                        # Track agent transitions from event name
                        if event_name and event_name in [
                            "BookingAgent",
                            "BookingManagementAgent",
                            "FAQAgent",
                            "AlFursanAgent",
                        ]:
                            current_agent = event_name

                        # Handle tool start event
                        if event_type == "on_tool_start":
                            tool_name = event_name
                            tool_arguments = event_data.get("input", {})
                            tool_start_data = {
                                "thread_id": conversation_id,
                                "type": "tool_start",
                                "tool_name": tool_name,
                                "tool_arguments": tool_arguments,
                                "agent": current_agent,
                                "timestamp": time.time(),
                            }
                            yield f"data: {json.dumps(tool_start_data)}\n\n"

                        # Handle tool end event with tool response
                        elif event_type == "on_tool_end":
                            tool_name = event_name
                            output = event_data.get("output")
                            # output can be a ToolMessage object or dict
                            tool_output = getattr(output, "content", "") if output else ""
                            # logger.info(f"Tool '{tool_name}' output: {tool_output}")

                            # Serialize tool output to JSON string if it's a dict/object
                            if isinstance(tool_output, dict):
                                tool_response = json.dumps(tool_output)
                            elif isinstance(tool_output, str):
                                tool_response = tool_output
                            else:
                                tool_response = str(tool_output)

                            tool_end_data = {
                                "thread_id": conversation_id,
                                "type": "tool_end",
                                "tool_name": tool_name,
                                "tool_response": tool_response,
                                "agent": current_agent,
                                "timestamp": time.time(),
                            }
                            yield f"data: {json.dumps(tool_end_data)}\n\n"

                            # Check for card_widget in tool output and emit card_render event
                            card_widget = None
                            if isinstance(tool_output, dict):
                                card_widget = tool_output.get("card_widget")
                            elif isinstance(tool_output, str):
                                try:
                                    parsed = json.loads(tool_output)
                                    if isinstance(parsed, dict):
                                        card_widget = parsed.get("card_widget")
                                except (json.JSONDecodeError, TypeError):
                                    pass

                            if card_widget:
                                card_render_data = {
                                    "thread_id": conversation_id,
                                    "type": "card_render",
                                    "card_widget": card_widget,
                                    "timestamp": time.time(),
                                }
                                yield f"data: {json.dumps(card_render_data)}\n\n"
                            
                            # Check for voice_summary in tool output and emit voice_summary event
                            voice_summary = None
                            if isinstance(tool_output, dict):
                                voice_summary = tool_output.get("voice_summary")
                            elif isinstance(tool_output, str):
                                try:
                                    parsed = json.loads(tool_output)
                                    if isinstance(parsed, dict):
                                        voice_summary = parsed.get("voice_summary")
                                except (json.JSONDecodeError, TypeError):
                                    pass

                            if voice_summary:
                                voice_summary_data = {
                                    "thread_id": conversation_id,
                                    "type": "voice_summary",
                                    "content": voice_summary,
                                    "timestamp": time.time(),
                                }
                                yield f"data: {json.dumps(voice_summary_data)}\n\n"

                        # Handle chat model streaming
                        if event_type == "on_chat_model_stream":
                            chunk = event_data.get("chunk")
                            if chunk and hasattr(chunk, "content") and chunk.content:
                                text_content = _to_text_content(chunk.content)
                                assistant_response += text_content
                                token_data = {
                                    "thread_id": conversation_id,
                                    "type": "token",
                                    "content": text_content,
                                    "timestamp": time.time(),
                                }
                                yield f"data: {json.dumps(token_data)}\n\n"

                        elif event_type == "on_custom_event":
                            if event_name == "say_message" and isinstance(event_data, dict):
                                say_message = event_data.get("message", "")
                                tool_name = event_data.get("tool", "")
                                say_data = {
                                    "thread_id": conversation_id,
                                    "type": "say",
                                    "message": say_message,
                                    "tool": tool_name,
                                    "timestamp": time.time(),
                                }
                                yield f"data: {json.dumps(say_data)}\n\n"
                else:
                    # Use state graph architecture (existing implementation)
                    current_agent = "SaudiaAgent"
                    supervisor_final_response = ""
                    last_supervisor_started = False

                    # Add initial state with alfursan_id, jwt_token, and channel if provided
                    initial_state = normalized_input.copy()
                    initial_state["thread_id"] = conversation_id
                    initial_state["alfursan_id"] = alfursan_id
                    initial_state["jwt_token"] = jwt_token
                    initial_state["channel"] = channel

                    agent = get_saudia_agent()
                    async for event in agent.astream_events(initial_state, config=config, version="v2"):
                        event_type = event.get("event")
                        event_data = event.get("data", {})
                        event_name = event.get("name", "")

                        # Track current agent from event metadata (must match node names in orchestrator.py)
                        if event_name in ["supervisor", "faq", "booking", "booking_management"]:
                            current_agent = event_name

                        if event_type == "on_chat_model_stream":
                            chunk = event_data.get("chunk")
                            if chunk and hasattr(chunk, "content") and chunk.content:
                                text_content = _to_text_content(chunk.content)

                                # Stream only supervisor agent tokens
                                if current_agent == "supervisor":
                                    supervisor_final_response += text_content
                                    assistant_response += text_content
                                    last_supervisor_started = True
                                    token_data = {
                                        "thread_id": conversation_id,
                                        "type": "token",
                                        "content": text_content,
                                        "timestamp": time.time(),
                                    }
                                    yield f"data: {json.dumps(token_data)}\n\n"

                        elif event_type == "on_custom_event":
                            if event_name == "say_message" and isinstance(event_data, dict):
                                say_message = event_data.get("message", "")
                                tool_name = event_data.get("tool", "")
                                say_data = {
                                    "thread_id": conversation_id,
                                    "type": "say",
                                    "message": say_message,
                                    "tool": tool_name,
                                    "timestamp": time.time(),
                                }
                                yield f"data: {json.dumps(say_data)}\n\n"

                # Log and save assistant response to conversation history
                if assistant_response:
                    logger.info(f"[{agent_type}] Agent response to user: {assistant_response}")
                    try:
                        from src.db.postgres_repository import append_message_to_conversation

                        await append_message_to_conversation(
                            conversation_id=conversation_id,
                            role="assistant",
                            content=assistant_response,
                            agent_name=agent_type,
                        )
                        logger.info(f"✅ Saved conversation history - {len(assistant_response)} chars")
                    except Exception as e:
                        logger.warning(f"Failed to log assistant message to DB: {e}")

                yield f"data: {json.dumps({'thread_id': conversation_id, 'type': 'end_of_response', 'content': 'end of response', 'timestamp': time.time()})}\n\n"

            except Exception as e:
                import traceback

                logger.error(f"Error in streaming: {traceback.format_exc()}")
                error_data = {"error": str(e), "type": type(e).__name__}
                yield f"data: {json.dumps(error_data)}\n\n"

        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream; charset=utf-8",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/web", response_class=HTMLResponse)
def web_interface():
    """Web-based chat interface for testing the Saudia TC Agent."""
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Saudia TC Agent - Test Interface</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --saudia-green: #006C35;
            --saudia-green-dark: #004D27;
            --saudia-green-light: #00873F;
            --saudia-gold: #C4A962;
            --sand-light: #F5F2EB;
            --sand-medium: #E8E3D9;
            --text-dark: #1A1A1A;
            --text-muted: #5C6670;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(145deg, var(--saudia-green-dark) 0%, var(--saudia-green) 50%, var(--saudia-green-light) 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .chat-container {
            position: relative;
            width: 100%;
            max-width: 920px;
            height: 92vh;
            background: white;
            border-radius: 24px;
            box-shadow: 0 25px 80px rgba(0, 77, 39, 0.4), 0 10px 30px rgba(0, 0, 0, 0.2);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .chat-header {
            background: linear-gradient(135deg, var(--saudia-green-dark) 0%, var(--saudia-green) 100%);
            color: white;
            padding: 22px 28px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .header-info {
            display: flex;
            align-items: center;
            gap: 16px;
        }
        .logo {
            width: 52px;
            height: 52px;
            background: linear-gradient(145deg, var(--saudia-gold), #D4BE82);
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            color: var(--saudia-green-dark);
            font-size: 18px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }
        .header-text h1 {
            font-size: 21px;
            font-weight: 700;
            margin-bottom: 4px;
        }
        .header-text p {
            font-size: 13px;
            opacity: 0.85;
            font-weight: 500;
        }
        .status-badge {
            display: flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.15);
            padding: 8px 14px;
            border-radius: 20px;
        }
        .status-indicator {
            width: 10px;
            height: 10px;
            background: #4ade80;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 28px;
            background: linear-gradient(180deg, var(--sand-light) 0%, #FAFAFA 100%);
        }
        .message {
            margin-bottom: 18px;
            display: flex;
            gap: 14px;
            animation: slideIn 0.35s ease;
        }
        @keyframes slideIn {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .message.user { flex-direction: row-reverse; }
        .message-avatar {
            width: 42px;
            height: 42px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 14px;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }
        .message.user .message-avatar {
            background: linear-gradient(135deg, var(--saudia-gold), #D4BE82);
            color: var(--saudia-green-dark);
        }
        .message.assistant .message-avatar {
            background: linear-gradient(135deg, var(--saudia-green-dark), var(--saudia-green));
            color: white;
        }
        .message-content {
            max-width: 72%;
            padding: 16px 20px;
            border-radius: 18px;
            line-height: 1.6;
            word-wrap: break-word;
            font-size: 15px;
            white-space: pre-wrap;
        }
        .message.user .message-content {
            background: linear-gradient(135deg, var(--saudia-green), var(--saudia-green-light));
            color: white;
            border-bottom-right-radius: 6px;
            box-shadow: 0 3px 12px rgba(0, 108, 53, 0.25);
        }
        .message.assistant .message-content {
            background: white;
            color: var(--text-dark);
            border-bottom-left-radius: 6px;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
            border: 1px solid var(--sand-medium);
        }
        .typing-indicator {
            display: none;
            padding: 16px 20px;
            background: white;
            border-radius: 18px;
            width: fit-content;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
        }
        .typing-indicator.active { display: flex; gap: 6px; }
        .typing-dot {
            width: 9px;
            height: 9px;
            background: var(--saudia-green);
            border-radius: 50%;
            animation: typing 1.4s infinite;
        }
        .typing-dot:nth-child(2) { animation-delay: 0.2s; }
        .typing-dot:nth-child(3) { animation-delay: 0.4s; }
        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
            30% { transform: translateY(-8px); opacity: 1; }
        }
        .chat-input-container {
            padding: 20px 28px 24px;
            background: white;
            border-top: 1px solid var(--sand-medium);
        }
        .chat-input-wrapper {
            display: flex;
            gap: 14px;
            align-items: center;
        }
        #userInput {
            flex: 1;
            padding: 16px 22px;
            border: 2px solid var(--sand-medium);
            border-radius: 28px;
            font-size: 15px;
            font-family: inherit;
            outline: none;
            transition: all 0.25s ease;
            background: var(--sand-light);
        }
        #userInput:focus {
            border-color: var(--saudia-green);
            box-shadow: 0 0 0 4px rgba(0, 108, 53, 0.12);
            background: white;
        }
        #sendButton {
            width: 54px;
            height: 54px;
            background: linear-gradient(135deg, var(--saudia-green), var(--saudia-green-light));
            color: white;
            border: none;
            border-radius: 50%;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            box-shadow: 0 4px 14px rgba(0, 108, 53, 0.35);
            transition: all 0.25s ease;
        }
        #sendButton:hover:not(:disabled) {
            transform: scale(1.08);
            box-shadow: 0 6px 20px rgba(0, 108, 53, 0.45);
        }
        #sendButton:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .welcome-message {
            text-align: center;
            padding: 50px 24px;
            color: var(--text-muted);
        }
        .welcome-icon {
            width: 80px;
            height: 80px;
            background: linear-gradient(145deg, var(--saudia-green), var(--saudia-green-light));
            border-radius: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 24px;
            font-size: 36px;
            box-shadow: 0 8px 24px rgba(0, 108, 53, 0.3);
        }
        .welcome-message h2 {
            color: var(--saudia-green-dark);
            margin-bottom: 12px;
            font-size: 26px;
            font-weight: 700;
        }
        .welcome-message p {
            margin-bottom: 8px;
            font-size: 15px;
            line-height: 1.6;
        }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            <div class="header-info">
                <div class="logo">SV</div>
                <div class="header-text">
                    <h1>Saudia Travel Companion</h1>
                    <p style="font-size: 0.875rem; color: #ffffff; margin-top: 8px; font-weight: 500;">Session ID: <span id="sessionIdDisplay">Initializing...</span></p>
                </div>
            </div>
            <div class="status-badge">
                <div class="status-indicator"></div>
                <span class="status-text">Online</span>
            </div>
        </div>
        <div class="chat-messages" id="chatMessages">
            <div class="welcome-message">
                <div class="welcome-icon">✈️</div>
                <h2>Marhaba! أهلا وسهلا</h2>
                <p>I'm Ahmed, your Saudia Travel Companion AI assistant.</p>
                <p>I can help with flights, bookings, FAQs, and travel inquiries.</p>
            </div>
            <div class="typing-indicator" id="typingIndicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
        <div class="chat-input-container">
            <div class="chat-input-wrapper">
                <input type="text" id="userInput" placeholder="Type your message..." autocomplete="off"/>
                <button id="sendButton" onclick="sendMessage()">➤</button>
            </div>
        </div>
    </div>
    <script>
        const chatMessages = document.getElementById('chatMessages');
        const userInput = document.getElementById('userInput');
        const sendButton = document.getElementById('sendButton');
        const typingIndicator = document.getElementById('typingIndicator');
        let threadId = null;
        let isProcessing = false;
        
        function addMessage(role, content) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${role}`;
            const avatar = document.createElement('div');
            avatar.className = 'message-avatar';
            avatar.textContent = role === 'user' ? 'U' : 'A';
            const contentDiv = document.createElement('div');
            contentDiv.className = 'message-content';
            contentDiv.textContent = content;
            messageDiv.appendChild(avatar);
            messageDiv.appendChild(contentDiv);
            chatMessages.insertBefore(messageDiv, typingIndicator);
            scrollToBottom();
        }
        
        function showTyping() {
            typingIndicator.classList.add('active');
            scrollToBottom();
        }
        
        function hideTyping() {
            typingIndicator.classList.remove('active');
        }
        
        function scrollToBottom() {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
        
        async function sendMessage() {
            const message = userInput.value.trim();
            if (!message || isProcessing) return;
            isProcessing = true;
            sendButton.disabled = true;
            userInput.value = '';
            addMessage('user', message);
            showTyping();
            
            try {
                const requestBody = {
                    input: {
                        messages: [{
                            role: "user",
                            content: message
                        }],
                        alfursan_id: "1000020920",
                        jwt_token: "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6Imx0QjBnaU5ySktjRjAtZ0ZMVW90WSJ9.eyJodHRwOi8vd3d3LnNhdWRpYS5jb20vQ1JNX0lEIjoiZjg1OGI4ZDctYmNlYS1lZjExLWJlMjAtMDAwZDNhNjcwMzAzIiwiaHR0cDovL3d3dy5zYXVkaWEuY29tL0FsZnVyc2FuX0lEIjoiMTAwMDAxOTk5OSIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9waG9uZV9udW1iZXIiOiIrOTE3NzAyMTI5MDQ3IiwiaHR0cDovL3d3dy5zYXVkaWEuY29tL3Bob25lbnVtYmVyIjoiKzkxNzcwMjEyOTA0NyIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9lbWFpbCI6Imhhc3dhbnRoLmFla3VsYUBxdWFudC5haSIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9lbWFpbF92ZXJpZmllZCI6dHJ1ZSwiaHR0cDovL3d3dy5zYXVkaWEuY29tL3Bob25lX3ZlcmlmaWVkIjp0cnVlLCJodHRwOi8vd3d3LnNhdWRpYS5jb20vYXBwX2NvbnNlbnRfUHJpdmFjeV92ZXJzaW9uIjp7IkFsZnVyc2FuTmV3c2xldHRlcl9pc0NvbnNlbnRHcmFudGVkX3ZlcnNpb24iOiJWMSIsIlNhdWRpYUdyb3VwRW1haWxfaXNDb25zZW50R3JhbnRlZF92ZXJzaW9uIjoiVjEiLCJTYXVkaWFQYXJ0bmVyc09mZmVyc1NlcnZpY2VzX2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIiwiU2F1ZGlhUGVyc29uYWxpemVkQWR2ZXJ0aXNpbmdfaXNDb25zZW50R3JhbnRlZF92ZXJzaW9uIjoiVjEiLCJTYXVkaWFQcml2YWN5X2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIiwiU2F1ZGlhU01TX2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIiwiU2F1ZGlhX1Rvc19pc0NvbnNlbnRHcmFudGVkX3ZlcnNpb24iOiJWMSIsInNhdWRpYVN0YXRlbWVudGlfaXNDb25zZW50R3JhbnRlZF92ZXJzaW9uIjoiVjEifSwiaHR0cHM6Ly93d3cuc2F1ZGlhLmNvbS91c2VyX1NhdWRpYVByaXZhY3kiOiJWMSIsImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9BbGZ1cnNhbk5ld3NsZXR0ZXIiOiJWMCIsImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9TYXVkaWFfVG9zIjoiVjEiLCJodHRwczovL3d3dy5zYXVkaWEuY29tL3VzZXJfc2F1ZGlhU3RhdGVtZW50aSI6IlYxIiwiaHR0cHM6Ly93d3cuc2F1ZGlhLmNvbS91c2VyX1NhdWRpYUdyb3VwRW1haWwiOiJWMCIsImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9TYXVkaWFTTVMiOiJWMCIsImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9TYXVkaWFQYXJ0bmVyc09mZmVyc1NlcnZpY2VzIjoiVjAiLCJpc3MiOiJodHRwczovL3N0Zy1zYXVkaWEuc2F1ZGlhLmF1dGgwYXBwLmNvbS8iLCJzdWIiOiJhdXRoMHw2N2FmMTgyZjVjYmYwYjNhZTcyYzMzZWMiLCJhdWQiOlsiaHR0cHM6Ly9zdGctc2F1ZGlhLnNhdWRpYS5hdXRoMGFwcC5jb20vYXBpL3YyLyIsImh0dHBzOi8vc3RnLXNhdWRpYS5zYXVkaWEuYXV0aDBhcHAuY29tL3VzZXJpbmZvIl0sImlhdCI6MTc2ODIyNTU1MiwiZXhwIjoxNzY4MjI2MTUyLCJzY29wZSI6Im9wZW5pZCBwcm9maWxlIGVtYWlsIGFkZHJlc3MgcGhvbmUgcmVhZDpjdXJyZW50X3VzZXIgdXBkYXRlOmN1cnJlbnRfdXNlcl9tZXRhZGF0YSBkZWxldGU6Y3VycmVudF91c2VyX21ldGFkYXRhIGNyZWF0ZTpjdXJyZW50X3VzZXJfbWV0YWRhdGEgY3JlYXRlOmN1cnJlbnRfdXNlcl9kZXZpY2VfY3JlZGVudGlhbHMgZGVsZXRlOmN1cnJlbnRfdXNlcl9kZXZpY2VfY3JlZGVudGlhbHMgdXBkYXRlOmN1cnJlbnRfdXNlcl9pZGVudGl0aWVzIG9mZmxpbmVfYWNjZXNzIiwiZ3R5IjoicGFzc3dvcmQiLCJhenAiOiJSVUtLVXdvVkZUNzRGUGNucW85bWlJUkNGcTRVOFhLUiJ9.B7YKGfiHBNok8gOo-m46oMEWReLYkhpzn8xPUFxBRxSzcI1bADxFTpN0REB_0GJ0qe_dh0u2J-Ov36ka85v0wJbsmMkIG_PA_ajT-w6iaSAC7H5ZeT-QNFahmK7J22hK65joZqGXrns5KvwXw5SG-RObVrq1NUOz-rsSsrOAnoCvjaQtl1yP3zMCaRVvN7wSX-jRuMeZOFC5f_ghSACrzD6UFQNpOdYfgbK2An3jW5T8z-I4CXNutLbFlKeBDyAIceO7iJnGfNPAsq5t7fXdgu9XGNpGMaxEBYClMpY5pcpZdA_hqwadNjXEoveyU6vwkTd3c2teUNqFPXpvbiwl8g",
                        channel: "web",
                        agent_type: "swarm"
                    }
                };
                if (threadId) {
                    requestBody.thread_id = threadId;
                }
                
                const response = await fetch('/chat/stream', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestBody)
                });
                
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                hideTyping();
                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let assistantMessage = '';
                let lastCompletedAgent = null;
                let currentAgentMessage = '';
                
                while (true) {
                    const { done, value } = await reader.read();
                    if (done) break;
                    
                    const chunk = decoder.decode(value, { stream: true });
                    const lines = chunk.split('\\n');
                    
                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const data = line.slice(6);
                            if (!data.trim()) continue;
                            
                            try {
                                const parsed = JSON.parse(data);
                                if (parsed.thread_id && !threadId) {
                                    threadId = parsed.thread_id;
                                    console.log('Thread ID:', threadId);
                                    // Update session ID display in the UI
                                    const sessionIdDisplay = document.getElementById('sessionIdDisplay');
                                    if (sessionIdDisplay) {
                                        sessionIdDisplay.textContent = threadId;
                                    }
                                }
                                if (parsed.type === 'token') {
                                    currentAgentMessage += parsed.content || '';
                                    // Server now sends ONLY supervisor tokens, so this is the final response
                                } else if (parsed.type === 'end_of_response') {
                                    // Stream complete - use the accumulated message (supervisor's final response only)
                                    assistantMessage = currentAgentMessage;
                                    console.log('Final response length:', assistantMessage.length, 'chars');
                                } else if (parsed.type === 'message') {
                                    if (parsed.content) {
                                        assistantMessage = parsed.content;
                                    }
                                }
                            } catch (e) {
                                console.error('Parse error:', e);
                            }
                        }
                    }
                }
                
                if (assistantMessage) {
                    const welcomeMsg = document.querySelector('.welcome-message');
                    if (welcomeMsg) welcomeMsg.remove();
                    addMessage('assistant', assistantMessage);
                }
            } catch (error) {
                console.error('Error:', error);
                hideTyping();
                addMessage('assistant', 'Sorry, there was an error connecting to the server.');
            } finally {
                isProcessing = false;
                sendButton.disabled = false;
                userInput.focus();
            }
        }
        
        userInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
        
        // Auto-send "hello" on page load to trigger greeting (hidden from user)
        async function initializeGreeting() {
            if (isProcessing) return;
            isProcessing = true;
            sendButton.disabled = true;
            showTyping();
            
            try {
                const requestBody = {
                    input: {
                        messages: [{
                            role: "user",
                            content: "hello"  // Backend trigger - user won't see this
                        }],
                        alfursan_id: "1000020920",
                        jwt_token: "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6Imx0QjBnaU5ySktjRjAtZ0ZMVW90WSJ9.eyJodHRwOi8vd3d3LnNhdWRpYS5jb20vQ1JNX0lEIjoiZjg1OGI4ZDctYmNlYS1lZjExLWJlMjAtMDAwZDNhNjcwMzAzIiwiaHR0cDovL3d3dy5zYXVkaWEuY29tL0FsZnVyc2FuX0lEIjoiMTAwMDAxOTk5OSIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9waG9uZV9udW1iZXIiOiIrOTE3NzAyMTI5MDQ3IiwiaHR0cDovL3d3dy5zYXVkaWEuY29tL3Bob25lbnVtYmVyIjoiKzkxNzcwMjEyOTA0NyIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9lbWFpbCI6Imhhc3dhbnRoLmFla3VsYUBxdWFudC5haSIsImh0dHA6Ly93d3cuc2F1ZGlhLmNvbS9lbWFpbF92ZXJpZmllZCI6dHJ1ZSwiaHR0cDovL3d3dy5zYXVkaWEuY29tL3Bob25lX3ZlcmlmaWVkIjp0cnVlLCJodHRwOi8vd3d3LnNhdWRpYS5jb20vYXBwX2NvbnNlbnRfUHJpdmFjeV92ZXJzaW9uIjp7IkFsZnVyc2FuTmV3c2xldHRlcl9pc0NvbnNlbnRHcmFudGVkX3ZlcnNpb24iOiJWMSIsIlNhdWRpYUdyb3VwRW1haWxfaXNDb25zZW50R3JhbnRlZF92ZXJzaW9uIjoiVjEiLCJTYXVkaWFQYXJ0bmVyc09mZmVyc1NlcnZpY2VzX2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIiwiU2F1ZGlhUGVyc29uYWxpemVkQWRpdmVydGlzaW5nX2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIiwiU2F1ZGlhUHJpdmFjeV9pc0NvbnNlbnRHcmFudGVkX3ZlcnNpb24iOiJWMSIsIlNhdWRpYVNNU19pc0NvbnNlbnRHcmFudGVkX3ZlcnNpb24iOiJWMSIsIlNhdWRpYV9Ub3NfaXNDb25zZW50R3JhbnRlZF92ZXJzaW9uIjoiVjEiLCJzYXVkaWFTdGF0ZW1lbnRpX2lzQ29uc2VudEdyYW50ZWRfdmVyc2lvbiI6IlYxIn0sImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9TYXVkaWFQcml2YWN5IjoiVjEiLCJodHRwczovL3d3dy5zYXVkaWEuY29tL3VzZXJfQWxmdXJzYW5OZXdzbGV0dGVyIjoiVjAiLCJodHRwczovL3d3dy5zYXVkaWEuY29tL3VzZXJfU2F1ZGlhX1RvcyI6IlYxIiwiaHR0cHM6Ly93d3cuc2F1ZGlhLmNvbS91c2VyX3NhdWRpYVN0YXRlbWVudGkiOiJWMSIsImh0dHBzOi8vd3d3LnNhdWRpYS5jb20vdXNlcl9TYXVkaWFHcm91cEVtYWlsIjoiVjAiLCJodHRwczovL3d3dy5zYXVkaWEuY29tL3VzZXJfU2F1ZGlhU01TIjoiVjAiLCJodHRwczovL3d3dy5zYXVkaWEuY29tL3VzZXJfU2F1ZGlhUGFydG5lcnNPZmZlcnNTZXJ2aWNlcyI6IlYwIiwiaXNzIjoiaHR0cHM6Ly9zdGctc2F1ZGlhLnNhdWRpYS5hdXRoMGFwcC5jb20vIiwic3ViIjoiYXV0aDB8NjdhZjE4MmY1Y2JmMGIzYWU3MmMzM2VjIiwiYXVkIjpbImh0dHBzOi8vc3RnLXNhdWRpYS5zYXVkaWEuYXV0aDBhcHAuY29tL2FwaS92Mi8iLCJodHRwczovL3N0Zy1zYXVkaWEuc2F1ZGlhLmF1dGgwYXBwLmNvbS91c2VyaW5mbyJdLCJpYXQiOjE3NjgyMjU1NTIsImV4cCI6MTc2ODIyNjE1Miwic2NvcGUiOiJvcGVuaWQgcHJvZmlsZSBlbWFpbCBhZGRyZXNzIHBob25lIHJlYWQ6Y3VycmVudF91c2VyIHVwZGF0ZTpjdXJyZW50X3VzZXJfbWV0YWRhdGEgZGVsZXRlOmN1cnJlbnRfdXNlcl9tZXRhZGF0YSBjcmVhdGU6Y3VycmVudF91c2VyX21ldGFkYXRhIGNyZWF0ZTpjdXJyZW50X3VzZXJfZGV2aWNlX2NyZWRlbnRpYWxzIGRlbGV0ZTpjdXJyZW50X3VzZXJfZGV2aWNlX2NyZWRlbnRpYWxzIHVwZGF0ZTpjdXJyZW50X3VzZXJfaWRlbnRpdGllcyBvZmZsaW5lX2FjY2VzcyIsImd0eSI6InBhc3N3b3JkIiwiYXpwIjoiUlVLS1V3b1ZGVDc0RlBjbnFvOW1pSVJDRnE0VThYS1IifQ.B7YKGfiHBNok8gOo-m46oMEWReLYkhpzn8xPUFxBRxSzcI1bADxFTpN0REB_0GJ0qe_dh0u2J-Ov36ka85v0wJbsmMkIG_PA_ajT-w6iaSAC7H5ZeT-QNFahmK7J22hK65joZqGXrns5KvwXw5SG-RObVrq1NUOz-rsSsrOAnoCvjaQtl1yP3zMCaRVvN7wSX-jRuMeZOFC5f_ghSACrzD6UFQNpOdYfgbK2An3jW5T8z-I4CXNutLbFlKeBDyAIceO7iJnGfNPAsq5t7fXdgu9XGNpGMaxEBYClMpY5pcpZdA_hqwadNjXEoveyU6vwkTd3c2teUNqFPXpvbiwl8g",
                        channel: "web",
                        agent_type: "swarm"
                    }
                };
                // Don't set thread_id - let server generate new one
                
                const response = await fetch('/chat/stream', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestBody)
                });
                
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let assistantMessage = '';
                let currentAgentMessage = '';
                
                while (true) {
                    const { done, value } = await reader.read();
                    if (done) break;
                    
                    const chunk = decoder.decode(value, { stream: true });
                    const lines = chunk.split('\\n');
                    
                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const data = line.slice(6);
                            if (!data.trim()) continue;
                            
                            try {
                                const parsed = JSON.parse(data);
                                if (parsed.thread_id && !threadId) {
                                    threadId = parsed.thread_id;
                                    console.log('Thread ID initialized:', threadId);
                                    const sessionIdDisplay = document.getElementById('sessionIdDisplay');
                                    if (sessionIdDisplay) {
                                        sessionIdDisplay.textContent = threadId;
                                    }
                                }
                                if (parsed.type === 'token') {
                                    currentAgentMessage += parsed.content || '';
                                } else if (parsed.type === 'end_of_response') {
                                    assistantMessage = currentAgentMessage;
                                } else if (parsed.type === 'message') {
                                    if (parsed.content) {
                                        assistantMessage = parsed.content;
                                    }
                                }
                            } catch (e) {
                                console.error('Parse error:', e);
                            }
                        }
                    }
                }
                
                hideTyping();
                if (assistantMessage) {
                    // Remove welcome message and show LLM greeting (user never sees "hello")
                    const welcomeMsg = document.querySelector('.welcome-message');
                    if (welcomeMsg) welcomeMsg.remove();
                    addMessage('assistant', assistantMessage);
                }
            } catch (error) {
                console.error('Greeting initialization error:', error);
                hideTyping();
                // Keep welcome message if greeting fails
            } finally {
                isProcessing = false;
                sendButton.disabled = false;
                userInput.focus();
            }
        }
        
        // Initialize greeting on page load (after small delay for UI readiness)
        setTimeout(() => {
            initializeGreeting();
        }, 500);
    </script>
</body>
</html>
"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
