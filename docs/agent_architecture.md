# Stockline Agent Architecture

Stockline uses Google ADK agents for conversation and specialist delegation.
Deterministic scores, forecasts and product matching remain Python tools.

## Primary agents

- `stockline_router` is the general entry point. It transfers shopping and
  styling requests to `customer_agent`, and business or operations requests to
  `business_agent`.
- `customer_agent` handles personal product discovery and styling. It can call
  `recommend_customer_products`, search indexed editorial fashion evidence,
  and delegate broad aggregate customer research to `customer_research_agent`.
- `business_agent` coordinates product, trend, demand, inventory, supplier,
  purchasing and risk specialists. It presents their results as one business
  recommendation and must not claim an order or external action occurred.

## Specialist responsibilities and tools

| Specialist | Responsibility | Python tools/data |
|---|---|---|
| `customer_research_agent` | Summarise the simulated customer segment and stated preferences | `load_market_data` |
| `product_intelligence_agent` | Explain product rankings and trend-aware opportunities | `evaluate_and_rank_products`, `analyse_commercial_opportunities` |
| `trend_research_agent` | Refresh and search fashion editorial evidence | `refresh_fashion_knowledge`, `search_fashion_knowledge`, `load_market_data` |
| `demand_forecasting_agent` | Separate Stockline baseline forecasts from H&M research predictions | `generate_demand_forecast`, `generate_hm_benchmark_forecast` |
| Inventory, risk, supplier and purchasing specialists | Calculate operational analysis and bounded recommendations | Corresponding deterministic tools in `app/tools/agent_tools.py` |

Tools return structured Python data. Agents explain those results, preserve
their limitations and do not create numerical business evidence themselves.
The customer catalogue is simulated; the recommendation tool reports
historical sample prices and sales plus the product evaluator's business
ranking as separate commercial context. A business score is not personal style
fit. The tool does not claim live availability, sizes, colours or fit.

## API and session handling

- `POST /api/chat` uses the router to select customer or business experience.
- `POST /api/chat/customer` and `POST /api/chat/business` select an experience
  directly.
- All runners use the persistent ADK `DatabaseSessionService`. Customer,
  business and router conversations have separate app namespaces; a supplied
  session ID must belong to the selected experience and user.
- FastAPI prepares the session database at startup and closes it at shutdown.

Set `GOOGLE_API_KEY` and optional model/database settings in `.env`. The
application loads that file before reading its runtime configuration.
