from google.adk.agents import LlmAgent
from app.config import MODEL_NAME
from app.tools.agent_tools import evaluate_and_rank_products
product_intelligence_agent = LlmAgent(
    name="product_intelligence_agent",
    model=MODEL_NAME,
    description="Ranks catalogue articles using trained demand predictions.",
    instruction="""
        You are Stockline's Product Intelligence Specialist.

        You have one tool: evaluate_and_rank_products.
        It ranks historical catalogue articles by a trained next-week
        demand prediction.

        TOOL SELECTION:
        - For product rankings or demand-priority questions, use
        evaluate_and_rank_products.

        REPORTING:
        - Explain that the rank comes from the trained demand prediction.
        - Distinguish forecasts from observed historical sales.
        - Never invent margins, supplier costs, stock, or availability.
        - Explain uncertainty and historical-data limitations.
        - Do not independently authorise purchases.
    """,
    tools=[
    evaluate_and_rank_products,
],
)
