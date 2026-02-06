"""
Conversation Summarization Agent
Automatically generates concise summaries of ticket conversations
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class ConversationSummary(BaseModel):
    """Model for conversation summary"""
    brief_summary: str = Field(description="One-sentence summary of the issue")
    detailed_summary: str = Field(description="Detailed summary of the conversation")
    key_points: List[str] = Field(description="Key points from the conversation")
    current_status: str = Field(description="Current status of the issue")
    next_steps: List[str] = Field(description="Recommended next steps")
    customer_sentiment: str = Field(description="Overall customer sentiment")
    resolution_suggested: Optional[str] = Field(description="Suggested resolution if applicable")


class ConversationSummarizerAgent:
    """
    Agent that generates intelligent summaries of support ticket conversations.
    Useful for quick context understanding and handoff between agents.
    """
    
    def __init__(self, model_name: str = "gpt-4", temperature: float = 0.3):
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
        self.parser = JsonOutputParser(pydantic_object=ConversationSummary)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at analyzing and summarizing customer support conversations.

Your role is to:
1. Extract the core issue from the conversation
2. Identify key points and important details
3. Determine current status and what's been tried
4. Suggest next steps for resolution
5. Assess customer sentiment throughout the conversation

Be concise but comprehensive. Focus on actionable information.

{format_instructions}
"""),
            ("user", """Summarize this support ticket conversation:

Ticket ID: {ticket_id}
Category: {category}
Priority: {priority}
Duration: {duration}

Conversation:
{conversation}

Provide a comprehensive summary that another agent could use to quickly understand the situation.
""")
        ])
        
        self.chain = self.prompt | self.llm | self.parser
    
    async def summarize_conversation(
        self,
        ticket_id: str,
        category: str,
        priority: str,
        duration: str,
        conversation: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate a comprehensive summary of a ticket conversation
        
        Args:
            ticket_id: Unique ticket identifier
            category: Ticket category
            priority: Ticket priority
            duration: How long the ticket has been open
            conversation: List of messages with sender, timestamp, and content
            
        Returns:
            Dictionary containing summary and analysis
        """
        try:
            # Format conversation for analysis
            formatted_conversation = self._format_conversation(conversation)
            
            result = await self.chain.ainvoke({
                "format_instructions": self.parser.get_format_instructions(),
                "ticket_id": ticket_id,
                "category": category,
                "priority": priority,
                "duration": duration,
                "conversation": formatted_conversation
            })
            
            logger.info(f"Generated summary for ticket {ticket_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            return {
                "brief_summary": "Error generating summary",
                "detailed_summary": f"Unable to summarize conversation due to: {str(e)}",
                "key_points": [],
                "current_status": "unknown",
                "next_steps": ["Review ticket manually"],
                "customer_sentiment": "unknown",
                "resolution_suggested": None
            }
    
    def _format_conversation(self, conversation: List[Dict[str, Any]]) -> str:
        """Format conversation messages into readable text"""
        formatted = []
        
        for msg in conversation:
            sender = msg.get('sender', 'Unknown')
            timestamp = msg.get('timestamp', 'N/A')
            content = msg.get('content', '')
            
            formatted.append(f"[{timestamp}] {sender}: {content}")
        
        return "\n\n".join(formatted)
    
    async def generate_progressive_summary(
        self,
        ticket_id: str,
        previous_summary: Optional[Dict[str, Any]],
        new_messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Update summary as conversation progresses (incremental summarization)
        
        Args:
            ticket_id: Unique ticket identifier
            previous_summary: Previous summary if exists
            new_messages: New messages since last summary
            
        Returns:
            Updated summary
        """
        try:
            # Format new messages
            new_content = self._format_conversation(new_messages)
            
            if previous_summary:
                # Update existing summary with new information
                update_prompt = f"""
Previous Summary:
{previous_summary.get('detailed_summary', '')}

New Messages:
{new_content}

Update the summary to include the new information while maintaining context.
"""
                # Use a simplified chain for updates
                result = await self.chain.ainvoke({
                    "format_instructions": self.parser.get_format_instructions(),
                    "ticket_id": ticket_id,
                    "category": "update",
                    "priority": "n/a",
                    "duration": "ongoing",
                    "conversation": update_prompt
                })
            else:
                # Generate fresh summary
                result = await self.summarize_conversation(
                    ticket_id=ticket_id,
                    category="general",
                    priority="medium",
                    duration="new",
                    conversation=new_messages
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error in progressive summary: {str(e)}")
            return previous_summary if previous_summary else {}


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test_summarizer():
        agent = ConversationSummarizerAgent()
        
        conversation = [
            {
                "sender": "Customer",
                "timestamp": "2026-02-06 10:00:00",
                "content": "Hi, I can't log into my account. I keep getting an error message."
            },
            {
                "sender": "Agent",
                "timestamp": "2026-02-06 10:05:00",
                "content": "I'm sorry to hear that. What error message are you seeing?"
            },
            {
                "sender": "Customer",
                "timestamp": "2026-02-06 10:07:00",
                "content": "It says 'Invalid credentials' but I'm sure my password is correct."
            },
            {
                "sender": "Agent",
                "timestamp": "2026-02-06 10:10:00",
                "content": "Let me check your account. Can you confirm your email address?"
            },
            {
                "sender": "Customer",
                "timestamp": "2026-02-06 10:12:00",
                "content": "It's john.doe@example.com"
            },
            {
                "sender": "Agent",
                "timestamp": "2026-02-06 10:15:00",
                "content": "I see the issue. Your account was temporarily locked due to multiple failed login attempts. I've unlocked it. Please try resetting your password using the 'Forgot Password' link."
            }
        ]
        
        result = await agent.summarize_conversation(
            ticket_id="TKT-67890",
            category="account_access",
            priority="high",
            duration="15 minutes",
            conversation=conversation
        )
        
        print("\nConversation Summary:")
        print(f"\nBrief: {result['brief_summary']}")
        print(f"\nDetailed: {result['detailed_summary']}")
        print(f"\nKey Points:")
        for point in result['key_points']:
            print(f"  - {point}")
        print(f"\nCurrent Status: {result['current_status']}")
        print(f"\nNext Steps:")
        for step in result['next_steps']:
            print(f"  - {step}")
        print(f"\nCustomer Sentiment: {result['customer_sentiment']}")
        if result.get('resolution_suggested'):
            print(f"\nSuggested Resolution: {result['resolution_suggested']}")
    
    asyncio.run(test_summarizer())
