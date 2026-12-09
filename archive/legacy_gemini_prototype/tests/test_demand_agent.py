
import asyncio
from dotenv import load_dotenv

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.config import APP_NAME
from app.agent import root_agent


load_dotenv()


async def run_agent_test(label: str, prompt: str, user_id: str):
    session_service = InMemorySessionService()

    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=user_id,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    message = types.Content(
        role="user",
        parts=[types.Part(text=prompt)],
    )

    print(f"\n{'=' * 65}")
    print(label)
    print("=" * 65)

    response_received = False

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=message,
    ):
        if event.is_final_response():
            if event.content and event.content.parts:
                response_text = "\n".join(
                    part.text
                    for part in event.content.parts
                    if getattr(part, "text", None)
                )

                if response_text:
                    print(response_text)
                    response_received = True

    if not response_received:
        print("No final text response received.")


async def main():
    try:
        await run_agent_test(
            label="TEST 1: STOCKLINE OPERATIONAL FORECAST",
            prompt=(
                "Please generate a 30-day demand forecast for Stockline "
                "using your normal operational forecasting method. "
                "Explain the forecast and its limitations."
            ),
            user_id="demand_test_baseline",
        )

        await run_agent_test(
            label="TEST 2: H&M MACHINE LEARNING BENCHMARK",
            prompt=(
                "Use the H&M historical machine-learning benchmark to "
                "forecast article 0194242050. Explain the predicted "
                "units, forecast period, model and limitations. "
                "Clearly distinguish this from Stockline's operational "
                "forecast."
            ),
            user_id="demand_test_hm",
        )

    except Exception as error:
        print("\nDEMAND AGENT TEST FAILED")
        print(f"{type(error).__name__}: {error}")


if __name__ == "__main__":
    asyncio.run(main())
