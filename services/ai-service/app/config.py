"""
Configuration management for AI Service using Pydantic Settings.
"""
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application Settings
    app_name: str = "AI Support Service"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8003
    
    # OpenAI Settings
    openai_api_key: str
    openai_model: str = "gpt-4"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 1000
    
    # Embedding Settings
    embedding_model: str = "text-embedding-ada-002"
    embedding_dimension: int = 1536
    
    # Qdrant Settings
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333
    qdrant_collection: str = "support_documents"
    qdrant_api_key: Optional[str] = None
    
    # RAG Settings
    rag_top_k: int = 5
    rag_score_threshold: float = 0.7
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # Agent Settings
    max_retries: int = 3
    timeout_seconds: int = 30
    
    # Sentiment Thresholds
    sentiment_negative_threshold: float = 0.3
    sentiment_neutral_range: tuple = (0.3, 0.7)
    
    # Escalation Settings
    escalation_keywords: list = [
        "manager", "supervisor", "complaint", "legal",
        "lawsuit", "cancel subscription", "refund"
    ]
    escalation_sentiment_threshold: float = 0.2
    
    # Cost Tracking
    gpt4_input_cost: float = 0.03  # per 1K tokens
    gpt4_output_cost: float = 0.06  # per 1K tokens
    embedding_cost: float = 0.0001  # per 1K tokens
    
    # Caching
    enable_caching: bool = True
    cache_ttl: int = 3600  # 1 hour
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
