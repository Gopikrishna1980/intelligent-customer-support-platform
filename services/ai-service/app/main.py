"""
AI Service Main Application
Demonstrates: FastAPI, LangChain, LangGraph, RAG, Multi-Agent System
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import logging
from datetime import datetime

# LangChain imports
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.vectorstores import Qdrant
from qdrant_client import QdrantClient

# LangGraph imports
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

# Local imports (to be created)
from app.agents.classifier import ClassifierAgent
from app.agents.responder import ResponderAgent
from app.agents.sentiment import SentimentAgent
from app.agents.escalation import EscalationAgent
from app.rag.vectorstore import VectorStoreManager
from app.utils.cost_tracker import CostTracker
from app.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Service",
    description="Multi-agent AI system for customer support",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
llm = ChatOpenAI(
    model=settings.OPENAI_MODEL,
    temperature=settings.OPENAI_TEMPERATURE,
    max_tokens=settings.OPENAI_MAX_TOKENS,
)

embeddings = OpenAIEmbeddings(model=settings.EMBEDDING_MODEL)

qdrant_client = QdrantClient(url=settings.QDRANT_URL)

vector_store_manager = VectorStoreManager(qdrant_client, embeddings)

cost_tracker = CostTracker()

# Initialize agents
classifier_agent = ClassifierAgent(llm)
responder_agent = ResponderAgent(llm, vector_store_manager)
sentiment_agent = SentimentAgent(llm)
escalation_agent = EscalationAgent(llm)


# ========== Pydantic Models ==========

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    user_id: str
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    response: str
    sources: List[Dict[str, Any]] = []
    confidence: float
    tokens_used: int
    cost: float
    conversation_id: str


class ClassifyRequest(BaseModel):
    title: str
    description: str


class ClassifyResponse(BaseModel):
    category: str
    confidence: float
    subcategory: Optional[str] = None


class SentimentRequest(BaseModel):
    text: str


class SentimentResponse(BaseModel):
    sentiment: str  # positive, neutral, negative
    score: float  # -1 to 1
    urgency: str  # low, medium, high
    reasoning: str


class SuggestRequest(BaseModel):
    ticket_id: str
    context: Dict[str, Any]


class SuggestResponse(BaseModel):
    suggestion: str
    confidence: float
    requires_review: bool
    sources: List[Dict[str, Any]] = []


# ========== LangGraph State ==========

class AgentState(TypedDict):
    """State passed between agents in the workflow"""
    message: str
    user_id: str
    category: Optional[str]
    response: Optional[str]
    sentiment: Optional[Dict]
    should_escalate: bool
    sources: List[Dict]
    metadata: Dict


# ========== LangGraph Workflow ==========

def create_support_workflow():
    """
    Create multi-agent workflow using LangGraph
    Demonstrates: State management, conditional routing, graph composition
    """
    workflow = StateGraph(AgentState)

    # Define workflow nodes
    async def classify_node(state: AgentState) -> AgentState:
        """Classify the ticket category"""
        logger.info(f"Classifying message: {state['message'][:50]}...")
        
        result = await classifier_agent.classify(state['message'])
        
        state['category'] = result['category']
        state['metadata']['classification'] = result
        
        return state

    async def respond_node(state: AgentState) -> AgentState:
        """Generate response using RAG"""
        logger.info(f"Generating response for category: {state['category']}")
        
        result = await responder_agent.respond(
            message=state['message'],
            category=state['category']
        )
        
        state['response'] = result['response']
        state['sources'] = result['sources']
        state['metadata']['confidence'] = result['confidence']
        
        return state

    async def sentiment_node(state: AgentState) -> AgentState:
        """Analyze sentiment"""
        logger.info("Analyzing sentiment...")
        
        result = await sentiment_agent.analyze(state['message'])
        
        state['sentiment'] = result
        state['metadata']['sentiment'] = result
        
        return state

    async def escalation_node(state: AgentState) -> AgentState:
        """Determine if escalation needed"""
        logger.info("Checking escalation criteria...")
        
        should_escalate = await escalation_agent.should_escalate(
            sentiment=state['sentiment'],
            confidence=state['metadata']['confidence']
        )
        
        state['should_escalate'] = should_escalate
        state['metadata']['escalated'] = should_escalate
        
        return state

    # Add nodes to workflow
    workflow.add_node("classify", classify_node)
    workflow.add_node("respond", respond_node)
    workflow.add_node("sentiment", sentiment_node)
    workflow.add_node("escalate", escalation_node)

    # Define edges
    workflow.set_entry_point("classify")
    workflow.add_edge("classify", "respond")
    workflow.add_edge("respond", "sentiment")
    
    # Conditional edge based on sentiment
    def should_check_escalation(state: AgentState) -> str:
        sentiment_score = state['sentiment']['score']
        if sentiment_score < -0.5 or state['sentiment']['urgency'] == 'high':
            return "escalate"
        return END

    workflow.add_conditional_edges(
        "sentiment",
        should_check_escalation,
        {
            "escalate": "escalate",
            END: END
        }
    )
    
    workflow.add_edge("escalate", END)

    return workflow.compile()


# Initialize workflow
support_workflow = create_support_workflow()


# ========== API Endpoints ==========

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Qdrant connection
        collections = qdrant_client.get_collections()
        qdrant_healthy = True
    except Exception as e:
        logger.error(f"Qdrant health check failed: {e}")
        qdrant_healthy = False

    return {
        "status": "healthy" if qdrant_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "qdrant": "up" if qdrant_healthy else "down",
            "llm": "up",  # Assume up if service is running
        }
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint using multi-agent workflow
    Demonstrates: Async operations, workflow execution, cost tracking
    """
    try:
        logger.info(f"Chat request from user {request.user_id}")

        # Initialize state
        initial_state: AgentState = {
            "message": request.message,
            "user_id": request.user_id,
            "category": None,
            "response": None,
            "sentiment": None,
            "should_escalate": False,
            "sources": [],
            "metadata": {
                "conversation_id": request.conversation_id or str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat()
            }
        }

        # Execute workflow - demonstrates LangGraph execution
        final_state = await support_workflow.ainvoke(initial_state)

        # Track costs
        tokens_used = cost_tracker.count_tokens(
            request.message + final_state['response']
        )
        cost = cost_tracker.calculate_cost(tokens_used, model=settings.OPENAI_MODEL)

        return ChatResponse(
            response=final_state['response'],
            sources=final_state['sources'],
            confidence=final_state['metadata'].get('confidence', 0.0),
            tokens_used=tokens_used,
            cost=cost,
            conversation_id=final_state['metadata']['conversation_id']
        )

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/classify", response_model=ClassifyResponse)
async def classify_ticket(request: ClassifyRequest):
    """
    Classify ticket category
    Demonstrates: Single agent usage, prompt engineering
    """
    try:
        text = f"{request.title}\n\n{request.description}"
        result = await classifier_agent.classify(text)

        return ClassifyResponse(
            category=result['category'],
            confidence=result['confidence'],
            subcategory=result.get('subcategory')
        )

    except Exception as e:
        logger.error(f"Classification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sentiment", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """
    Analyze text sentiment
    Demonstrates: Sentiment analysis, structured output
    """
    try:
        result = await sentiment_agent.analyze(request.text)

        return SentimentResponse(
            sentiment=result['sentiment'],
            score=result['score'],
            urgency=result['urgency'],
            reasoning=result['reasoning']
        )

    except Exception as e:
        logger.error(f"Sentiment analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/suggest", response_model=SuggestResponse)
async def generate_suggestion(request: SuggestRequest):
    """
    Generate response suggestion using RAG
    Demonstrates: RAG pipeline, vector search
    """
    try:
        result = await responder_agent.respond(
            message=request.context.get('message', ''),
            category=request.context.get('category', 'general')
        )

        # Determine if human review needed
        requires_review = (
            result['confidence'] < 0.7 or
            request.context.get('sentiment', {}).get('urgency') == 'high'
        )

        return SuggestResponse(
            suggestion=result['response'],
            confidence=result['confidence'],
            requires_review=requires_review,
            sources=result['sources']
        )

    except Exception as e:
        logger.error(f"Suggestion generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
    return {
        "total_requests": cost_tracker.total_requests,
        "total_tokens": cost_tracker.total_tokens,
        "total_cost": cost_tracker.total_cost,
        "average_latency": cost_tracker.average_latency
    }


# ========== Main ==========

if __name__ == "__main__":
    logger.info(f"Starting AI Service on port {settings.PORT}")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower()
    )
