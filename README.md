# STOCKLINE — TEAM IMPLEMENTATION README

## Fast-Fashion AI & Agentic Intelligence Platform

**Document purpose:** Team implementation handoff  
**Sprint target:** 1–2 intensive nights  
**Scope:** Backend intelligence, ML/product evaluation, trend intelligence and ADK agents. Frontend integration and formal testing are excluded.

---

# 1. Project Overview

Stockline is an AI-powered fast-fashion intelligence platform designed to connect fashion trend intelligence, product evaluation, commercial decision-making and autonomous AI agents.

The objective is to build a system that can understand fashion trends, evaluate products commercially and provide intelligent recommendations to both customers and businesses.

The platform is not intended to be a simple chatbot. It should behave as an intelligent fashion-business ecosystem.

Two main user-facing personalities will interact with users:

- **Customer Agent:** A conversational fashion assistant that understands customer preferences, styling needs, fashion trends and product requirements.
- **Business Agent:** An intelligent business advisor that helps businesses understand trends, evaluate products and make commercially informed decisions.

Behind these agents, specialist agents and deterministic Python tools perform the actual analytical work.

# 2. Architecture Decisions — FINAL

The following decisions have already been agreed upon and should not be changed without team approval.

| Decision | Selected approach |
|---|---|
| Business model | Fast fashion |
| Agent autonomy | High |
| Agent framework | Google Agent Development Kit (ADK) |
| Primary architecture | Multi-agent architecture |
| Customer interaction | Conversational personality-driven agent |
| Business interaction | Conversational business intelligence agent |
| Background intelligence | Specialist agents and Python tools |
| LangGraph | Not retained in the current architecture |
| Product evaluation | Existing deterministic scoring implementation |
| Frontend | Separate integration phase |

### Important architectural principle

Agents handle interaction, reasoning, task selection and tool orchestration.

Python modules handle deterministic calculations, scoring, data processing and analytical operations.

An LLM must not invent commercial metrics or fabricate trend statistics.

# 3. Current Implementation Status

The following progress is established from the project development history.

| Component | Status |
|---|---|
| GitHub repository and collaboration setup | Completed |
| Python backend environment | Established |
| Existing backend foundation | Implemented |
| Product evaluator | Existing scoring preserved; structured explanations, generic competitor matching and scored-trend opportunity integration implemented |
| Product ranking output | Working |
| Component-level scoring | Working |
| Gross-margin calculations | Working |
| Trend Intelligence | Currently being developed |
| ADK multi-agent architecture | Implemented with a router, separate customer/business experiences and persistent session namespaces |
| Customer Agent | Implemented with deterministic product recommendations, editorial search and customer research delegation |
| Business Agent | Implemented with product, trend, demand, inventory, risk, supplier and purchasing specialists |
| Background specialist agents | Implemented for customer research, product intelligence, trend research, forecasting, inventory, risk, suppliers and purchasing |
| Full backend orchestration | Customer/business routes and automatic `/api/chat` routing implemented; database-backed startup requires the ADK `db` extra |
| Frontend integration | Excluded from current sprint |
| Formal testing phase | Follow-up phase; current project suite passes locally (11 tests) |

**Important:** The existing product evaluator must be preserved and extended. Do not rebuild it from scratch.

A previous inventory-planning implementation/documentation should not be treated as the current architecture specification. The current project is the fast-fashion implementation using ADK.

# 4. Remaining Implementation Phases

There are four major backend implementation phases.

## Phase 1 — Trend Intelligence

**Owner: Person 1**

Objective: Build a structured fashion trend intelligence pipeline.

Responsibilities:

1. Complete trend data ingestion.
2. Clean and normalise collected trend data.
3. Extract meaningful fashion trend signals.
4. Identify relevant fashion categories and product attributes.
5. Calculate trend popularity and momentum.
6. Develop trend relevance scoring.
7. Generate structured trend intelligence outputs.
8. Expose the outputs through a reusable Python interface.

Expected output:

- Identified trends.
- Trend categories.
- Popularity/relevance scores.
- Trend momentum.
- Supporting data or source references where available.
- Structured outputs accessible to the product evaluator.

Definition of done:

The module must return structured trend intelligence that another Python module can consume without manually processing its output.

## Phase 2 — Product Intelligence and Evaluation

**Owner: Person 2**

Objective: Complete the existing product evaluation system and connect it to trend intelligence.

Responsibilities:

1. Review the existing product evaluator.
2. Preserve existing scoring components.
3. Connect trend intelligence to product evaluation.
4. Incorporate commercial factors.
5. Evaluate product demand and market relevance.
6. Account for competition and gross-margin potential.
7. Generate explainable component scores.
8. Produce final product rankings.

Existing evaluation work includes:

- Historical demand.
- Gross margin.
- Competitor demand.
- Overall product scoring.
- Projected gross margin.

The existing implementation has already generated successful product rankings.

Expected output:

A product evaluation pipeline that can consume available product data and trend intelligence and return:

- Product identifier.
- Component scores.
- Overall score.
- Commercial indicators.
- Trend relevance.
- Ranking.
- Explanation of the evaluation.

See [Product Intelligence Interface](docs/product_intelligence.md) for the
implemented entry points, output fields, missing-evidence handling and trend
signal semantics.

Definition of done:

The evaluator must accept structured input and return structured rankings without requiring manual intervention.

## Phase 3 — Agentic Intelligence (Google ADK)

**Owner: Person 3**

Objective: Implement the multi-agent architecture.

### 3.1 Customer Agent

The Customer Agent is the primary customer-facing personality.

Responsibilities:

- Understand customer requests.
- Understand style preferences.
- Provide styling recommendations.
- Identify suitable fashion products.
- Use trend intelligence when relevant.
- Use product evaluation results when recommending products.
- Maintain conversational context.

It should feel like a knowledgeable personal fashion assistant rather than a generic chatbot.

### 3.2 Business Agent

The Business Agent is the primary business-facing personality.

Responsibilities:

- Understand business objectives.
- Interpret commercial requirements.
- Retrieve trend intelligence.
- Evaluate product opportunities.
- Explain product rankings.
- Provide business-oriented recommendations.
- Delegate specialist analytical tasks.

It should behave like an intelligent fashion-business consultant.

### 3.3 Background specialist agents

Create specialist agents where they add meaningful functionality.

Suggested responsibilities:

- Trend Intelligence Specialist: Retrieves and interprets trend data.
- Product Evaluation Specialist: Invokes product evaluation tools.
- Market Intelligence Specialist: Interprets available market and competitor information.

Avoid creating agents that simply duplicate another agent's responsibilities.

### 3.4 ADK implementation requirements

- Use Google ADK as the primary framework.
- Define clear agent instructions.
- Give agents appropriate tools.
- Implement specialist delegation.
- Establish shared context/session handling.
- Keep deterministic calculations outside LLM-generated responses.
- Ensure customer and business agents have separate responsibilities.
- Return structured results where appropriate.

Definition of done:

The customer and business agents must be able to invoke the relevant specialist functionality and return meaningful responses using actual backend intelligence.

See [Agent Architecture](docs/agent_architecture.md) for the implemented
agent roles, tools, API routes and session handling.

## Phase 4 — Backend Integration

**Shared responsibility: All three**

Objective: Connect all independently developed modules.

The final backend workflow should support:

1. Receiving a customer or business request.
2. Selecting the appropriate primary agent.
3. Identifying the required specialist operations.
4. Retrieving trend intelligence.
5. Running product evaluation when required.
6. Combining the results.
7. Producing a structured and understandable response.

The integration must establish consistent interfaces between modules.

Definition of done:

The backend must support a complete request-to-response workflow without manually executing individual Python scripts.

# 5. Division of Work

| Person | Ownership | Primary deliverable |
|---|---|---|
| Person 1 | Trend Intelligence | Working trend intelligence module |
| Person 2 | Product Intelligence | Working product evaluation pipeline |
| Person 3 | ADK Agents | Working customer/business agent architecture |
| All three | Integration | Connected backend system |

### Ownership rules

- Each person owns their subsystem.
- Each person is responsible for documenting their module interface.
- Each person must communicate schema changes.
- All changes must be committed to GitHub.
- Shared integration should happen incrementally, not at the end.

# 6. Shared Module Interface Contract

Before implementation proceeds too far, all three developers must agree on common interfaces.

Suggested interfaces:

### Trend Intelligence

```python
def get_trend_intelligence(
    category: str | None = None
) -> dict:
    ...
```

Suggested response:

```python
{
    "category": "womenswear",
    "trends": [
        {
            "name": "Oversized silhouettes",
            "relevance_score": 0.92,
            "momentum": "rising",
            "source": "..."
        }
    ]
}
```

### Product Evaluation

```python
def evaluate_products(
    products: list[dict],
    trend_data: dict
) -> dict:
    ...
```

Suggested response:

```python
{
    "rankings": [
        {
            "product_id": "P001",
            "overall_score": 91.5,
            "component_scores": {},
            "explanation": "..."
        }
    ]
}
```

### Agent interfaces

Customer and business agents should expose clear entry points, accepting user requests and returning structured results.

These signatures are proposed contracts, not a requirement to rewrite existing working functions. Adapt them to the actual implementation where necessary.

# 7. GitHub Collaboration Rules

We must avoid overwriting each other's work.

### Branch strategy

Use separate working branches:

- `feature/trend-intelligence`
- `feature/product-intelligence`
- `feature/adk-agents`

Each person should:

1. Pull the latest `main`.
2. Create or update their assigned branch.
3. Work only within their assigned subsystem where possible.
4. Commit frequently.
5. Push their branch.
6. Open a pull request or coordinate a merge.
7. Resolve conflicts before merging into `main`.

### Commit convention

Examples:

```bash
git add .
git commit -m "feat: complete trend intelligence pipeline"
git push origin feature/trend-intelligence
```

```bash
git commit -m "feat: integrate trend scoring into evaluator"
```

```bash
git commit -m "feat: implement ADK customer and business agents"
```

Do not directly overwrite another developer's implementation.

# 8. Two-Night Sprint Schedule

## Night 1

| Time | Activity |
|---|---|
| Hour 0–1 | Architecture alignment and interface agreement |
| Hour 1–4 | Parallel subsystem development |
| Hour 4–5 | Initial integration |
| Hour 5–6 | Resolve interface mismatches |

## Night 2

| Time | Activity |
|---|---|
| Hour 0–2 | Complete ADK specialist integration |
| Hour 2–4 | Connect complete backend workflow |
| Hour 4–5 | Documentation and implementation handoff |

Frontend integration and formal testing will follow separately.

# 9. Project Completion Criteria

The backend implementation can be considered feature-complete when:

- [x] Trend Intelligence produces structured outputs.
- [x] Product Evaluation consumes scored trend intelligence.
- [x] Existing product scoring remains functional.
- [x] Product rankings are generated successfully.
- [x] ADK customer-facing agent is implemented.
- [x] ADK business-facing agent is implemented.
- [x] Specialist agents are accessible through the primary agents.
- [x] Agents can invoke actual Python tools.
- [x] Shared context and delegation are implemented.
- [ ] Backend modules communicate through agreed interfaces.
- [ ] An end-to-end request produces a coherent response.
- [x] Implementation documentation is updated.

Frontend integration and formal testing are subsequent phases.

# 10. Non-Negotiable Development Principles

1. Do not unnecessarily rewrite completed modules.
2. Do not introduce LangGraph into the current ADK architecture.
3. Do not duplicate business logic inside agents.
4. Do not let LLMs fabricate numerical outputs.
5. Keep interfaces predictable and reusable.
6. Prioritise working functionality over unnecessary complexity.
7. Do not introduce new features unless they are necessary for the agreed scope.
8. Communicate before modifying shared components.
9. Keep GitHub updated throughout development.
10. Document completed functionality accurately.

---

# FINAL TEAM OBJECTIVE

Our immediate goal is to complete the backend intelligence layer of Stockline.

We are building four connected capabilities:

1. Fashion trend intelligence.
2. Commercial product intelligence.
3. Autonomous multi-agent intelligence.
4. Integrated backend orchestration.

Each developer owns a major subsystem, and all three developers contribute to the final integration.

**Target: A coherent, functioning backend within two intensive nights, followed by frontend integration and formal testing.**

Let's prioritise execution, avoid scope creep and finish the system we have already designed.
