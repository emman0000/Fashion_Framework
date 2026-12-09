# Stockline — Agentic Fashion Intelligence Platform

Stockline is a full-stack AI engineering project for fashion-retail research. It combines trained predictive models, connected ecommerce data, role-specific agents, a React interface, and local persona voice into one product.

Two experiences share one active product universe:

- Ralph is the business operations partner. He explains demand and stockout-risk evidence.
- Anna is the customer stylist. She turns real local catalogue and recommender outputs into practical fashion suggestions.

> Honest project claim: Stockline’s innovation is the integration of several trained models, one connected product-ID universe, grounded agents, transparent limitations, and two user experiences. It does not claim to have invented LightGBM, BPR, Groq, Whisper, or Kokoro.

## Contents

- What is working
- Architecture
- Business Studio
- Customer Studio
- Agents
- Voice workflow
- Active models
- Active data
- API reference
- Folder-by-folder guide
- Active files versus legacy files
- Installation and running
- Tests and verification
- Limitations
- Presentation script

## What is working

| Product area | User-facing result | Actual source of result |
| --- | --- | --- |
| Overview | Forecast counts, current-week units, predicted next-week units, top products | Runtime LightGBM demand predictions |
| Product intelligence | Ranked, searchable catalogue | Demand-model ranking plus typo-tolerant local catalogue search |
| Demand planning | Seven-day demand plan | Trained demand model on latest feature snapshot |
| Inventory panel | Product-centre demand and stockout risk | Trained inventory demand and risk models |
| Discover | 1, 2 and 4-week category purchase-share forecasts | Three trained trend models |
| Collection | Catalogue plus recommendations | Trained PyTorch BPR recommender |
| Ralph | Model-grounded business conversation | Groq Qwen plus approved local business tools |
| Anna | Catalogue-aware stylist conversation | Groq Qwen plus approved local recommendation tool |
| Voice input | Spoken question | Groq Whisper transcription |
| Voice output | Anna/Ralph local audio and text revealed while it speaks | Local Kokoro ONNX model |

The dashboard, search, catalogue, forecasts, trend view, inventory-risk view, and recommendations are local model/data functionality. They work without a Groq key. Live chat and microphone transcription need the user’s personal Groq key.

## Architecture

~~~text
React + Vite frontend
    │
    │ HTTP / JSON
    ▼
FastAPI: app/main.py + app/api/routes.py
    ├── Intelligence services ──► processed TheLook snapshots + saved models
    │      ├── demand forecast
    │      ├── stockout-risk forecast
    │      ├── trend forecast
    │      └── BPR recommendations
    │
    ├── Agent service ──► Groq Qwen function calling
    │      ├── Ralph business tools
    │      └── Anna recommendation tool
    │
    └── Voice service
           ├── Groq Whisper transcription
           └── local Kokoro sentence-group WAV generation
~~~

The deterministic/model layer produces evidence. The LLM layer explains it. The LLM is not allowed to invent the numeric prediction, stockout probability, recommended product name, or live-retail fact.

## Business Studio

Business Studio is Ralph’s operational workspace.

### Overview

The summary page shows:

- Number of products forecasted.
- Observed current-week demand from the saved demand snapshot.
- Total trained-model prediction for the next week.
- Forecast period and seven-day horizon.
- Top products ordered by model output.

It does not show real revenue, profit, supplier data, purchase orders, or real warehouse stock because those fields are not present in the research data.

### Product intelligence

This is the product-prioritisation view. Every card/list row is based on a TheLook catalogue record and contains name, category, brand, department, SKU, reference price, current observed units, and predicted next-week demand.

The search box is case-insensitive and tolerant of minor misspellings. It uses normalisation, close-word lookup, and fuzzy similarity over local catalogue names, categories, brands, and departments. Product order is determined by the trained demand prediction, not a manually coded score.

### Demand planning

The historical-catalogue section exposes one-week demand predictions:

- Seven-day forecast horizon.
- Total current/observed units.
- Total predicted next-week units.
- Top products to inspect first.

The connected inventory section shows the same product universe at product/distribution-centre level:

- Synthetic on-hand units from the latest snapshot.
- Predicted next-seven-day demand.
- Predicted end-of-horizon stockout probability.

Stockout risk is not converted into an order quantity. The data has no supplier lead-time, cost, capacity, purchase-order, or receiving constraints, so inventing one would be misleading.

### Business agent — Ralph

Ralph handles questions about expected demand, priority products, product-level forecasts, distribution-centre risk, and forecast scope. Before responding he receives a required local business-context tool result. He can then use these approved tools:

- get_business_context
- generate_demand_forecast
- generate_article_demand_forecast
- evaluate_and_rank_products
- analyse_inventory

His tone is calm and practical: “Here’s the read”, “My call”, and concrete next steps only when supported by returned model evidence. He should not claim live stock, supplier status, lead times, order quantities, margins, or real-world availability.

## Customer Studio

Customer Studio is Anna’s fashion-facing workspace.

### Your stylist — Anna

Anna answers styling questions with a warm, practical personality. A trained BPR recommendation tool is required before she produces a recommendation, so named products must come from the local catalogue/recommender output.

She handles casual language, spelling mistakes, lowercase/uppercase text, and short incomplete requests as normal language. She can explain products by their returned names, categories, brands, and descriptions.

The recommender is based on an anonymised TheLook research profile. It is not the real visitor’s personal history; stock, size, fit, delivery, and live offers are unavailable.

### Discover

Discover is a trained category purchase-share forecast. The user can select 1, 2, or 4 weeks and see:

- Current category share.
- Predicted future share.
- Percentage-point change.
- Held-out MAE label.

It is not a live web/social-media trend scraper and it is not an availability or stock forecast.

### Collection

Collection displays synthetic catalogue records, demand-ranked products, and a small list of unseen products selected by the BPR recommender for the active research profile.

## Agents

### Ralph — business operations partner

| Property | Detail |
| --- | --- |
| Experience route | POST /api/chat/business |
| Required first tool | get_business_context |
| LLM role | Explain model-backed business evidence |
| Main data | TheLook product, inventory, distribution-centre data |
| Cannot honestly provide | Live retail operations, suppliers, lead times, purchase orders, real margin |

### Anna — fashion stylist

| Property | Detail |
| --- | --- |
| Experience route | POST /api/chat/customer |
| Required first tool | recommend_customer_products |
| LLM role | Explain BPR-ranked catalogue products as style guidance |
| Main data | TheLook product catalogue and synthetic research profile |
| Cannot honestly provide | Visitor history, fit, size availability, current offers, real stock |

### Shared chat router

POST /api/chat has a shared router configuration. The frontend normally uses the explicit customer or business route because it already knows the active workspace.

### Grounding sequence

~~~text
User question
  → FastAPI chat route
  → Groq Qwen receives persona prompt + registered tool schema
  → backend executes an approved local tool
  → local trained model/service returns evidence
  → Qwen explains only that evidence
  → Anna or Ralph response reaches the interface
~~~

Tool use is limited to one evidence round per request. If a provider returns a malformed tool call, the backend executes the required approved tool itself and passes that evidence to the LLM rather than exposing a raw provider failure.

## Voice workflow

Voice is optional; typed chat works without microphone permission.

~~~text
Hold microphone
  → Browser MediaRecorder creates WebM / MP4 / Ogg audio
  → POST /api/voice/turn/customer or /business
  → Groq Whisper transcribes the speech
  → grounded Anna/Ralph response is generated
  → POST /api/voice/speech/stream/{experience}
  → full response is divided into small sentence groups
  → local Kokoro renders each group to WAV
  → browser plays groups in order and reveals matching text during playback
~~~

| Persona | Local Kokoro voice | Purpose |
| --- | --- | --- |
| Anna | af_bella | Feminine American-English stylist voice |
| Ralph | am_michael | Masculine American-English operations voice |

Kokoro runs locally through ONNX. It has no cloud-TTS token or per-character cost. Qwen chat and Whisper transcription still use Groq. If local speech is unavailable, the frontend can fall back to the browser speech engine so the answer remains accessible.

## Active models

| Capability | Runtime artifact | Family | Product use |
| --- | --- | --- | --- |
| Product demand | models/thelook/demand_model.joblib | LightGBM regressor | Next-week product demand, dashboard, product ranking |
| Product-centre demand | models/thelook/inventory_models.joblib | LightGBM regressor | Next-seven-day inventory demand |
| Stockout risk | models/thelook/inventory_models.joblib | LightGBM classifier | End-of-horizon stockout probability |
| 1-week trend | models/thelook/trend_1w.joblib | LightGBM regressor | Category purchase-share prediction |
| 2-week trend | models/thelook/trend_2w.joblib | LightGBM regressor | Category purchase-share prediction |
| 4-week trend | models/thelook/trend_4w.joblib | LightGBM regressor | Category purchase-share prediction |
| Recommendations | models/thelook/bpr_recommender.pt | PyTorch BPR embeddings | Rank unseen products for research profile |
| Local speech | models/kokoro/.../kokoro-v1.0.onnx plus voices-v1.0.npz | Kokoro ONNX neural TTS | Anna/Ralph local voice |
| Chat LLM | Groq-hosted qwen/qwen3.8-27b by default | Hosted LLM | Natural-language explanation of tool evidence |
| Speech-to-text | Groq-hosted whisper-large-v3-turbo | Hosted Whisper | Voice transcription |

### Trained by the project versus integrated

The TheLook artifacts are project-trained files used for genuine runtime inference. Kokoro, Qwen, and Whisper are pre-trained third-party models integrated into the product; this project does not claim to have fine-tuned them.

models/thelook/evaluation_metrics.json contains the saved evaluation summary. The application uses this for displayed metrics while making predictions again at runtime from the point-in-time feature snapshots.

## Active data

| Location | Contents | Runtime use |
| --- | --- | --- |
| data/processed/thelook/latest_demand_features.parquet | Latest product demand features and catalogue attributes | Demand model, dashboard, product list, search, collection |
| data/processed/thelook/latest_inventory_features.parquet | Latest product-centre inventory features | Inventory demand and stockout-risk models |
| data/processed/thelook/latest_trend_features.parquet | Category purchase-share features | Trend models |
| models/thelook/recommender_mappings.json | Product mapping, synthetic profiles, prior history | BPR recommendation lookup |

The underlying research source is TheLook synthetic ecommerce data, which connects product, orders, events, inventory units, and distribution centres. That common entity structure is why demand, inventory risk, trends, recommendation, and catalogue records align.

The local data/raw directory can contain original H&M, TheLook, and retail training data. It is training-only, multi-gigabyte material; the prepared app does not read it at runtime and it is not committed to GitHub.

## API reference

### Service and model endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /health | Backend health and safe LLM configuration state |
| GET | /api/status | Frontend capability status |
| GET | /api/models | Registered model metadata |
| GET | /api/models/{model_id}/schema | Schema for a registered model-service artifact |
| POST | /api/models/{model_id}/predict | Schema-validated legacy/model-service prediction |
| POST | /api/models/hm-bpr-recommender/recommend | Legacy H&M recommender API, not the active Collection flow |

### Product intelligence endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/dashboard?horizon_days=7 | Overview payload |
| GET | /api/products | Demand-ranked products |
| GET | /api/catalogue/search?q=... | Typo-tolerant catalogue search |
| GET | /api/inventory?horizon_days=7 | Demand-planning payload |
| GET | /api/replenishment | Product-centre demand and stockout-risk payload |
| GET | /api/trends?horizon_weeks=1 | 1, 2, or 4-week trend prediction |
| GET | /api/collection | Catalogue and BPR recommendations |

### Agent and voice endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | /api/chat | Shared chat router |
| POST | /api/chat/customer | Anna chat |
| POST | /api/chat/business | Ralph chat |
| POST | /api/voice/turn/customer | Whisper + Anna grounded response |
| POST | /api/voice/turn/business | Whisper + Ralph grounded response |
| POST | /api/voice/speech/{experience} | Small local WAV utility response |
| POST | /api/voice/speech/stream/{experience} | Full sentence-group local voice stream |

## Folder-by-folder guide

~~~text
Stockline/
├── app/                                  # FastAPI application
│   ├── main.py                           # App, CORS, local-voice warm-up
│   ├── config.py                         # Safe configuration/key lookup
│   ├── api/routes.py                     # HTTP endpoints
│   ├── services/
│   │   ├── agent_service.py              # Groq Qwen, tool schemas, personas
│   │   ├── thelook_data_service.py       # ACTIVE model/runtime inference
│   │   ├── intelligence_service.py       # ACTIVE frontend payload composition
│   │   ├── voice_service.py              # Whisper + Kokoro
│   │   ├── model_service.py              # Registry-driven legacy APIs
│   │   ├── trend_model_service.py        # Earlier trend-service path
│   │   ├── replenishment_model_service.py# Earlier replenishment-service path
│   │   └── fashion_data_service.py       # Earlier H&M data-service path
│   ├── tools/                            # Agent evidence tools + earlier utilities
│   ├── agents/                           # Earlier agent-module research source
│   ├── data_pipeline/                    # H&M data/training research code
│   ├── trend_intelligence/               # Earlier editorial-trend research code
│   ├── rag/                              # Earlier RAG/vector-store research code
│   └── data/                             # Earlier prototype JSON/RAG material
├── frontend/                             # React 19 + Vite frontend
│   ├── src/App.jsx                       # Pages, chat, search, voice playback
│   ├── src/App.css                       # Visual design system
│   ├── public/agents/                    # Anna/Ralph artwork
│   ├── vite.config.js                    # Development proxy to port 8000
│   ├── package.json                      # npm scripts/dependencies
│   └── package-lock.json                 # Reproducible npm install
├── data/
│   ├── processed/thelook/                # ACTIVE compact feature snapshots
│   └── raw/                              # Optional large original training datasets
├── models/
│   ├── thelook/                          # ACTIVE trained demand/risk/trend/BPR models
│   ├── kokoro/                           # ACTIVE local TTS weights, tracked through LFS
│   ├── artifacts/, hm/, retail_inventory/, trend_models/
│   │                                     # Earlier trained research artifacts
│   └── *.zip                             # Export/training bundles, not active runtime
├── scripts/
│   ├── bootstrap.ps1                     # Fresh-clone setup
│   ├── train_thelook_models.py           # Rebuild active TheLook models from raw data
│   └── train_replenishment_models.py     # Earlier inventory research trainer
├── tests/                                # Active automated tests
├── docs/                                 # Earlier architecture/model documentation
├── archive/legacy_gemini_prototype/      # Inactive preserved Gemini/ADK prototype
├── requirements.txt                      # Python runtime requirements
├── requirements-dev.txt                  # Development Python requirements
├── .env.example                          # Safe key/config template
├── .gitignore                            # Protects secrets, caches, raw data
├── .gitattributes                        # Git LFS rules for Kokoro assets
├── pytest.ini                            # Pytest test-path configuration
└── README.md                             # This guide
~~~

Generated local directories are intentionally not source of truth:

- .venv — local Python environment.
- frontend/node_modules — local npm install.
- .runtime — local session/database state.
- .pytest_cache, __pycache__, and frontend/dist — generated checks/builds.

## Active files versus legacy files

The current visible product follows this active path:

~~~text
frontend
  → app/api/routes.py
  → app/services/intelligence_service.py
  → app/services/thelook_data_service.py
  → data/processed/thelook + models/thelook

chat / voice
  → app/services/agent_service.py + app/services/voice_service.py
  → Groq Qwen / Whisper + approved TheLook tools + local Kokoro
~~~

Other files remain for research provenance, training, old tests, and earlier iterations. They are not all used by the current tabs.

| Location | Status |
| --- | --- |
| archive/legacy_gemini_prototype | Preserved, inactive; no active runtime import or route |
| app/tools, app/agents, app/trend_intelligence, app/rag | Earlier research/prototype utilities retained for study |
| models/artifacts, models/hm, models/retail_inventory, models/trend_models | Earlier artifacts; current UI uses models/thelook |
| data/raw | Training only; not required for running the prepared product |
| .venv, node_modules, .runtime, dist | Generated per machine; never commit them |

No active product code imports Google ADK or Gemini. Current chat/voice uses Groq plus local Kokoro.

## Installation and running

### Requirements

- Python 3.11+.
- Node.js 20+ and npm.
- Git LFS if cloning from GitHub.
- eSpeak NG for local Kokoro pronunciation.
- A personal Groq key for live chat and Whisper transcription.

### Clone with LFS

Use Git clone, not GitHub’s ZIP download, so the large local voice weights are available:

~~~powershell
git clone https://github.com/emman0000/Fashion_Framework.git
cd Fashion_Framework
git lfs pull
~~~

### Install eSpeak NG once on Windows

~~~powershell
winget install --id eSpeak-NG.eSpeak-NG --exact
~~~

### Bootstrap dependencies

~~~powershell
.\scripts\bootstrap.ps1
~~~

The bootstrap script creates .venv, installs requirements.txt, runs npm ci, and creates .env from the template if missing. It does not create a real API credential.

### Configure .env

~~~env
GROQ_API_KEY=your_own_key_here
# Optional comma-separated fallback-key pool:
GROQ_API_KEYS=
GROQ_API_BASE_URL=https://api.groq.com/openai/v1
STOCKLINE_MODEL=qwen/qwen3.8-27b
STOCKLINE_MODEL_TIMEOUT_SECONDS=45
~~~

Never commit .env; it is deliberately ignored by Git.

### Start backend

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
~~~

### Start frontend

~~~powershell
npm --prefix frontend run dev
~~~

Open the Vite address, usually http://localhost:5173.

If port 8000 is unavailable, select another backend port and set the frontend VITE_API_URL accordingly.

## Tests and verification

~~~powershell
# Backend
.\.venv\Scripts\python.exe -m pytest -q

# Frontend
npm --prefix frontend run lint
npm --prefix frontend run build
~~~

Verified publication state:

| Check | Result |
| --- | --- |
| Backend suite | 32 passed |
| Frontend lint | passed |
| Frontend production build | passed |
| Local Kokoro speech route | returned valid WAV audio |
| Voice stream route | returned ordered sentence-group stream events |
| Dashboard/catalogue/inventory/trend/collection integration tests | passed |

Useful live checks after starting the backend:

~~~powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/dashboard
Invoke-RestMethod "http://127.0.0.1:8000/api/catalogue/search?q=calvin%20klien"
Invoke-RestMethod http://127.0.0.1:8000/api/replenishment
Invoke-RestMethod "http://127.0.0.1:8000/api/trends?horizon_weeks=4"
~~~

## Limitations

1. Synthetic research data: TheLook is not a live retailer connection.
2. No truthful order quantity: supplier and purchasing labels are absent.
3. Research-profile recommender: it is not personalisation for the current visitor.
4. No live size, fit, delivery, price, or offer data.
5. Local TTS is CPU work: first startup can be slower on low-power machines.
6. Groq credentials are personal: they cannot be included in GitHub and must be rotated if ever exposed.
7. Legacy files are preserved intentionally: their existence does not mean every old model powers the current UI.

## Presentation script

> Stockline is an applied agentic-AI fashion-retail intelligence platform. It combines trained LightGBM demand, inventory-risk, and category-share models; a PyTorch BPR recommender; grounded Groq agents; and local Kokoro voice in a single frontend. The LLM does not invent core business numbers: it receives local model evidence first, then explains it in natural language.

Suggested live demo:

1. Open Business Studio → Overview and identify the model-derived demand totals.
2. Open Product intelligence, search with a typo, and show the real catalogue match.
3. Open Demand planning and distinguish demand prediction from stockout risk.
4. Open Discover and switch between 1, 2, and 4 weeks.
5. Ask Ralph about the highest-risk distribution-centre products.
6. Open Customer Studio → Collection and show BPR recommendations.
7. Ask Anna a style question using the microphone and show text appearing as the full local persona voice speaks.

