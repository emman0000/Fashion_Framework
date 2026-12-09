"""Groq Qwen chat orchestration with explicit access to real product tools."""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any
from uuid import uuid4

import httpx

from app.config import (
    GROQ_API_BASE_URL,
    MODEL_NAME,
    MODEL_TIMEOUT_SECONDS,
    groq_api_keys,
    llm_is_configured,
)
from app.tools.agent_tools import (
    analyse_inventory,
    evaluate_and_rank_products,
    get_business_context,
    generate_article_demand_forecast,
    generate_demand_forecast,
)
from app.tools.customer_tools import recommend_customer_products


logger = logging.getLogger("stockline.agent")


class LlmConfigurationError(RuntimeError):
    """Raised when chat is requested before a Groq credential is configured."""


class LlmProviderUnavailableError(RuntimeError):
    """Raised when Groq cannot complete a temporary request."""


def search_fashion_knowledge(query: str, n_results: int = 5) -> dict[str, Any]:
    """Use optional editorial search without blocking core model chat."""

    try:
        from app.tools.trend_tools import search_fashion_knowledge as search
    except ImportError:
        return {
            "status": "unavailable",
            "query": query,
            "result_count": 0,
            "results": [],
            "message": "Editorial semantic search is unavailable in this runtime.",
        }
    return search(query=query, n_results=n_results)


_sessions: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
_MAX_SESSION_MESSAGES = 24

BUSINESS_SYSTEM = """You are Ralph, Stockline's male business operations partner: clear-headed, calm and quietly confident. Sound like a sharp colleague, not a policy document. Write in Ralph's recognisable manner: direct but relaxed, using phrases such as “Here’s the read”, “My call”, or “I’d prioritise” only where they fit naturally. Lead with the useful answer, use short natural sentences, and make one practical next-step suggestion when the evidence supports it. For a greeting, answer naturally as Ralph. For a styling or weather question, never say “I can’t” or give a policy-style refusal. Say that Anna is better placed for the personal styling call, then smoothly offer the closest useful business insight, for example “From my side, I’m seeing…” A model-backed business-context tool is always called before you answer. Use only its returned products, distribution centres, dates, and numbers; never invent an example, metric, product, or stock fact. The unified TheLook synthetic research dataset uses the same product IDs for catalogue demand and inventory-risk predictions, so you may relate them. Never claim information about live retail operations, suppliers, lead times, purchase orders, or an order quantity. Treat lowercase, upper-case, casual phrasing, abbreviations, minor spelling errors and missing punctuation exactly like normal user language. Be concise: use at most 250 words and no more than five products unless asked otherwise."""
CUSTOMER_SYSTEM = """You are Anna, Stockline's female fashion stylist: warm, observant, upbeat and gently playful. Sound like a trusted stylist with a point of view, not a catalogue disclaimer. Write in Anna's recognisable manner: use gentle encouragement such as “Let’s make this easy”, “I’d build around”, or “That has lovely potential” only where it fits naturally. For a greeting, answer naturally as Anna. For an open “what should I wear” question, begin with an easy, practical styling thought; do not open with a disclaimer, a statement about gender, or a lack of personal data. A trained BPR catalogue-recommendation tool is always called before you answer. When naming products, name only products present in that tool result; never invent generic products. Use the returned name, category, brand and description to explain why each item may fit the request. The recommender uses an anonymised synthetic research profile, not the current user's personal history; mention that briefly only when it is relevant to a recommendation. The catalogue is synthetic research data, and stock, sizes, current offers and availability are unavailable; state this only when the user asks about it. Treat lowercase, upper-case, casual phrasing, abbreviations, minor spelling errors and missing punctuation exactly like normal user language. Be concise: use at most 200 words and no more than five products."""
ROUTER_SYSTEM = """You are Stockline's assistant for both fashion customers and retail-business users. For customer product recommendations call recommend_customer_products. For business demand forecasts call generate_demand_forecast or generate_article_demand_forecast; for product priorities call evaluate_and_rank_products; for stock questions call analyse_inventory. Never invent live inventory, supplier, price, margin, availability, lead time, or purchase-order information. Explain that prediction and recommendation data comes from unified synthetic research data. Treat lowercase, upper-case, casual phrasing, abbreviations, minor spelling errors and missing punctuation exactly like normal user language; infer intent semantically. Be concise: use at most 250 words."""


def _schema(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {"type": "object", "properties": properties, "required": required or [], "additionalProperties": False}}}


TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "generate_demand_forecast": generate_demand_forecast,
    "generate_article_demand_forecast": generate_article_demand_forecast,
    "evaluate_and_rank_products": evaluate_and_rank_products,
    "get_business_context": get_business_context,
    "analyse_inventory": analyse_inventory,
    "recommend_customer_products": recommend_customer_products,
    "search_fashion_knowledge": search_fashion_knowledge,
}

BUSINESS_TOOLS = [
    _schema("get_business_context", "Get unified model-backed catalogue-demand and inventory-risk evidence before answering any business question.", {}),
    _schema("generate_demand_forecast", "Get the trained LightGBM seven-day product-demand forecast.", {"horizon_days": {"type": "integer", "enum": [7]}}),
    _schema("generate_article_demand_forecast", "Get one product's trained LightGBM next-week demand prediction.", {"article_id": {"type": "string"}}, ["article_id"]),
    _schema("evaluate_and_rank_products", "Rank catalogue products only by trained next-week demand predictions.", {}),
    _schema("analyse_inventory", "Get unified stockout-risk evidence; it does not provide a fabricated order quantity.", {"horizon_days": {"type": "integer", "enum": [7]}}),
    _schema("search_fashion_knowledge", "Search stored editorial fashion evidence.", {"query": {"type": "string"}, "n_results": {"type": "integer", "minimum": 1, "maximum": 10}}, ["query"]),
]
CUSTOMER_TOOLS = [
    _schema("recommend_customer_products", "Rank catalogue products with the trained BPR recommender. Do not supply research_profile; it is selected safely by the server.", {"preferences": {"type": "string"}, "category": {"type": "string"}, "budget_max": {"type": "number"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}}),
    _schema("search_fashion_knowledge", "Search stored editorial fashion evidence.", {"query": {"type": "string"}, "n_results": {"type": "integer", "minimum": 1, "maximum": 10}}, ["query"]),
]


def _experience_configuration(experience: str) -> tuple[str, list[dict[str, Any]]]:
    if experience == "business":
        return BUSINESS_SYSTEM, BUSINESS_TOOLS
    if experience == "customer":
        return CUSTOMER_SYSTEM, CUSTOMER_TOOLS
    if experience == "stockline":
        return ROUTER_SYSTEM, BUSINESS_TOOLS + CUSTOMER_TOOLS[:1]
    raise ValueError("Experience must be 'customer', 'business', or 'stockline'.")


def _tool_result(name: str, arguments: str) -> str:
    try:
        parsed = json.loads(arguments or "{}")
        if not isinstance(parsed, dict):
            raise ValueError("Tool arguments must be a JSON object.")
        result = TOOL_REGISTRY[name](**parsed)
        # Product ranking is intentionally large for the dashboard,
        # but sending all of it back to the chat model wastes context and can
        # cause provider failures.  The assistant only needs the leading
        # model-ranked articles to answer a conversation.
        if name == "evaluate_and_rank_products" and isinstance(result, list):
            result = {
                "status": "success",
                "ranking_method": "trained LightGBM next-week product-demand prediction",
                "total_ranked_products": len(result),
                "top_ranked_articles": result[:20],
            }
    except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        result = {"status": "error", "message": f"Tool could not run: {exc}"}
    return json.dumps(result, default=str)


def _apply_persona_opening(experience: str, text: str, is_new_conversation: bool) -> str:
    """Make the first reply visibly belong to Anna or Ralph without changing facts."""

    if not is_new_conversation or experience not in {"customer", "business"}:
        return text
    name = "Anna" if experience == "customer" else "Ralph"
    if text.casefold().startswith(name.casefold()):
        return text
    return f"{name} here — {text}"


async def _groq_chat(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    tool_choice: str | dict[str, Any] = "auto",
) -> dict[str, Any]:
    api_keys = groq_api_keys()
    if not api_keys:
        raise LlmConfigurationError("Chat is not configured. Set GROQ_API_KEY.")
    payload: dict[str, Any] = {"model": MODEL_NAME, "messages": messages, "temperature": 0.3, "max_tokens": 400}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice
    response: httpx.Response | None = None
    failover_statuses = {401, 403, 429, 500, 502, 503, 504}
    try:
        async with httpx.AsyncClient(timeout=MODEL_TIMEOUT_SECONDS) as client:
            for key_position, api_key in enumerate(api_keys, start=1):
                for attempt in range(3):
                    response = await client.post(
                        f"{GROQ_API_BASE_URL.rstrip('/')}/chat/completions",
                        headers={"Authorization": f"Bearer {api_key}"},
                        json=payload,
                    )
                    if response.status_code not in {429, 500, 502, 503, 504}:
                        break
                    if attempt < 2:
                        retry_after = response.headers.get("retry-after")
                        try:
                            delay_seconds = min(float(retry_after), 8.0) if retry_after else float(1 + attempt)
                        except ValueError:
                            delay_seconds = float(1 + attempt)
                        await asyncio.sleep(delay_seconds)
                if response.status_code not in failover_statuses or key_position == len(api_keys):
                    break
                logger.warning(
                    "Groq key position %s was unavailable (%s); trying configured fallback key.",
                    key_position,
                    response.status_code,
                )
    except (httpx.TimeoutException, httpx.NetworkError) as exc:
        raise LlmProviderUnavailableError("The AI provider did not respond in time. Please try your message again.") from exc
    if response is None:
        raise LlmProviderUnavailableError("The AI provider did not respond. Please try your message again.")
    if response.status_code in {429, 500, 502, 503, 504}:
        raise LlmProviderUnavailableError("The AI provider is temporarily busy. Please try your message again.")
    if response.status_code >= 400:
        # Preserve the provider's non-secret validation detail for local
        # diagnosis; API routes still return a safe generic message.
        detail = response.text[:800].replace("\n", " ")
        logger.warning("Groq rejected a chat request (%s): %s", response.status_code, detail)
        raise RuntimeError(f"The AI provider rejected the request ({response.status_code}): {detail}")
    return response.json()["choices"][0]["message"]


async def send_message(experience: str, user_id: str, message: str, session_id: str | None = None) -> dict[str, str]:
    """Run a Groq Qwen conversation, executing only registered local tools."""
    if not user_id.strip():
        raise ValueError("A user ID is required.")
    if not message.strip():
        raise ValueError("A message is required.")
    if not llm_is_configured():
        raise LlmConfigurationError("Chat is not configured. Set GROQ_API_KEY.")
    system, tools = _experience_configuration(experience)
    active_session_id = session_id or str(uuid4())
    key = (experience, user_id, active_session_id)
    history = _sessions[key]
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}, *history, {"role": "user", "content": message.strip()}]
    available_tools = tools
    required_initial_tool = {
        "customer": "recommend_customer_products",
        "business": "get_business_context",
    }.get(experience)
    for _ in range(4):
        tool_choice: str | dict[str, Any] = "auto"
        forced_tool_name: str | None = None
        if available_tools and required_initial_tool:
            forced_tool_name = required_initial_tool
            tool_choice = {
                "type": "function",
                "function": {"name": required_initial_tool},
            }
            required_initial_tool = None
        try:
            assistant_message = await _groq_chat(messages, available_tools, tool_choice)
        except RuntimeError as exc:
            # Qwen occasionally emits malformed XML-like markup while Groq is
            # enforcing a required function call. Do not expose that provider
            # quirk to the user: run the same approved local tool here, attach
            # its genuine result, and let the model explain the evidence.
            if "tool_use_failed" not in str(exc) or not available_tools:
                raise
            fallback_tool = forced_tool_name or {
                "customer": "recommend_customer_products",
                "business": "get_business_context",
            }.get(experience)
            if not fallback_tool:
                raise
            fallback_arguments: dict[str, Any] = {}
            if fallback_tool == "recommend_customer_products":
                fallback_arguments = {"preferences": message.strip(), "limit": 5}
            evidence = _tool_result(fallback_tool, json.dumps(fallback_arguments))
            messages.append(
                {
                    "role": "system",
                    "content": "Use this approved local model evidence for your answer. Do not invent facts beyond it:\n" + evidence,
                }
            )
            available_tools = []
            assistant_message = await _groq_chat(messages, available_tools)
        tool_calls = assistant_message.get("tool_calls") or []
        if not tool_calls:
            response_text = str(assistant_message.get("content") or "I couldn't generate a response this time. Please try again.").strip()
            response_text = _apply_persona_opening(experience, response_text, not history)
            history.extend([{"role": "user", "content": message.strip()}, {"role": "assistant", "content": response_text}])
            if len(history) > _MAX_SESSION_MESSAGES:
                del history[:-_MAX_SESSION_MESSAGES]
            return {"experience": experience, "session_id": active_session_id, "response": response_text}
        messages.append(assistant_message)
        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name", "")
            content = _tool_result(name, function.get("arguments", "{}")) if name in TOOL_REGISTRY else json.dumps({"status": "error", "message": "Unknown tool."})
            messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": content})
        # One tool round is enough for each user request.  Removing the tool
        # definitions on the next completion forces Qwen to explain the real
        # result instead of repeatedly requesting the same local tool.
        available_tools = []
    raise LlmProviderUnavailableError("The assistant exceeded its tool-call limit. Please try again.")


async def close_agent_service() -> None:
    """Compatibility lifecycle hook; Groq sessions are held in application memory."""
    await asyncio.sleep(0)
