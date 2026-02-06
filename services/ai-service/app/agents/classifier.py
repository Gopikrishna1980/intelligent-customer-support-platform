"""
Classifier Agent for categorizing customer queries.
"""
from typing import Dict
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from ..config import settings
from ..utils.cost_tracker import cost_tracker


class ClassifierAgent:
    """Agent responsible for classifying customer queries into categories."""
    
    CATEGORIES = [
        "Technical Support",
        "Billing",
        "Account Management",
        "Product Information",
        "General Inquiry",
        "Complaint",
        "Feature Request"
    ]
    
    def __init__(self, llm: ChatOpenAI):
        """
        Initialize the classifier agent.
        
        Args:
            llm: Language model instance
        """
        self.llm = llm
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a customer support query classifier.
            
Your task is to analyze customer messages and classify them into one of these categories:
{categories}

Consider:
1. The main intent of the message
2. Keywords and context
3. Urgency indicators
4. Emotional tone

Respond with ONLY the category name and a brief confidence explanation."""),
            ("user", "{message}")
        ])
    
    async def classify(self, message: str, user_id: str) -> Dict:
        """
        Classify a customer message into a category.
        
        Args:
            message: Customer message to classify
            user_id: User identifier
            
        Returns:
            Dictionary containing category, confidence, and reasoning
        """
        # Format prompt
        formatted_prompt = self.prompt.format_messages(
            categories=", ".join(self.CATEGORIES),
            message=message
        )
        
        # Convert messages to string for token counting
        prompt_text = "\n".join([msg.content for msg in formatted_prompt])
        
        # Get classification
        response = await self.llm.ainvoke(formatted_prompt)
        response_text = response.content
        
        # Track cost
        cost_info = cost_tracker.track_completion(
            prompt=prompt_text,
            completion=response_text,
            model=settings.openai_model
        )
        
        # Parse response
        category = self._extract_category(response_text)
        confidence = self._calculate_confidence(response_text)
        
        return {
            "category": category,
            "confidence": confidence,
            "reasoning": response_text,
            "tokens": cost_info["total_tokens"],
            "cost": cost_info["total_cost"]
        }
    
    def _extract_category(self, response: str) -> str:
        """
        Extract the category from the LLM response.
        
        Args:
            response: LLM response text
            
        Returns:
            Extracted category or "General Inquiry" as default
        """
        response_lower = response.lower()
        
        for category in self.CATEGORIES:
            if category.lower() in response_lower:
                return category
        
        return "General Inquiry"
    
    def _calculate_confidence(self, response: str) -> float:
        """
        Calculate confidence score based on response certainty.
        
        Args:
            response: LLM response text
            
        Returns:
            Confidence score between 0 and 1
        """
        response_lower = response.lower()
        
        # High confidence indicators
        high_confidence_words = ["clearly", "definitely", "obviously", "certainly"]
        # Low confidence indicators
        low_confidence_words = ["might", "possibly", "perhaps", "maybe", "unclear"]
        
        high_count = sum(1 for word in high_confidence_words if word in response_lower)
        low_count = sum(1 for word in low_confidence_words if word in response_lower)
        
        if high_count > low_count:
            return 0.9
        elif low_count > high_count:
            return 0.6
        else:
            return 0.75
