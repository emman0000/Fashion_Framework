# Stockline Chat Architecture

Stockline uses Groq's OpenAI-compatible API with `qwen/qwen3.8-27b` for
language interaction and registered local Python tools for data-backed work.
The LLM never produces forecast or recommender numbers by itself.

## Experiences and tools

| Chat route | Available local tools | Purpose |
|---|---|---|
| `POST /api/chat/business` | LightGBM forecast, article forecast, product ranking, inventory boundary, optional editorial search | Demand and product questions |
| `POST /api/chat/customer` | BPR recommender, optional editorial search | Product discovery and fashion questions |
| `POST /api/chat` | The appropriate union of those tools | General entry point |

The chat service performs an iterative tool-call loop: Qwen decides which
registered tool it needs, Stockline executes it locally, and Qwen explains the
returned evidence in natural language. Tool access is allow-listed; Qwen
cannot run arbitrary code or access the data files directly.

## Data boundaries

- Demand and product rankings come from the trained LightGBM article-demand
  model over historical fashion transactions.
- Customer products come from the trained BPR customer/article recommender for
  an anonymised historical research profile, not the current user's history.
- The source has no live inventory, purchase orders, supplier terms, margin,
  current prices or availability. Chat must report these as unavailable.
- Editorial trend search is optional evidence retrieval, not a demand model.

## Sessions and configuration

Conversations are held in bounded backend memory by experience, user ID and
session ID. A process restart clears prior conversation context but not data or
model artifacts. Set `GROQ_API_KEY` in the ignored `.env` file to enable live
chat. The key is never returned by the API.
