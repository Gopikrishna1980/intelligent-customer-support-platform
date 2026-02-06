"""
Cost tracking utility for monitoring LLM API usage and costs.
"""
import tiktoken
from typing import Dict, Optional
from datetime import datetime
from ..config import settings


class CostTracker:
    """Track token usage and estimated costs for LLM operations."""
    
    def __init__(self):
        """Initialize cost tracker with token encoder."""
        self.encoder = tiktoken.encoding_for_model("gpt-4")
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_embedding_tokens = 0
        self.total_cost = 0.0
        self.operation_count = 0
        self.operations = []
    
    def count_tokens(self, text: str) -> int:
        """
        Count the number of tokens in a text string.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Number of tokens
        """
        return len(self.encoder.encode(text))
    
    def track_completion(
        self,
        prompt: str,
        completion: str,
        model: str = "gpt-4"
    ) -> Dict[str, float]:
        """
        Track a completion operation and calculate cost.
        
        Args:
            prompt: Input prompt text
            completion: Generated completion text
            model: Model used for generation
            
        Returns:
            Dictionary with token counts and cost
        """
        input_tokens = self.count_tokens(prompt)
        output_tokens = self.count_tokens(completion)
        
        # Calculate cost based on model
        if "gpt-4" in model:
            input_cost = (input_tokens / 1000) * settings.gpt4_input_cost
            output_cost = (output_tokens / 1000) * settings.gpt4_output_cost
        else:
            # Default to GPT-4 pricing
            input_cost = (input_tokens / 1000) * settings.gpt4_input_cost
            output_cost = (output_tokens / 1000) * settings.gpt4_output_cost
        
        total_cost = input_cost + output_cost
        
        # Update totals
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_cost += total_cost
        self.operation_count += 1
        
        # Record operation
        operation = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": "completion",
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": total_cost
        }
        self.operations.append(operation)
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "total_cost": total_cost
        }
    
    def track_embedding(self, text: str) -> Dict[str, float]:
        """
        Track an embedding operation and calculate cost.
        
        Args:
            text: Text to embed
            
        Returns:
            Dictionary with token count and cost
        """
        tokens = self.count_tokens(text)
        cost = (tokens / 1000) * settings.embedding_cost
        
        # Update totals
        self.total_embedding_tokens += tokens
        self.total_cost += cost
        self.operation_count += 1
        
        # Record operation
        operation = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": "embedding",
            "tokens": tokens,
            "cost": cost
        }
        self.operations.append(operation)
        
        return {
            "tokens": tokens,
            "cost": cost
        }
    
    def get_summary(self) -> Dict:
        """
        Get summary of all tracked operations.
        
        Returns:
            Summary dictionary with totals and statistics
        """
        return {
            "total_operations": self.operation_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_embedding_tokens": self.total_embedding_tokens,
            "total_tokens": (
                self.total_input_tokens + 
                self.total_output_tokens + 
                self.total_embedding_tokens
            ),
            "total_cost": round(self.total_cost, 4),
            "average_cost_per_operation": (
                round(self.total_cost / self.operation_count, 4)
                if self.operation_count > 0 else 0
            )
        }
    
    def get_recent_operations(self, limit: int = 10) -> list:
        """
        Get recent operations.
        
        Args:
            limit: Maximum number of operations to return
            
        Returns:
            List of recent operations
        """
        return self.operations[-limit:]
    
    def reset(self):
        """Reset all counters and operations."""
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_embedding_tokens = 0
        self.total_cost = 0.0
        self.operation_count = 0
        self.operations = []


# Global cost tracker instance
cost_tracker = CostTracker()
