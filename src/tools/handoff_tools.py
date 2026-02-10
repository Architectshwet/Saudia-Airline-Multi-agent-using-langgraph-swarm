from langgraph_swarm import create_handoff_tool

from src.utils.logger import get_logger

logger = get_logger(__name__)

transfer_to_booking_agent = create_handoff_tool(
    agent_name="BookingAgent",
    description="Transfer to BookingAgent for searching flights and creating new bookings.",
)

transfer_to_booking_management_agent = create_handoff_tool(
    agent_name="BookingManagementAgent",
    description="Transfer to BookingManagementAgent for managing existing bookings (cabin upgrades, seat changes, meals, special assistance, baggage, check-in, cancellations, change flights, disruptions, e-tickets, refunds, update contact details).",
)

transfer_to_faq_agent = create_handoff_tool(
    agent_name="FAQAgent",
    description="Transfer to FAQAgent for general questions about policies, baggage, check-in, AlFursan, travel info.",
)

transfer_to_alfursan_agent = create_handoff_tool(
    agent_name="AlFursanAgent",
    description="Transfer to AlFursanAgent for AlFursan profile management (update passport, DOB, nationality, phone, email, name), hotel recommendations, itinerary planning, AlFursan ID retrieval, check AlFursan presence in booking, add AlFursan to booking, EMD ticketing, government services.",
)
