# �️ Technical Deep Dive: Trading Swarm Architecture

This document provides a low-level technical specification of the system's data flow, API payloads, and state transitions.

---

## 🏗️ Detailed System Architecture

```mermaid
graph TD
    subgraph "Frontend Layer (Next.js)"
        UI["React Components (Dashboard)"]
        HOOK["useAnalysisState (SWR Polling)"]
        API_LIB["api.ts (Fetch Wrapper)"]
    end

    subgraph "API Layer (FastAPI)"
        R_START["POST /analyze"]
        R_STATE["GET /state/{id}"]
        R_APPROVE["POST /approve"]
        R_INGEST["POST /ingest"]
    end

    subgraph "Orchestration Layer (LangGraph)"
        CH["SQL Checkpointer"]
        TRA["GraphState Manager"]
        WORK["Trading Flow Graph"]
    end

    subgraph "Agent Swarm (Reasoning)"
        N_NEWS["News Agent"]
        N_FUND["Fundamental Agent"]
        N_TECH["Technical Agent"]
        N_SENT["Sentiment Agent"]
        N_RISK["Risk Manager"]
        N_PM["Portfolio Manager"]
    end

    UI --> HOOK
    HOOK --> API_LIB
    API_LIB --> R_START & R_STATE & R_APPROVE & R_INGEST
    
    R_START --> TRA
    R_STATE --> CH
    R_APPROVE --> TRA
    
    TRA --> WORK
    WORK --> N_NEWS & N_FUND & N_TECH & N_SENT
    N_NEWS & N_FUND & N_TECH & N_SENT --> N_RISK
    N_RISK --> N_PM
    N_PM -- "Interrupt" --> R_STATE
```

---

## 📡 API Payload Specification

### 1. Initialize Analysis
**Endpoint:** `POST /analyze`  
**Payload:**
```json
{
  "symbol": "NVDA",
  "metadata": { "priority": "high", "desk_id": "LDN-01" }
}
```
**Side Effect:** Creates a new `thread_id` and triggers the parallel analysis nodes.

### 2. State Polling
**Endpoint:** `GET /state/{thread_id}`  
**Response (Simplified):**
```json
{
  "thread_id": "uuid-v4",
  "workflow_status": "running | awaiting_approval | completed",
  "current_node": "news_analysis",
  "agent_outputs": {
    "news": { "sentiment": "bullish", "confidence": 0.85 },
    "technical": null
  },
  "messages": [
    { "content": "🚀 Initializing...", "type": "ai", "role": "assistant" }
  ]
}
```

### 3. Lead Trader Approval
**Endpoint:** `POST /approve`  
**Payload:**
```json
{
  "decision": "approved",
  "notes": "Strong technical breakout confirmed by news.",
  "approved_by": "LeadTrader_01"
}
```

---

## 🔄 Internal State Transitions (LangGraph)

The `GraphState` is the single source of truth that travels through the swarm.

| Phase | Transition | Logic |
| :--- | :--- | :--- |
| **Entry** | `START` -> `entry_node` | Initializes `stock_symbol` and sets status to `running`. |
| **Analysis** | `Parallel Analysis Nodes` | Triggers 4 agents. Each agent appends to `agent_outputs`. |
| **Risk** | `Aggregate` -> `Risk` | Evaluates combined signals against volatility metrics. |
| **Synthesis** | `Risk` -> `PortfolioManager` | PM reads all outputs to generate a `TradeRecommendation`. |
| **Pause** | `interrupt_after=["human_approval"]` | Graph halts execution. State is saved to SQL Checkpointer. |
| **Resume** | `Human Input` -> `START` | Graph resumes from `human_approval` node with the approval decisions. |

---

## 🧠 RAG & Embedding Pipeline

When you **Ingest Knowledge**, the system follows a 4-step sequence to ensure the AI "remembers" it:

### Step 1: Payload Reception
`POST /ingest` receives raw text + metadata (e.g., symbol: "TSLA").

### Step 2: Semantic Chunking
Content is broken into overlapping windows (~500 tokens) to preserve context. Each chunk is tagged with the `stock_symbol`.

### Step 3: Vectorization (Embeddings)
Chunks are passed to an embedding model (e.g., HuggingFace/FastEmbed) which converts text into **384-dimensional vectors**.
- **Input:** *"NVDA reporting 40% growth in data center segment."*
- **Output:** `[0.12, -0.05, 0.98, ...]`

### Step 4: Upsert to Pinecone
The vectors + metadata are stored in Pinecone using an index namespace.
- **Retrieval:** During analysis, the News Agent searches for vectors "near" the query *"NVDA growth forecasts"* to pull in those ingested documents as context for its reasoning.

---

## 📊 Component State Mapping

| UI Element | Source Field | Logic |
| :--- | :--- | :--- |
| **Agent Glow** | `current_node` | Glows if `current_node == agent_name + "_analysis"`. |
| **Audit Trail** | `messages` | Renders a timeline of all serialised messages in the state. |
| **Approval Card** | `recommendation` | Populates if `workflow_status == "awaiting_approval"`. |
| **Confidence Bar** | `confidence.score` | Mapped from individual agent results in `agent_outputs`. |
