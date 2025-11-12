"""
Configuration management for Code Analyzer
All thresholds and settings are configurable via environment variables
"""

import os
from typing import Literal


class Config:
    """Application configuration with environment variable support"""
    
    # Model Routing Thresholds
    ROUTER_COMPLEXITY_LOW: float = float(os.getenv("ROUTER_COMPLEXITY_LOW", "0.3"))
    ROUTER_COMPLEXITY_HIGH: float = float(os.getenv("ROUTER_COMPLEXITY_HIGH", "0.7"))
    
    # API Keys
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    
    # E2B Configuration
    E2B_API_KEY: str = os.getenv("E2B_API_KEY", "")
    E2B_SANDBOX_TIMEOUT: int = int(os.getenv("E2B_SANDBOX_TIMEOUT", "300"))  # 5 minutes
    
    # Caching Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    CACHE_TTL_SNIPPETS: int = int(os.getenv("CACHE_TTL_SNIPPETS", "86400"))  # 24 hours
    CACHE_TTL_REPOS: int = int(os.getenv("CACHE_TTL_REPOS", "604800"))  # 7 days
    
    # PostgreSQL Checkpointing
    POSTGRES_URL: str = os.getenv("POSTGRES_URL", "postgresql://user:pass@localhost:5432/langgraph")
    
    # Analysis Time Targets
    TARGET_TIME_SNIPPET_SECONDS: int = int(os.getenv("TARGET_TIME_SNIPPET", "10"))  # 5-15s range
    TARGET_TIME_REPO_SECONDS: int = int(os.getenv("TARGET_TIME_REPO", "60"))  # 30-90s range
    
    # LangSmith Observability
    LANGSMITH_API_KEY: str = os.getenv("LANGSMITH_API_KEY", "")
    LANGSMITH_PROJECT: str = os.getenv("LANGSMITH_PROJECT", "code-analyzer")
    LANGSMITH_TRACING: bool = os.getenv("LANGSMITH_TRACING", "true").lower() == "true"
    
    # Output Formats
    DEFAULT_OUTPUT_FORMAT: Literal["json", "markdown", "sarif"] = os.getenv(
        "DEFAULT_OUTPUT_FORMAT", "json"
    )
    
    # Retry Configuration
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_BACKOFF_FACTOR: float = float(os.getenv("RETRY_BACKOFF_FACTOR", "2.0"))
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    
    @classmethod
    def validate(cls) -> list[str]:
        """Validate required configuration and return list of missing keys"""
        missing = []
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        return missing

