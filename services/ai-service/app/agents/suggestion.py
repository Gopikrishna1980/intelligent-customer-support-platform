"""
AI-Powered Response Suggestion Agent
Generates contextual response suggestions for agents
"""
from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class ResponseSuggestion(BaseModel):
    """Model for a suggested response"""
    suggestion: str = Field(description="The suggested response text")
    tone: str = Field(description="Tone of the response (professional, empathetic, technical)")
    confidence: float = Field(description="Confidence score 0-1")
    reasoning: str = Field(description="Why this response is appropriate")


class SuggestionResponse(BaseModel):
    """Model for the complete suggestion response"""
    suggestions: List[ResponseSuggestion] = Field(description="List of suggested responses")
    context_summary: str = Field(description="Brief summary of the conversation context")


class ResponseSuggestionAgent:
    """
    Agent that generates intelligent response suggestions for support agents.
    Uses GPT-4 with few-shot examples and past successful resolutions.
    """
    
    def __init__(self, model_name: str = "gpt-4", temperature: float = 0.7):
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
        self.parser = JsonOutputParser(pydantic_object=SuggestionResponse)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert customer support assistant helping agents respond to tickets.
            
Your role is to generate 3 high-quality response suggestions that:
- Directly address the customer's issue
- Are empathetic and professional
- Provide clear solutions or next steps
- Match the appropriate tone for the situation
- Reference any relevant context from the conversation

Consider the ticket priority, category, and customer sentiment when crafting responses.

{format_instructions}
"""),
            ("user", """Generate response suggestions for this support ticket:

Ticket ID: {ticket_id}
Category: {category}
Priority: {priority}
Status: {status}

Customer Message:
{customer_message}

Conversation History:
{conversation_history}

Customer Sentiment: {sentiment}
Detected Issues: {issues}

Past Successful Resolutions for Similar Issues:
{similar_resolutions}

Generate 3 different response suggestions with varying tones (professional, empathetic, technical).
""")
        ])
        
        self.chain = self.prompt | self.llm | self.parser
    
    async def generate_suggestions(
        self,
        ticket_id: str,
        category: str,
        priority: str,
        status: str,
        customer_message: str,
        conversation_history: str = "",
        sentiment: str = "neutral",
        issues: List[str] = None,
        similar_resolutions: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate response suggestions based on ticket context
        
        Args:
            ticket_id: Unique ticket identifier
            category: Ticket category (billing, technical, etc.)
            priority: Ticket priority (low, medium, high, critical)
            status: Current ticket status
            customer_message: Latest message from customer
            conversation_history: Previous conversation context
            sentiment: Customer sentiment (positive, neutral, negative)
            issues: List of detected issues
            similar_resolutions: Past successful resolutions for reference
            
        Returns:
            Dictionary containing suggestions and context summary
        """
        try:
            # Format similar resolutions
            resolutions_text = ""
            if similar_resolutions:
                for i, res in enumerate(similar_resolutions[:3], 1):
                    resolutions_text += f"\n{i}. Issue: {res.get('issue', 'N/A')}\n"
                    resolutions_text += f"   Resolution: {res.get('resolution', 'N/A')}\n"
                    resolutions_text += f"   Satisfaction: {res.get('satisfaction', 'N/A')}\n"
            else:
                resolutions_text = "No similar past resolutions found."
            
            # Format detected issues
            issues_text = ", ".join(issues) if issues else "None detected"
            
            # Format conversation history
            history_text = conversation_history if conversation_history else "No previous conversation."
            
            result = await self.chain.ainvoke({
                "format_instructions": self.parser.get_format_instructions(),
                "ticket_id": ticket_id,
                "category": category,
                "priority": priority,
                "status": status,
                "customer_message": customer_message,
                "conversation_history": history_text,
                "sentiment": sentiment,
                "issues": issues_text,
                "similar_resolutions": resolutions_text
            })
            
            logger.info(f"Generated {len(result.get('suggestions', []))} suggestions for ticket {ticket_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error generating suggestions: {str(e)}")
            # Return fallback suggestions
            return {
                "suggestions": [
                    {
                        "suggestion": "Thank you for contacting us. I understand your concern and I'm here to help. Let me look into this issue for you.",
                        "tone": "empathetic",
                        "confidence": 0.5,
                        "reasoning": "Fallback response - acknowledges customer and shows willingness to help"
                    }
                ],
                "context_summary": "Unable to analyze context due to an error."
            }
    
    def get_similar_resolutions(
        self,
        category: str,
        keywords: List[str],
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieve similar past ticket resolutions from database
        (This would integrate with your ticket database)
        
        Args:
            category: Ticket category to filter by
            keywords: Keywords to search for
            limit: Maximum number of results
            
        Returns:
            List of similar past resolutions
        """
        # TODO: Implement database query
        # This is a placeholder that would query your ticket database
        # for successfully resolved tickets with high customer satisfaction
        
        return [
            {
                "issue": "Payment processing error",
                "resolution": "Reset payment gateway session and re-processed transaction successfully",
                "satisfaction": "5/5",
                "resolution_time": "15 minutes"
            }
        ]


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test_suggestion():
        agent = ResponseSuggestionAgent()
        
        result = await agent.generate_suggestions(
            ticket_id="TKT-12345",
            category="billing",
            priority="high",
            status="open",
            customer_message="I was charged twice for my subscription this month! Please refund the duplicate charge.",
            sentiment="frustrated",
            issues=["duplicate_charge", "billing_error"]
        )
        
        print("\nGenerated Suggestions:")
        print(f"Context: {result['context_summary']}\n")
        
        for i, suggestion in enumerate(result['suggestions'], 1):
            print(f"\nSuggestion {i} ({suggestion['tone']} tone):")
            print(f"Confidence: {suggestion['confidence']}")
            print(f"Response: {suggestion['suggestion']}")
            print(f"Reasoning: {suggestion['reasoning']}")
    
    asyncio.run(test_suggestion())
