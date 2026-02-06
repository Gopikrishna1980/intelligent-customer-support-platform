"""
Responder Agent for generating customer support responses using RAG.
"""
from typing import Dict, List
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from ..config import settings
from ..utils.cost_tracker import cost_tracker


class ResponderAgent:
    """Agent responsible for generating contextual responses using RAG."""
    
    def __init__(self, llm: ChatOpenAI, vectorstore_manager):
        """
        Initialize the responder agent.
        
        Args:
            llm: Language model instance
            vectorstore_manager: Vector store manager for RAG
        """
        self.llm = llm
        self.vectorstore = vectorstore_manager
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful customer support agent.

Use the following context from our knowledge base to answer the customer's question:

{context}

Guidelines:
1. Be professional, friendly, and empathetic
2. Use the provided context to give accurate information
3. If the context doesn't contain the answer, say so politely
4. Provide step-by-step instructions when relevant
5. Offer to escalate if the issue is complex
6. Keep responses concise but complete (2-3 paragraphs max)

Customer's category: {category}
"""),
            ("user", "{message}")
        ])
    
    async def respond(
        self,
        message: str,
        category: str,
        user_id: str
    ) -> Dict:
        """
        Generate a response to the customer message using RAG.
        
        Args:
            message: Customer message
            category: Classified category
            user_id: User identifier
            
        Returns:
            Dictionary containing response, sources, and metadata
        """
        # Retrieve relevant context from vector store
        retrieval_results = await self.vectorstore.search(
            query=message,
            top_k=settings.rag_top_k,
            score_threshold=settings.rag_score_threshold,
            filter_metadata={"category": category}
        )
        
        # Format context from retrieved documents
        context = self._format_context(retrieval_results)
        
        # Format prompt
        formatted_prompt = self.prompt.format_messages(
            context=context,
            category=category,
            message=message
        )
        
        # Convert to text for token counting
        prompt_text = "\n".join([msg.content for msg in formatted_prompt])
        
        # Generate response
        response = await self.llm.ainvoke(formatted_prompt)
        response_text = response.content
        
        # Track cost
        cost_info = cost_tracker.track_completion(
            prompt=prompt_text,
            completion=response_text,
            model=settings.openai_model
        )
        
        return {
            "response": response_text,
            "sources": [doc["id"] for doc in retrieval_results],
            "context_used": len(retrieval_results),
            "confidence": self._calculate_confidence(retrieval_results),
            "tokens": cost_info["total_tokens"],
            "cost": cost_info["total_cost"]
        }
    
    def _format_context(self, documents: List[Dict]) -> str:
        """
        Format retrieved documents into context string.
        
        Args:
            documents: List of retrieved documents
            
        Returns:
            Formatted context string
        """
        if not documents:
            return "No relevant documentation found in knowledge base."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            context_parts.append(
                f"[Source {i}] {doc['content']}\n"
                f"(Relevance: {doc['score']:.2f})"
            )
        
        return "\n\n".join(context_parts)
    
    def _calculate_confidence(self, documents: List[Dict]) -> float:
        """
        Calculate confidence based on retrieved document scores.
        
        Args:
            documents: Retrieved documents with scores
            
        Returns:
            Confidence score between 0 and 1
        """
        if not documents:
            return 0.3
        
        # Average score of top documents
        avg_score = sum(doc["score"] for doc in documents) / len(documents)
        
        # Normalize to 0-1 range (assuming scores are 0-1)
        return min(max(avg_score, 0.0), 1.0)
