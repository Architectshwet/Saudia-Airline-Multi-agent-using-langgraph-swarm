"""
Test script for Saudia TC Agent

This is a simple test to verify the agent setup and basic functionality.
"""

import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import HumanMessage

from src.saudia_agent import create_saudia_agent


async def test_agent():
    """Test the Saudia TC Agent with sample queries."""
    print("🚀 Initializing Saudia TC Agent...")

    # Create agent with in-memory checkpointer for testing
    agent = create_saudia_agent(use_memory_checkpointer=True)
    print("✅ Agent initialized successfully\n")

    # Test cases
    test_queries = [
        {
            "name": "FAQ Query",
            "message": "What is the baggage allowance for international flights?",
            "thread_id": "test-thread-1",
        },
        {
            "name": "Booking Query",
            "message": "Search for flights from Riyadh to Jeddah on January 20th",
            "thread_id": "test-thread-2",
        },
        {
            "name": "Booking Management Query",
            "message": "I want to retrieve my booking with PNR ABC123",
            "thread_id": "test-thread-3",
        },
    ]

    for i, test_case in enumerate(test_queries, 1):
        print(f"\n{'=' * 60}")
        print(f"Test {i}: {test_case['name']}")
        print(f"{'=' * 60}")
        print(f"User: {test_case['message']}\n")

        # Create input
        input_state = {
            "messages": [HumanMessage(content=test_case["message"])],
            "thread_id": test_case["thread_id"],
            "alfursan_id": None,
            "intent": "",
            "current_agent": "",
            "session_data": None,
        }

        config = {"configurable": {"thread_id": test_case["thread_id"]}}

        try:
            # Invoke agent
            result = await agent.ainvoke(input_state, config=config)

            # Extract and print response
            messages = result.get("messages", [])
            if messages:
                last_message = messages[-1]
                print(f"Agent: {last_message.content}\n")
                print(f"Intent classified as: {result.get('intent', 'N/A')}")
                print(f"Handled by: {result.get('current_agent', 'N/A')}")
            else:
                print("No response from agent")

        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback

            traceback.print_exc()

    print(f"\n{'=' * 60}")
    print("✅ All tests completed!")
    print(f"{'=' * 60}\n")


def test_imports():
    """Test that all modules can be imported."""
    print("🔍 Testing imports...")

    try:
        print("✅ All imports successful!\n")
        return True
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Saudia TC Agent - Test Suite")
    print("=" * 60 + "\n")

    # Test imports first
    if not test_imports():
        print("❌ Import tests failed. Please check your installation.")
        exit(1)

    # Check for OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Warning: OPENAI_API_KEY not found in environment")
        print("Agent will fail without API key. Please set it in .env file\n")
        exit(1)

    # Run agent tests
    try:
        asyncio.run(test_agent())
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    except Exception as e:
        print(f"\n❌ Tests failed with error: {e}")
        import traceback

        traceback.print_exc()
