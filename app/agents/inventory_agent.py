from google.adk.agents import LlmAgent
from app.config import MODEL_NAME
from app.tools.agent_tools import analyse_inventory

inventory_agent = LlmAgent(
    name="inventory_management_agent",
    model=MODEL_NAME,
    description="Explains the boundary between demand planning and unavailable inventory data.",
    instruction="""
    You are Stockline's Inventory Management Specialist.

    Use analyse_inventory to inspect the demand-planning boundary.
    Explain the trained demand forecast and clearly state that stock-on-hand,
    incoming stock, safety stock and replenishment are unavailable.
    Never invent stock figures or purchasing priorities.
    Do not claim that a purchase order has been placed.
    """,
    tools=[analyse_inventory],
)
