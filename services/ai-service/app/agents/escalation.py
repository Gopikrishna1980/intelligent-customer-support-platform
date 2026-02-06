"""
Escalation Agent for determining when to escalate to human agents.
"""
from typing import Dict, List
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from ..config import settings
from ..utils.cost_tracker import cost_tracker


class EscalationAgent:
    """Agent responsible for determining if a ticket should be escalated to human agents."""
    
    def __init__(self, llm: ChatOpenAI):
        """
        Initialize the escalation agent.
        
        Args:
            llm: Language model instance
        """
        self.llm = llm
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an escalation decision expert for customer support.

Analyze the situation and determine if this should be escalated to a human agent.

Consider these escalation triggers:
1. High-value customer or complex account issues
2. Legal threats, complaints, or regulatory concerns
3. Extremely negative sentiment (angry, threatening)
4. Request for refund or cancellation
5. AI unable to provide satisfactory answer
6. Multiple failed resolution attempts
7. Technical issues requiring specialized knowledge
8. Privacy or security concerns

Current situation:
- Customer Message: {message}
- Category: {category}
- Sentiment: {sentiment} (Score: {sentiment_score})
- AI Confidence: {confidence}

Respond in this format:
Escalate: [YES/NO]
Priority: [LOW/MEDIUM/HIGH/CRITICAL]
Reason: [brief explanation]
Recommended Action: [what human agent should do]"""),
            ("user", "Should this be escalated?")
        ])
    
    async def should_escalate(
        self,
        message: str,
        category: str,
        sentiment: str,
        sentiment_score: float,
        confidence: float,
        user_id: str
    ) -> Dict:
        """
        Determine if the ticket should be escalated.
        
        Args:
            message: Customer message
            category: Message category
            sentiment: Sentiment label
            sentiment_score: Sentiment score (0-1)
            confidence: AI confidence in response
            user_id: User identifier
            
        Returns:
            Dictionary containing escalation decision and details
        """
        # Check rule-based triggers first
        rule_based = self._check_rule_based_escalation(
            message, sentiment_score, category
        )
        
        if rule_based["escalate"]:
            return rule_based
        
        # Use LLM for nuanced decision
        formatted_prompt = self.prompt.format_messages(
            message=message,
            category=category,
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            confidence=confidence
        )
        
        # Convert to text for token counting
        prompt_text = "\n".join([msg.content for msg in formatted_prompt])
        
        # Get escalation decision
        response = await self.llm.ainvoke(formatted_prompt)
        response_text = response.content
        
        # Track cost
        cost_info = cost_tracker.track_completion(
            prompt=prompt_text,
            completion=response_text,
            model=settings.openai_model
        )
        
        # Parse response
        decision = self._parse_decision(response_text)
        decision["tokens"] = cost_info["total_tokens"]
        decision["cost"] = cost_info["total_cost"]
        
        return decision
    
    def _check_rule_based_escalation(
        self,
        message: str,
        sentiment_score: float,
        category: str
    ) -> Dict:
        """
        Check rule-based escalation triggers.
        
        Args:
            message: Customer message
            sentiment_score: Sentiment score
            category: Message category
            
        Returns:
            Escalation decision if triggered, None otherwise
        """
        message_lower = message.lower()
        
        # Check for escalation keywords
        for keyword in settings.escalation_keywords:
            if keyword.lower() in message_lower:
                return {
                    "escalate": True,
                    "priority": "HIGH",
                    "reason": f"Escalation keyword detected: '{keyword}'",
                    "recommended_action": f"Review customer request regarding '{keyword}'",
                    "trigger": "keyword"
                }
        
        # Check sentiment threshold
        if sentiment_score < settings.escalation_sentiment_threshold:
            return {
                "escalate": True,
                "priority": "HIGH",
                "reason": f"Very negative sentiment (score: {sentiment_score:.2f})",
                "recommended_action": "Immediate attention needed - customer is very upset",
                "trigger": "sentiment"
            }
        
        # Check category-based rules
        if category == "Complaint":
            return {
                "escalate": True,
                "priority": "MEDIUM",
                "reason": "Formal complaint filed",
                "recommended_action": "Review complaint and provide personalized response",
                "trigger": "category"
            }
        
        return {
            "escalate": False,
            "priority": "LOW",
            "reason": "No escalation triggers detected",
            "recommended_action": "Continue with AI assistance"
        }
    
    def _parse_decision(self, response: str) -> Dict:
        """
        Parse the LLM escalation decision response.
        
        Args:
            response: LLM response text
            
        Returns:
            Parsed escalation decision dictionary
        """
        lines = response.strip().split("\n")
        decision = {
            "escalate": False,
            "priority": "LOW",
            "reason": "",
            "recommended_action": "",
            "trigger": "llm"
        }
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("Escalate:"):
                value = line.split(":", 1)[1].strip().upper()
                decision["escalate"] = value == "YES"
            
            elif line.startswith("Priority:"):
                priority = line.split(":", 1)[1].strip().upper()
                if priority in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]:
                    decision["priority"] = priority
            
            elif line.startswith("Reason:"):
                decision["reason"] = line.split(":", 1)[1].strip()
            
            elif line.startswith("Recommended Action:"):
                decision["recommended_action"] = line.split(":", 1)[1].strip()
        
        return decision
    
    def get_escalation_summary(self, decision: Dict) -> str:
        """
        Generate a human-readable escalation summary.
        
        Args:
            decision: Escalation decision dictionary
            
        Returns:
            Formatted summary string
        """
        if decision["escalate"]:
            return (
                f"⚠️ ESCALATION REQUIRED\n"
                f"Priority: {decision['priority']}\n"
                f"Reason: {decision['reason']}\n"
                f"Action: {decision['recommended_action']}"
            )
        else:
            return "✅ No escalation needed - AI can handle this request"
