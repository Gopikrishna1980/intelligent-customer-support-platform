"""
Sentiment Analysis Agent for detecting customer emotions.
"""
from typing import Dict
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from ..config import settings
from ..utils.cost_tracker import cost_tracker


class SentimentAgent:
    """Agent responsible for analyzing customer sentiment and emotions."""
    
    SENTIMENT_LABELS = {
        "positive": "Customer is satisfied, happy, or grateful",
        "neutral": "Customer is calm, asking questions, seeking information",
        "negative": "Customer is frustrated, angry, or disappointed"
    }
    
    def __init__(self, llm: ChatOpenAI):
        """
        Initialize the sentiment agent.
        
        Args:
            llm: Language model instance
        """
        self.llm = llm
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a sentiment analysis expert for customer support.

Analyze the customer's message and determine:
1. Overall sentiment (positive, neutral, or negative)
2. Sentiment score (0.0 = very negative, 0.5 = neutral, 1.0 = very positive)
3. Detected emotions (e.g., frustration, happiness, confusion, urgency)
4. Urgency level (low, medium, high)

Consider:
- Word choice and tone
- Punctuation and capitalization
- Context and implications
- Explicit emotion indicators

Respond in this exact format:
Sentiment: [positive/neutral/negative]
Score: [0.0-1.0]
Emotions: [comma-separated list]
Urgency: [low/medium/high]
Explanation: [brief reasoning]"""),
            ("user", "{message}")
        ])
    
    async def analyze(self, message: str, user_id: str) -> Dict:
        """
        Analyze sentiment of a customer message.
        
        Args:
            message: Customer message to analyze
            user_id: User identifier
            
        Returns:
            Dictionary containing sentiment analysis results
        """
        # Format prompt
        formatted_prompt = self.prompt.format_messages(message=message)
        
        # Convert to text for token counting
        prompt_text = "\n".join([msg.content for msg in formatted_prompt])
        
        # Get sentiment analysis
        response = await self.llm.ainvoke(formatted_prompt)
        response_text = response.content
        
        # Track cost
        cost_info = cost_tracker.track_completion(
            prompt=prompt_text,
            completion=response_text,
            model=settings.openai_model
        )
        
        # Parse response
        analysis = self._parse_analysis(response_text)
        
        return {
            "sentiment": analysis["sentiment"],
            "score": analysis["score"],
            "emotions": analysis["emotions"],
            "urgency": analysis["urgency"],
            "explanation": analysis["explanation"],
            "tokens": cost_info["total_tokens"],
            "cost": cost_info["total_cost"]
        }
    
    def _parse_analysis(self, response: str) -> Dict:
        """
        Parse the LLM response into structured sentiment data.
        
        Args:
            response: LLM response text
            
        Returns:
            Parsed sentiment analysis dictionary
        """
        lines = response.strip().split("\n")
        analysis = {
            "sentiment": "neutral",
            "score": 0.5,
            "emotions": [],
            "urgency": "medium",
            "explanation": ""
        }
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("Sentiment:"):
                sentiment = line.split(":", 1)[1].strip().lower()
                if sentiment in ["positive", "neutral", "negative"]:
                    analysis["sentiment"] = sentiment
            
            elif line.startswith("Score:"):
                try:
                    score = float(line.split(":", 1)[1].strip())
                    analysis["score"] = max(0.0, min(1.0, score))
                except ValueError:
                    pass
            
            elif line.startswith("Emotions:"):
                emotions_str = line.split(":", 1)[1].strip()
                analysis["emotions"] = [
                    e.strip() for e in emotions_str.split(",") if e.strip()
                ]
            
            elif line.startswith("Urgency:"):
                urgency = line.split(":", 1)[1].strip().lower()
                if urgency in ["low", "medium", "high"]:
                    analysis["urgency"] = urgency
            
            elif line.startswith("Explanation:"):
                analysis["explanation"] = line.split(":", 1)[1].strip()
        
        return analysis
    
    def is_negative_sentiment(self, score: float) -> bool:
        """
        Check if sentiment is negative based on score.
        
        Args:
            score: Sentiment score (0-1)
            
        Returns:
            True if sentiment is negative
        """
        return score < settings.sentiment_negative_threshold
    
    def requires_special_attention(
        self,
        sentiment: str,
        score: float,
        urgency: str
    ) -> bool:
        """
        Determine if the message requires special attention.
        
        Args:
            sentiment: Sentiment label
            score: Sentiment score
            urgency: Urgency level
            
        Returns:
            True if special attention is needed
        """
        return (
            sentiment == "negative" or
            score < 0.3 or
            urgency == "high"
        )
