# AI Service - Python + LangChain + LangGraph

Production-grade AI service with multi-agent system for intelligent customer support.

## Features

- **Multi-Agent System** with LangGraph orchestration
- **RAG Pipeline** with Qdrant vector database
- **LLM Integration** (OpenAI GPT-4, Claude)
- **Semantic Search** with embeddings
- **Real-time Streaming** responses
- **Cost Tracking** with tiktoken

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    AI Service (FastAPI)                  │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │           LangGraph Multi-Agent System           │  │
│  │                                                   │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐      │  │
│  │  │Classifier│→ │Responder │→ │Sentiment │      │  │
│  │  │  Agent   │  │  Agent   │  │  Agent   │      │  │
│  │  └──────────┘  └──────────┘  └──────────┘      │  │
│  │                      ↓                           │  │
│  │              ┌──────────────┐                    │  │
│  │              │  Escalation  │                    │  │
│  │              │    Agent     │                    │  │
│  │              └──────────────┘                    │  │
│  └──────────────────────────────────────────────────┘  │
│                          ↓                               │
│  ┌──────────────────────────────────────────────────┐  │
│  │              RAG Pipeline                         │  │
│  │                                                   │  │
│  │  Query → Embedding → Vector Search → Rerank     │  │
│  │           ↓              ↓            ↓          │  │
│  │    OpenAI API      Qdrant DB    Context Window  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

## Multi-Agent System

### 1. Classifier Agent
- **Purpose**: Categorize incoming tickets
- **Categories**: Technical, Billing, Account, General
- **Output**: Category + confidence score

### 2. Responder Agent
- **Purpose**: Generate contextual responses
- **Input**: Ticket + category + knowledge base
- **Process**: RAG with semantic search
- **Output**: Draft response + sources

### 3. Sentiment Agent
- **Purpose**: Analyze customer emotion
- **Scale**: Positive, Neutral, Negative, Urgent
- **Output**: Sentiment score + reasoning

### 4. Escalation Agent
- **Purpose**: Identify tickets needing human intervention
- **Criteria**: Sentiment, complexity, confidence
- **Output**: Escalate (yes/no) + reason

## RAG Pipeline

### Embedding Generation
```python
from langchain_openai import OpenAIEmbeddings

embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
vectors = embeddings.embed_documents(documents)
```

### Vector Storage (Qdrant)
```python
from qdrant_client import QdrantClient

client = QdrantClient(url="http://localhost:6333")
client.upsert(
    collection_name="support_knowledge",
    points=[
        {
            "id": doc_id,
            "vector": embedding,
            "payload": {"text": doc_text, "metadata": {...}}
        }
    ]
)
```

### Semantic Search
```python
results = client.search(
    collection_name="support_knowledge",
    query_vector=query_embedding,
    limit=5,
    score_threshold=0.7
)
```

### Context Augmentation
```python
context = "\n\n".join([r.payload["text"] for r in results])
prompt = f"Context: {context}\n\nQuestion: {query}\n\nAnswer:"
```

## LangGraph Workflow

```python
from langgraph.graph import StateGraph, END

workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("classify", classifier_agent)
workflow.add_node("respond", responder_agent)
workflow.add_node("sentiment", sentiment_agent)
workflow.add_node("escalate", escalation_agent)

# Add edges
workflow.set_entry_point("classify")
workflow.add_edge("classify", "respond")
workflow.add_edge("respond", "sentiment")
workflow.add_conditional_edges(
    "sentiment",
    should_escalate,
    {
        True: "escalate",
        False: END
    }
)

graph = workflow.compile()
```

## API Endpoints

### Chat
```bash
POST /api/chat
{
  "message": "How do I reset my password?",
  "conversation_id": "uuid",
  "user_id": "user123"
}

Response:
{
  "response": "To reset your password...",
  "sources": [...],
  "confidence": 0.95,
  "tokens_used": 250,
  "cost": 0.005
}
```

### Classify Ticket
```bash
POST /api/classify
{
  "title": "Cannot login to account",
  "description": "I keep getting error 500"
}

Response:
{
  "category": "Technical",
  "confidence": 0.92,
  "subcategory": "Authentication"
}
```

### Analyze Sentiment
```bash
POST /api/sentiment
{
  "text": "This is unacceptable! I've been waiting for hours!"
}

Response:
{
  "sentiment": "negative",
  "score": -0.8,
  "urgency": "high",
  "reasoning": "Strong negative language, time frustration"
}
```

### Generate Suggestion
```bash
POST /api/suggest
{
  "ticket_id": "ticket123",
  "context": "Customer asking about refund policy"
}

Response:
{
  "suggestion": "Here's our refund policy...",
  "confidence": 0.88,
  "requires_review": false
}
```

## Environment Variables

```env
# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_TEMPERATURE=0.7
OPENAI_MAX_TOKENS=2000

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=optional-api-key
QDRANT_COLLECTION=support_knowledge

# Service
ENVIRONMENT=development
LOG_LEVEL=INFO
PORT=8003

# Embeddings
EMBEDDING_MODEL=text-embedding-ada-002
EMBEDDING_DIMENSION=1536
```

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run service
python app/main.py
```

## Docker

```bash
# Build image
docker build -t ai-service:latest .

# Run container
docker run -p 8003:8003 --env-file .env ai-service:latest
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test
pytest tests/test_agents.py -v
```

## Performance

- **Response Time**: 2-5 seconds (with RAG)
- **Throughput**: 100 requests/minute
- **Vector Search**: < 100ms for 10k documents
- **Token Usage**: ~500-1000 tokens per response
- **Cost**: $0.005-0.01 per request

## Monitoring

- **Prometheus Metrics**: `/metrics` endpoint
- **Health Check**: `/health` endpoint
- **Token Tracking**: Automatic via tiktoken
- **Cost Calculation**: OpenAI API pricing

## Author

Gopikrishna Venepalli
- GitHub: [github.com/Gopikrishna1980](https://github.com/Gopikrishna1980)
- LinkedIn: [linkedin.com/in/gopikrishna-v-a6a528b4](https://linkedin.com/in/gopikrishna-v-a6a528b4)
