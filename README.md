# Saudia Travel Companion Agent

Enterprise-grade, multi-agent travel assistant built on  **LangGraph Swarm** for Saudia Airlines.

## Architecture
- **LangGraph Swarm (default)**: A swarm-style, multi-agent runtime where specialized agents hand off control based on task context. The active agent is preserved across turns for continuity, and the swarm is compiled as a `StateGraph` with checkpointer + store support.
- **StateGraph Orchestrator (compat mode)**: A supervisor-routed `StateGraph` that dispatches to dedicated agents (FAQ, Booking, Booking Management) and returns control for multi-intent queries.
- **Specialized Agents**: Booking, Booking Management, FAQ, and AlFursan agents with isolated message streams and tool-driven actions (search flights, manage bookings, check-in, seat changes, disruptions, ancillaries).
- **Persistence & Memory**: PostgreSQL-backed checkpointer for durable conversation state, with in-memory fallback for dev/testing.
- **Session Store**: Long-lived session metadata (AlFursan ID, JWT, channel) stored per thread for personalized, authenticated flows.
- **FastAPI + SSE**: Streaming chat API and web UI (`/web`) with Server-Sent Events for real-time responses.

## Quick Start

**1. Setup Environment:**
```bash
cp env.example .env
# Edit .env and add your OPENAI_API_KEY (rest can stay as-is)
```

**2. Local Development** (with hot reload):
```bash
docker-compose -f docker-compose.dev.yml build
docker-compose -f docker-compose.dev.yml up
# Stop: docker-compose -f docker-compose.dev.yml down
```

**3. Production:**
```bash
docker-compose build
docker-compose up -d
# Stop: docker-compose down
```

**4. Access:** `http://localhost:8000/web`

## Key Features
- **LangGraph Swarm + StateGraph**: Dual-path orchestration with swarm handoffs for dynamic collaboration and a supervisor-routed graph for deterministic control.
- **Agent Specialization**: Purpose-built agents for booking, booking management, FAQ, and AlFursan workflows with clean context isolation.
- **Tool-First Actions**: Structured tool calls for flight search, booking, check-in, seat changes, baggage, meals, disruptions, and ticket delivery.
- **Durable Memory**: PostgreSQL checkpointer for resilient state and recovery, plus in-memory fallback for local/dev.
- **Session-Aware Personalization**: Thread-scoped session data (AlFursan ID, JWT, channel) for authenticated experiences.
- **Real-Time Streaming**: SSE-based streaming responses for low-latency UX.
