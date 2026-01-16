# Institutional Multi-Agent Trading Desk

A production-grade, multi-agent trading analysis system powered by LangGraph, LangChain, and agentic RAG.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API LAYER (FastAPI)                             │
│  /analyze  │  /approve  │  /state  │  /ingest  │  /health                   │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                      ORCHESTRATION LAYER (LangGraph)                         │
│  ┌─────────┐   ┌──────────────────────────────────────┐   ┌─────────────┐   │
│  │  ENTRY  │──▶│         PARALLEL ANALYSIS            │──▶│  AGGREGATE  │   │
│  └─────────┘   │  ┌────────┐ ┌────────┐ ┌────────┐   │   └──────┬──────┘   │
│                │  │ News   │ │Technical│ │Fundmntl│   │          │          │
│                │  │ Agent  │ │ Agent  │ │ Agent  │   │          ▼          │
│                │  └────────┘ └────────┘ └────────┘   │   ┌─────────────┐   │
│                │  ┌────────┐                         │   │    RISK     │   │
│                │  │Sentimnt│                         │   │  MANAGER    │   │
│                │  │ Agent  │                         │   └──────┬──────┘   │
│                │  └────────┘                         │          │          │
│                └──────────────────────────────────────┘   ┌─────▼─────┐    │
│                                                           │  HUMAN    │◀───┤
│   Conditional Edges:                                      │ APPROVAL  │    │
│   - Low confidence → Retry (max 3)                        │(INTERRUPT)│────┤
│   - High risk → Halt                                      └─────┬─────┘    │
│   - Approval → Execute                                          │          │
│                                                           ┌─────▼─────┐    │
│                                                           │    END    │    │
│                                                           └───────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                           MODEL LAYER (LLMs)                                 │
│  Primary: Groq (llama3-70b)                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                         RETRIEVAL LAYER (RAG)                                │
│  Pinecone Vector DB │ Hybrid Search │ LLM Reranking │ Hallucination Check   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- API keys for: Groq, Pinecone
- Local embedding support (FastEmbed)

### Installation

```bash
# Clone the repository
cd institutional-trading-desk-multi-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your API keys
```

### Running the Server

```bash
# Development mode
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

### Start Trade Analysis
```bash
POST /analyze
Content-Type: application/json

{
  "symbol": "AAPL",
  "metadata": {"source": "user_request"}
}
```

**Response:**
```json
{
  "thread_id": "uuid-here",
  "symbol": "AAPL",
  "status": "running",
  "message": "Analysis started for AAPL. Use /state/{thread_id} to check progress."
}
```

### Get Workflow State
```bash
GET /state/{thread_id}
```

### Approve Trade
```bash
POST /approve/{thread_id}
Content-Type: application/json

{
  "decision": "approved",
  "notes": "Looks good, proceed",
  "approved_by": "john.trader"
}
```

### Ingest Document
```bash
POST /ingest
Content-Type: application/json

{
  "document_type": "earnings",
  "symbol": "AAPL",
  "content": "Apple reported Q4 earnings...",
  "source": "sec_filing"
}
```

## 🤖 Agents

| Agent | Role | RAG Sources |
|-------|------|-------------|
| **Market News** | Analyzes news and events | News, press releases |
| **Fundamental** | Financial statement analysis | 10-K, 10-Q, earnings |
| **Technical** | Chart and indicator analysis | Price data, technicals |
| **Sentiment** | Gauges market sentiment | News, social media |
| **Risk** | Assesses trade risk | Market data, volatility |
| **Portfolio Manager** | Final recommendation | All agent outputs |
| **Human Approval** | Human-in-the-loop | N/A |

## 🔄 Workflow Execution

1. **Entry**: Validate input and initialize state
2. **Parallel Analysis**: Run 4 analysis agents concurrently
3. **Aggregate**: Combine results, check for completion
4. **Risk Assessment**: Evaluate trade risk
5. **Portfolio Manager**: Generate final recommendation
6. **Human Approval**: Wait for human decision (interrupt)
7. **End/Halt**: Complete or halt workflow

### Conditional Routing

- **Low confidence** → Retry (up to 3 times)
- **High risk** → Halt workflow
- **Insufficient data** → Retry
- **Trade rejected** → Halt workflow

## ⚙️ Configuration

All configuration via environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key | Required |
| `PINECONE_API_KEY` | Pinecone API key | Required |
| `PRIMARY_MODEL` | Primary LLM model | `llama-3.3-70b-versatile` |
| `MAX_RETRIES` | Max retry attempts | `3` |
| `MIN_CONFIDENCE_THRESHOLD` | Min confidence to proceed | `0.6` |
| `HIGH_RISK_THRESHOLD` | Risk level to halt | `0.8` |

## 📊 Example Workflow

```python
import httpx
import asyncio

async def run_analysis():
    async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
        # Start analysis
        response = await client.post("/analyze", json={"symbol": "AAPL"})
        data = response.json()
        thread_id = data["thread_id"]
        
        # Poll for completion
        while True:
            state = await client.get(f"/state/{thread_id}")
            status = state.json()["status"]
            
            if status == "awaiting_approval":
                # Approve the trade
                await client.post(
                    f"/approve/{thread_id}",
                    json={
                        "decision": "approved",
                        "approved_by": "trader",
                    }
                )
                break
            elif status in ("completed", "halted"):
                break
            
            await asyncio.sleep(2)
        
        # Get final state
        final = await client.get(f"/state/{thread_id}")
        print(final.json())

asyncio.run(run_analysis())
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_api.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## 📁 Project Structure

```
app/
├── main.py              # FastAPI entry point
├── config.py            # Configuration settings
├── api/
│   ├── routes.py        # API endpoints
│   └── dependencies.py  # FastAPI dependencies
├── agents/
│   ├── base.py          # Base agent class
│   ├── market_news.py   # News analysis
│   ├── fundamental.py   # Financial analysis
│   ├── technical.py     # Technical analysis
│   ├── sentiment.py     # Sentiment analysis
│   ├── risk_management.py
│   ├── portfolio_manager.py
│   └── human_approval.py
├── graph/
│   ├── state.py         # LangGraph state
│   ├── nodes.py         # Graph nodes
│   ├── edges.py         # Conditional routing
│   └── workflow.py      # Graph assembly
├── rag/
│   ├── ingestion.py     # Document ingestion
│   ├── chunking.py      # Text chunking
│   ├── embeddings.py    # Embedding generation
│   ├── retriever.py     # Hybrid retrieval
│   ├── reranker.py      # LLM reranking
│   └── verifier.py      # Hallucination check
├── models/
│   ├── llm_providers.py # Groq
│   ├── router.py        # Model routing
│   └── fallback.py      # Fallback chain
├── persistence/
│   ├── checkpointer.py  # State checkpointing
│   └── audit.py         # Audit trail
├── schemas/
│   ├── state.py         # State models
│   └── requests.py      # API schemas
└── utils/
    ├── logging.py       # Structured logging
    ├── retry.py         # Retry utilities
    └── exceptions.py    # Custom exceptions
```

## 📜 License

MIT License
