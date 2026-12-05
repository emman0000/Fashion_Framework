# Stockline

## AI and Agentic Retail Intelligence Platform

Stockline is a full-stack AI engineering project for fashion and retail decision support. It combines trained machine-learning models, historical product data, inventory data, and a tool-using LLM assistant into two experiences:

- **Customer Studio** helps a shopper explore real historical catalogue items and receive model-ranked recommendations.
- **Business Studio** helps an operator inspect predicted demand, product priorities, and model-ranked stockout risk.

The project deliberately distinguishes between **model output**, **raw historical facts**, and **information that the data does not provide**. It does not invent stock, suppliers, order quantities, margins, or live availability.

---

## 1. Problem We Solve

Retail teams need answers to questions such as:

- Which products are likely to have higher demand next week?
- Which items should a business analyse first?
- Which store-product records have high stockout risk?
- What products can be recommended to a fashion customer?

A normal dashboard often uses static mock values. Stockline instead uses trained models and backend APIs to generate its visible predictions.

---

## 2. Product Overview

```text
                     ┌─────────────────────┐
                     │    React / Vite UI  │
                     └──────────┬──────────┘
                                │
                     ┌──────────▼──────────┐
                     │   FastAPI Backend   │
                     └───────┬──────┬──────┘
                             │      │
             ┌───────────────▼─┐  ┌─▼────────────────┐
             │ Trained ML      │  │ Groq Qwen LLM    │
             │ model services  │  │ with local tools │
             └───────┬─────────┘  └────────┬─────────┘
                     │                     │
        ┌────────────▼────────────┐   ┌────▼──────────────────┐
        │ Historical fashion data │   │ Grounded chat answers │
        │ + retail stock data     │   │ from approved tools   │
        └─────────────────────────┘   └───────────────────────┘
```

### Main technologies

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Framer Motion, Lucide |
| Backend | FastAPI, Pydantic, Uvicorn |
| ML | LightGBM, PyTorch BPR recommender, pandas, scikit-learn |
| Data processing | DuckDB, PyArrow |
| LLM | Groq OpenAI-compatible API using `qwen/qwen3.8-27b` |
| Persistence | Local model artifacts and bounded in-memory chat sessions |

---

## 3. User Experiences

### Customer Studio

| Tab | What it does | Source of truth |
|---|---|---|
| Your Stylist | Answers styling questions and gives real catalogue recommendations. | Groq Qwen + trained BPR recommender |
| Collection | Shows historical catalogue articles and model-ranked research-profile recommendations. | Catalogue data + BPR |
| Discover | Shows 1-, 2-, or 4-week historical trend forecasts. | Trained LightGBM trend models |

The customer assistant is grounded: before it names products, the backend retrieves trained recommender results. It is instructed not to invent product names.

### Business Studio

| Tab | What it does | Source of truth |
|---|---|---|
| Overview | Summarises forecasted article demand and leading products. | LightGBM article-demand model |
| Product Intelligence | Ranks catalogue articles by predicted next-week demand. | LightGBM article-demand model |
| Demand Planning | Shows historical catalogue demand forecasts and a separate stockout-risk research panel. | Demand model + retail inventory models |
| Business Agent | Answers business questions from a mandatory model-backed business context. | Groq Qwen + local data tools |

---

## 4. Data Sources

Stockline uses two separate datasets. They must not be falsely joined because their product IDs belong to different retailers.

### A. Historical fashion dataset

Files:

```text
articles.csv
customers.csv
transactions_train.csv
```

It provides article metadata, customer metadata, and purchase history from September 2018 to September 2020.

It powers:

- fashion product demand forecasting;
- catalogue search;
- customer recommendations;
- trend forecasting.

It does **not** contain warehouse stock, store stock, supplier delivery dates, or purchase orders.

### B. Retail Transactions and Stocks dataset

Files:

```text
retail_sales_ml_apl.csv
retail_inventory_ml_apl.csv
```

It contains 2,326 products across 40 stores, with matching sales and stock records from June 2025 to April 2026.

It provides:

- product/store sales;
- quantity on hand;
- supplier;
- cost and selling price;
- returns;
- product hierarchy.

It powers the separate stockout-risk panel in Demand Planning.

It does **not** contain purchase-order quantities or supplier lead times, so Stockline does not claim to generate an exact purchase order.

---

## 5. Active Trained Models

| Model | Task | Inputs | Output used in product |
|---|---|---|---|
| Article-demand LightGBM | Forecast next-week article demand | Historical weekly sales and article attributes | Dashboard, Product Intelligence, Demand Planning |
| BPR recommender | Rank articles for a historical research profile | Customer/article interaction embeddings | Collection and Customer Stylist |
| Trend LightGBM: 1 week | Predict future purchase-share movement | Product, colour, garment and lagged trend signals | Discover |
| Trend LightGBM: 2 weeks | Same task at 2-week horizon | Same feature family | Discover |
| Trend LightGBM: 4 weeks | Same task at 4-week horizon | Same feature family | Discover |
| Retail demand LightGBM | Predict store-product demand for next 7 days | Stock snapshot, product/store fields, past sales | Replenishment panel |
| Retail stockout-risk LightGBM | Predict stockout condition within next 7 days | Stock snapshot, product/store fields, past sales | Replenishment panel |

### Retail inventory model evaluation

The retail models were evaluated using a temporal holdout: training uses earlier snapshots and testing uses later snapshots.

| Metric | Result |
|---|---:|
| Training rows | 247,925 |
| Later-date test rows | 36,830 |
| 7-day demand MAE | 0.566 units |
| 7-day demand RMSE | 0.790 units |
| Stockout-risk ROC-AUC | 0.960 |

### Trend-model evaluation note

The trend models are integrated and run real LightGBM inference. However, their held-out WAPE did not beat the persistence baseline. The UI therefore labels them as **historical research signals**, not a standalone live decision system.

---

## 6. End-to-End Workflows

### Business demand question

```text
Business user asks a question
        ↓
Backend forces retrieval of business context
        ↓
LightGBM demand forecast + retail stockout-risk results
        ↓
Qwen explains only returned products, stores, and values
```

### Customer recommendation question

```text
Customer asks for clothing advice
        ↓
Backend forces BPR recommender retrieval
        ↓
Real historical catalogue products are returned
        ↓
Qwen explains those products in natural language
```

### Catalogue search

```text
User types: "jadd skiny denim"
        ↓
Case-insensitive search + typo-tolerant vocabulary matching
        ↓
Real catalogue records are ranked
        ↓
Jade Skinny Denim products are displayed
```

Search ranking is derived from real catalogue text; it does not return a hardcoded product list.

---

## 7. API Surface

| Endpoint | Purpose |
|---|---|
| `GET /api/status` | Backend and chat capability status |
| `GET /api/dashboard` | Model-backed business summary |
| `GET /api/products` | LightGBM-ranked products |
| `GET /api/inventory` | Historical catalogue demand-planning data |
| `GET /api/replenishment` | Retail demand and stockout-risk model outputs |
| `GET /api/trends?horizon_weeks=1` | Trained trend forecast, with 1/2/4-week options |
| `GET /api/collection` | Catalogue plus BPR recommendations |
| `GET /api/catalogue/search?q=...` | Case-insensitive, typo-tolerant real catalogue search |
| `POST /api/chat/customer` | Grounded customer assistant |
| `POST /api/chat/business` | Grounded business assistant |

---

## 8. Honest Data Boundaries

This is an important presentation point.

| Claim | Is it valid? | Why |
|---|---|---|
| “This article has high predicted next-week demand.” | Yes | LightGBM demand prediction |
| “This retail store-product has high stockout risk.” | Yes | Retail stockout-risk model |
| “This exact historical-fashion article is out of stock.” | No | Fashion data has no stock field |
| “Order exactly 40 units from supplier X.” | No | No purchase-order or lead-time labels |
| “These are personal recommendations for the current user.” | No | BPR uses anonymised historical research profiles |
| “Current price, size, and availability are known.” | No | Catalogue is historical research data |

This boundary is a design strength: the system reports what its data can support instead of generating believable but false business claims.

---

## 9. Running the Project

### Prerequisites

- Python 3.11+ recommended
- Node.js 20+
- A Groq API key for live chat
- Trained artifacts and data files in their documented local folders

### Environment configuration

Create a local `.env` file. It is ignored by Git.

```env
GROQ_API_KEY=your_groq_key_here
GROQ_API_BASE_URL=https://api.groq.com/openai/v1
STOCKLINE_MODEL=qwen/qwen3.8-27b
STOCKLINE_MODEL_TIMEOUT_SECONDS=45
```

### Start backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Start frontend

```powershell
npm --prefix frontend run dev
```

Open the Vite URL shown in the terminal, normally `http://localhost:5173`.

---

## 10. Verification Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_api_integration.py tests\test_agent_architecture.py -q
npm --prefix frontend run lint
npm --prefix frontend run build
```

Useful live checks:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/dashboard
Invoke-RestMethod "http://127.0.0.1:8000/api/catalogue/search?q=jadd%20skiny%20denim"
Invoke-RestMethod http://127.0.0.1:8000/api/replenishment
```

---

## 11. Suggested Class Presentation Demo

1. Open **Business Studio → Overview** and explain that the demand numbers are LightGBM predictions.
2. Open **Product Intelligence** and show that articles are ranked by predicted next-week units.
3. Open **Demand Planning** and explain the two separate data sources:
   - historical fashion demand;
   - retail stockout-risk research.
4. Open **Customer Studio → Discover** and switch between 1, 2, and 4-week trend forecasts.
5. Open **Collection**, search `jadd skiny denim`, and show typo-tolerant matching.
6. Ask the Stylist: `what should i wear this seuhsummer`.
7. Ask the Business Agent: `which products have the greatest demand and which stores have stockout risk?`
8. Finish by explaining the data limitations and why Stockline does not invent unavailable information.

---

## 12. Project Structure

```text
app/
  api/                  FastAPI endpoints
  services/             Model-serving and intelligence services
  tools/                Approved local tools used by chat
  data_pipeline/        Historical fashion feature/inference pipeline
  trend_intelligence/   Trend evidence components
frontend/               React/Vite application
models/                 Trained model artifacts
data/raw/               Local source datasets (ignored by Git)
scripts/                Training scripts
tests/                  API and architecture tests
```

---

## Team Presentation Summary

> Stockline is not just a chatbot or static dashboard. It is a full-stack retail intelligence system where trained models generate demand, recommendation, trend, and stockout-risk outputs; the LLM explains only approved data-tool results; and the interface clearly marks what cannot be claimed from the available data.
