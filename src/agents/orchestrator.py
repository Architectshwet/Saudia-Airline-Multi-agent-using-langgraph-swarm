"""
Saudia TC Agent - Multi-Agent Orchestration with LangGraph

Architecture:
- Supervisor: Intelligent LLM-based routing to specialized agents
- FAQ Agent: General queries and information
- Booking Agent: Flight search and new bookings
- Booking Management: Retrieve and modify existing bookings

The supervisor manages session initialization, routes user queries to appropriate
agents, and consolidates responses. Agents return control to supervisor after
execution, enabling multi-intent request handling.
"""

import datetime
from typing import Annotated, Literal

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

from src.config.settings import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_TEMPERATURE
from src.prompts.state_graph_prompts.booking_management_prompt import BOOKING_MANAGEMENT_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.prompts.state_graph_prompts.booking_prompt import BOOKING_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.prompts.state_graph_prompts.faq_prompt import FAQ_AGENT_SYSTEM_PROMPT_TEMPLATE
from src.prompts.state_graph_prompts.supervisor_prompt import SUPERVISOR_SYSTEM_PROMPT_TEMPLATE
from src.tools.booking_management_tools import (
    add_baggage,
    add_meal,
    add_special_assistance,
    cancel_flight,
    check_disruptions,
    check_in,
    disruption_management,
    get_booking_by_lastname_pnr,
    get_bookings,
    get_meal_options,
    get_special_assistance_services,
    seat_change,
    select_booking_meal,
    select_booking_special_assistance,
    select_booking_to_upgrade_cabin_class,
    select_ticket_to_send_in_mail,
    send_ticket_to_mail,
    upgrade_cabin_class,
)
from src.tools.booking_tools import get_fare_options, get_passenger_details_and_cabin_class, search_flights

# Import tools
from src.tools.faq_tools import get_faq_answer
from src.tools.supervisor_tools import SESSION_TOOLS, SUPERVISOR_TOOLS
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Tool collections for each agent
FAQ_TOOLS = [get_faq_answer]
BOOKING_TOOLS = [get_passenger_details_and_cabin_class, search_flights, get_fare_options]
BOOKING_MANAGEMENT_TOOLS = [
    get_bookings,
    get_booking_by_lastname_pnr,
    select_booking_to_upgrade_cabin_class,
    upgrade_cabin_class,
    add_baggage,
    check_in,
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
]

ALL_TOOLS = FAQ_TOOLS + BOOKING_TOOLS + BOOKING_MANAGEMENT_TOOLS + SESSION_TOOLS


# =============================================================================
# AGENT STATE
# =============================================================================


class AgentState(TypedDict):
    """State for the Saudia TC orchestrator with independent message streams per agent."""

    # Supervisor messages - user queries, supervisor tool calls, agent responses
    messages: Annotated[list, add_messages]

    # Independent message streams for each agent (agent sees only its own messages)
    booking_agent_messages: Annotated[list, add_messages]
    booking_management_messages: Annotated[list, add_messages]
    faq_messages: Annotated[list, add_messages]

    # Metadata
    thread_id: str  # Conversation thread ID
    alfursan_id: str | None  # User's AlFursan ID (if logged in)
    jwt_token: str | None  # User's JWT token (if logged in)
    channel: str | None  # Communication channel (web/voice)
    next_agent: str | None  # Next agent to route to (set by supervisor)


# =============================================================================
# LLM INITIALIZATION & HELPERS
# =============================================================================


def get_current_date_string() -> str:
    """Get current date as formatted string for prompts."""
    return datetime.datetime.now().strftime("%B %d, %Y (%A)")


def create_llm(with_tools: bool = True, tools: list = None):
    """Create LLM with optional tool binding."""
    llm = ChatOpenAI(
        model=OPENAI_MODEL,
        temperature=OPENAI_TEMPERATURE,
        api_key=OPENAI_API_KEY,
        streaming=True,
    )

    if with_tools and tools:
        return llm.bind_tools(tools)
    return llm


# =============================================================================
# SUPERVISOR ROUTING TOOLS
# =============================================================================
# Routing tools are now defined in saudia/tools/supervisor_tools.py
# and imported above via route_to_faq_agent, route_to_booking_agent, route_to_booking_management_agent


# =============================================================================
# GRAPH NODES
# =============================================================================


async def supervisor_node(state: AgentState, config: RunnableConfig) -> dict:
    """Supervisor node that intelligently routes to agents and responds to users.

    The supervisor:
    1. Stores alfursan_id, jwt_token, and channel in session on first call
    2. Calls greeting tool on the first user message
    3. Uses LLM with routing tools to decide which agent(s) to call
    4. Can call multiple agents for complex queries
    5. Responds to user after all agents have completed
    """
    logger.info("🎯 Supervisor processing")

    # Get store from global singleton
    from src.state.store import get_session, get_store, set_session

    store = get_store()

    # Get thread_id from config
    thread_id = config.get("configurable", {}).get("thread_id")

    # Store alfursan_id, jwt_token, and channel in session if present
    if thread_id:
        session_data = await get_session(store, thread_id)

        # Save alfursan_id to session if not already stored
        if state.get("alfursan_id") and "alfursan_id" not in session_data:
            session_data["alfursan_id"] = state["alfursan_id"]
            logger.info(f"Stored alfursan_id in session for thread {thread_id}")

        # Save jwt_token to session if not already stored
        if state.get("jwt_token") and "jwt_token" not in session_data:
            session_data["jwt_token"] = state["jwt_token"]
            logger.info(f"Stored jwt_token in session for thread {thread_id}")

        # Save channel to session if not already stored
        if state.get("channel") and "channel" not in session_data:
            session_data["channel"] = state["channel"]
            logger.info(f"Stored channel ({state['channel']}) in session for thread {thread_id}")

        # Save updated session
        if session_data:
            await set_session(store, thread_id, session_data)

    messages = state["messages"]

    # Add system prompt with current date if not present
    if not any(isinstance(msg, SystemMessage) for msg in messages):
        current_date = get_current_date_string()
        system_prompt = SUPERVISOR_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)
        system_msg = SystemMessage(content=system_prompt)
        messages = [system_msg] + list(messages)

    # Bind supervisor tools (greeting + routing tools)
    llm = create_llm(with_tools=True, tools=SUPERVISOR_TOOLS)

    response = llm.invoke(messages)

    # Log supervisor's response for debugging
    if hasattr(response, "content") and response.content:
        logger.info(f"📤 SUPERVISOR RESPONSE:\n{response.content}")

    return {"messages": [response]}


def faq_agent(state: AgentState) -> dict:
    """FAQ Agent - Handles general questions and information.

    Uses independent message stream (faq_messages) for clean context isolation.
    """
    logger.info("❓ FAQ Agent processing")

    llm = create_llm(with_tools=True, tools=FAQ_TOOLS)

    # Use FAQ agent's independent message list
    messages = state.get("faq_messages", [])

    logger.info(f"📋 FAQ agent sees {len(messages)} messages")

    # Add system prompt if not present
    if not any(isinstance(msg, SystemMessage) for msg in messages):
        current_date = get_current_date_string()
        system_prompt = FAQ_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)
        messages = [SystemMessage(content=system_prompt)] + list(messages)

    response = llm.invoke(messages)

    # CRITICAL: Only add to supervisor's messages if agent is DONE (no tool calls)
    if hasattr(response, "tool_calls") and response.tool_calls:
        # Agent is calling a tool - only add to agent's own message list
        return {"faq_messages": [response]}
    else:
        # Agent is done - add to both lists
        return {"faq_messages": [response], "messages": [response]}


def booking_agent(state: AgentState) -> dict:
    """Booking Agent - Handles flight search and new bookings.

    Uses independent message stream (booking_agent_messages) for clean context isolation.
    """
    logger.info("✈️ Booking Agent processing")

    llm = create_llm(with_tools=True, tools=BOOKING_TOOLS)

    # Use booking agent's independent message list
    messages = state.get("booking_agent_messages", [])

    # Add system prompt if not present
    if not any(isinstance(msg, SystemMessage) for msg in messages):
        current_date = get_current_date_string()
        system_prompt = BOOKING_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)
        messages = [SystemMessage(content=system_prompt)] + list(messages)

    try:
        response = llm.invoke(messages)
    except Exception as e:
        logger.error(f"❌ LLM invoke failed: {type(e).__name__}: {str(e)}")
        raise

    # Log booking agent response
    if hasattr(response, "content") and response.content:
        logger.info(f"📤 BOOKING AGENT RESPONSE:\n{response.content}")
    else:
        logger.warning("⚠️ BOOKING AGENT returned empty response!")

    # CRITICAL: Only add to supervisor's messages if agent is DONE (no tool calls)
    # If agent has tool_calls, only update booking_agent_messages
    # This prevents OpenAI error: "AIMessage with tool_calls must be followed by ToolMessage"
    if hasattr(response, "tool_calls") and response.tool_calls:
        # Agent is calling a tool - only add to agent's own message list
        logger.info("🔧 Booking agent calling tools, updating booking_agent_messages only")
        return {"booking_agent_messages": [response]}
    else:
        # Agent is done - add to both agent's list and supervisor's list
        logger.info("✅ Booking agent done, updating both booking_agent_messages AND messages")
        result = {"booking_agent_messages": [response], "messages": [response]}
        logger.info(
            f"🔍 Returning: booking_agent_messages={len(result.get('booking_agent_messages', []))} msg(s), messages={len(result.get('messages', []))} msg(s)"
        )
        return result


def booking_management_agent(state: AgentState) -> dict:
    """Booking Management Agent - Manages existing bookings.

    Uses independent message stream (booking_management_messages) for clean context isolation.
    """
    logger.info("📋 Booking Management Agent processing")

    llm = create_llm(with_tools=True, tools=BOOKING_MANAGEMENT_TOOLS)

    # Use booking management agent's independent message list
    messages = state.get("booking_management_messages", [])

    logger.info(f"📋 Booking management agent sees {len(messages)} messages")

    # Add system prompt if not present
    if not any(isinstance(msg, SystemMessage) for msg in messages):
        current_date = get_current_date_string()
        system_prompt = BOOKING_MANAGEMENT_AGENT_SYSTEM_PROMPT_TEMPLATE.format(current_date=current_date)
        messages = [SystemMessage(content=system_prompt)] + list(messages)

    response = llm.invoke(messages)

    # CRITICAL: Only add to supervisor's messages if agent is DONE (no tool calls)
    if hasattr(response, "tool_calls") and response.tool_calls:
        # Agent is calling a tool - only add to agent's own message list
        return {"booking_management_messages": [response]}
    else:
        # Agent is done - add to both lists
        return {"booking_management_messages": [response], "messages": [response]}


# =============================================================================
# ROUTING
# =============================================================================


def route_from_supervisor(state: AgentState) -> Literal["supervisor_tools", "handle_routing", "end"]:
    """Route from supervisor based on LLM's tool calls.

    The supervisor LLM decides where to route by calling tools:
    - greeting tool / session tools → supervisor_tools (execute the tool)
    - route_to_X_agent → handle_routing (then the handler will route to agent)
    - No tool calls → end (supervisor responding to user)
    """
    messages = state["messages"]
    if not messages:
        return "end"

    last_message = messages[-1]

    # Check if supervisor is calling tools
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        tool_calls = last_message.tool_calls
        logger.info(f"🔧 Supervisor calling {len(tool_calls)} tool(s): {[tc['name'] for tc in tool_calls]}")

        # Check the first tool call to determine routing
        first_tool = tool_calls[0]["name"]

        if first_tool in ["route_to_faq_agent", "route_to_booking_agent", "route_to_booking_management_agent"]:
            logger.info(f"→ Routing via {first_tool}")
            return "handle_routing"
        elif first_tool in ["greeting"]:
            # Session tools - execute them
            logger.info(f"→ Executing supervisor tool: {first_tool}")
            return "supervisor_tools"
        else:
            # Other tools - execute them
            logger.info(f"→ Executing supervisor tool: {first_tool}")
            return "supervisor_tools"

    # No tool calls = supervisor is responding to user directly
    logger.info("🏁 Supervisor responding to user, ending turn")
    return "end"


def route_after_routing_handler(state: AgentState) -> Literal["faq", "booking", "booking_management"]:
    """After handling routing tool call, determine which agent to go to."""
    messages = state["messages"]

    # Look backwards for the supervisor's tool call
    for msg in reversed(messages):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            tool_name = msg.tool_calls[0]["name"]

            if tool_name == "route_to_faq_agent":
                logger.info("→ Routing to FAQ Agent")
                return "faq"
            elif tool_name == "route_to_booking_agent":
                logger.info("→ Routing to Booking Agent")
                return "booking"
            elif tool_name == "route_to_booking_management_agent":
                logger.info("→ Routing to Booking Management Agent")
                return "booking_management"

    # Default fallback (shouldn't reach here)
    logger.warning("⚠️ No routing tool found, defaulting to FAQ")
    return "faq"


def should_continue_faq_agent(state: AgentState) -> Literal["tools", "supervisor"]:
    """Check if FAQ agent needs to execute tools or route back to supervisor."""
    messages = state.get("faq_messages", [])

    logger.info(f"🔍 should_continue_faq_agent checking faq_messages ({len(messages)} messages)")
    if not messages:
        logger.info("← No messages, routing to supervisor")
        return "supervisor"

    last_message = messages[-1]
    logger.info(
        f"🔍 Last message type: {type(last_message).__name__}, has tool_calls: {hasattr(last_message, 'tool_calls') and bool(last_message.tool_calls)}"
    )

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        logger.info(f"🔧 FAQ agent calling {len(last_message.tool_calls)} tool(s)")
        return "tools"

    # After agent completes, route back to supervisor
    logger.info("← FAQ agent complete, routing back to supervisor")
    return "supervisor"


def should_continue_booking_agent(state: AgentState) -> Literal["tools", "supervisor"]:
    """Check if Booking agent needs to execute tools or route back to supervisor."""
    messages = state.get("booking_agent_messages", [])

    logger.info(f"🔍 should_continue_booking_agent checking booking_agent_messages ({len(messages)} messages)")
    if not messages:
        logger.info("← No messages, routing to supervisor")
        return "supervisor"

    last_message = messages[-1]
    logger.info(
        f"🔍 Last message type: {type(last_message).__name__}, has tool_calls: {hasattr(last_message, 'tool_calls') and bool(last_message.tool_calls)}"
    )

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        logger.info(f"🔧 Booking agent calling {len(last_message.tool_calls)} tool(s)")
        return "tools"

    # After agent completes, route back to supervisor
    logger.info("← Booking agent complete, routing back to supervisor")
    return "supervisor"


def should_continue_booking_management_agent(state: AgentState) -> Literal["tools", "supervisor"]:
    """Check if Booking Management agent needs to execute tools or route back to supervisor."""
    messages = state.get("booking_management_messages", [])

    logger.info(
        f"🔍 should_continue_booking_management_agent checking booking_management_messages ({len(messages)} messages)"
    )
    if not messages:
        logger.info("← No messages, routing to supervisor")
        return "supervisor"

    last_message = messages[-1]
    logger.info(
        f"🔍 Last message type: {type(last_message).__name__}, has tool_calls: {hasattr(last_message, 'tool_calls') and bool(last_message.tool_calls)}"
    )

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        logger.info(f"🔧 Booking Management agent calling {len(last_message.tool_calls)} tool(s)")
        return "tools"

    # After agent completes, route back to supervisor
    logger.info("← Booking Management agent complete, routing back to supervisor")
    return "supervisor"


def handle_routing_tool_call(state: AgentState) -> dict:
    """Handle routing tool calls by:
    1. Adding routing confirmation to supervisor messages
    2. Appending user's message to the appropriate agent's message list (maintaining agent's conversation history)

    Each agent maintains its own independent conversation history:
    - Booking agent sees: previous user messages + previous agent responses + current user message
    - FAQ agent sees: previous user messages + previous agent responses + current user message
    - Booking Management sees: previous user messages + previous agent responses + current user message

    Agents do NOT see each other's conversations - only their own history.
    """
    messages = state["messages"]
    last_message = messages[-1]

    result = {"messages": []}

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        from langchain_core.messages import HumanMessage, ToolMessage

        # Find the last user message to pass to agent
        user_message = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_message = msg
                break

        tool_messages = []
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            if tool_name in ["route_to_faq_agent", "route_to_booking_agent", "route_to_booking_management_agent"]:
                # Create routing confirmation for supervisor
                agent_name = tool_name.replace("route_to_", "").replace("_agent", "").upper()
                tool_messages.append(
                    ToolMessage(content=f"Routing to {agent_name} agent...", tool_call_id=tool_call["id"])
                )

                # Append user message to agent's independent message list (maintaining history)
                # Each agent maintains its own conversation history
                if user_message:
                    if tool_name == "route_to_booking_agent":
                        # Append new user message to existing booking agent messages (maintains history)
                        existing_msgs = state.get("booking_agent_messages", [])
                        result["booking_agent_messages"] = [user_message]
                        logger.info(
                            f"→ Appending user message to booking_agent_messages (existing: {len(existing_msgs)} messages, adding 1 new)"
                        )
                    elif tool_name == "route_to_booking_management_agent":
                        existing_msgs = state.get("booking_management_messages", [])
                        result["booking_management_messages"] = [user_message]
                        logger.info(
                            f"→ Appending user message to booking_management_messages (existing: {len(existing_msgs)} messages, adding 1 new)"
                        )
                    elif tool_name == "route_to_faq_agent":
                        existing_msgs = state.get("faq_messages", [])
                        result["faq_messages"] = [user_message]
                        logger.info(
                            f"→ Appending user message to faq_messages (existing: {len(existing_msgs)} messages, adding 1 new)"
                        )

        if tool_messages:
            result["messages"] = tool_messages

    return result


# =============================================================================
# GRAPH CONSTRUCTION
# =============================================================================


def create_saudia_orchestrator(checkpointer=None, store=None):
    """Create the Saudia TC orchestrator graph with StateGraph.

    Flow:
    START → supervisor → [agent or tools or end]
    agent → [tools or supervisor]
    tools → agent
    agent → supervisor (allows multi-agent queries)

    Args:
        checkpointer: Optional checkpointer for persistence
        store: Optional store for session data

    Returns:
        Compiled StateGraph application
    """
    logger.info("🏗️ Creating Saudia TC orchestrator with StateGraph")

    # Create graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("faq", faq_agent)
    workflow.add_node("booking", booking_agent)
    workflow.add_node("booking_management", booking_management_agent)

    # Create tool nodes for each agent with independent message streams
    # Supervisor tools use default "messages" key
    workflow.add_node("supervisor_tools", ToolNode(SESSION_TOOLS))

    # Agent tools use their respective message keys for context isolation
    workflow.add_node("faq_tools", ToolNode(FAQ_TOOLS, messages_key="faq_messages"))
    workflow.add_node("booking_tools", ToolNode(BOOKING_TOOLS, messages_key="booking_agent_messages"))
    workflow.add_node(
        "booking_management_tools", ToolNode(BOOKING_MANAGEMENT_TOOLS, messages_key="booking_management_messages")
    )

    # Add routing tool handler node
    workflow.add_node("handle_routing", handle_routing_tool_call)

    # Entry point: Start with supervisor
    workflow.add_edge(START, "supervisor")

    # Route from supervisor
    workflow.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "supervisor_tools": "supervisor_tools",
            "handle_routing": "handle_routing",
            "end": END,
        },
    )

    # Supervisor tools route back to supervisor
    workflow.add_edge("supervisor_tools", "supervisor")

    # Routing handler routes to appropriate agent
    workflow.add_conditional_edges(
        "handle_routing",
        route_after_routing_handler,
        {
            "faq": "faq",
            "booking": "booking",
            "booking_management": "booking_management",
        },
    )

    # FAQ Agent flow - routes back to supervisor after completion
    workflow.add_conditional_edges("faq", should_continue_faq_agent, {"tools": "faq_tools", "supervisor": "supervisor"})
    workflow.add_edge("faq_tools", "faq")  # Tools route back to agent

    # Booking Agent flow - routes back to supervisor after completion
    workflow.add_conditional_edges(
        "booking", should_continue_booking_agent, {"tools": "booking_tools", "supervisor": "supervisor"}
    )
    workflow.add_edge("booking_tools", "booking")  # Tools route back to agent

    # Booking Management Agent flow - routes back to supervisor after completion
    workflow.add_conditional_edges(
        "booking_management",
        should_continue_booking_management_agent,
        {"tools": "booking_management_tools", "supervisor": "supervisor"},
    )
    workflow.add_edge("booking_management_tools", "booking_management")  # Tools route back to agent

    # Compile with checkpointer and store
    if checkpointer is None:
        checkpointer = MemorySaver()

    app = workflow.compile(checkpointer=checkpointer, store=store)

    logger.info("✅ Saudia TC orchestrator created successfully")
    return app


# =============================================================================
# SINGLETON & API
# =============================================================================

_orchestrator_instance = None


def get_orchestrator(checkpointer=None, store=None):
    """Get or create orchestrator singleton."""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = create_saudia_orchestrator(checkpointer=checkpointer, store=store)
    return _orchestrator_instance


def reset_orchestrator():
    """Reset the orchestrator instance."""
    global _orchestrator_instance
    _orchestrator_instance = None
    logger.info("Orchestrator reset")


# Export
__all__ = ["get_orchestrator", "create_saudia_orchestrator", "reset_orchestrator", "AgentState"]
