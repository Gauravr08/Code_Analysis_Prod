"""
Error Handling and Retry Logic
"""

import time
import logging
from typing import Callable, TypeVar, Optional
from functools import wraps
from src.config import Config

logger = logging.getLogger(__name__)

T = TypeVar('T')


class CircuitBreaker:
    """Circuit breaker pattern for API calls"""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    def call(self, func: Callable[[], T]) -> T:
        """Execute function with circuit breaker"""
        if self.state == "open":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "half_open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func()
            if self.state == "half_open":
                self.state = "closed"
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "open"
                logger.error(f"Circuit breaker opened after {self.failure_count} failures")
            
            raise e


def retry_with_exponential_backoff(
    max_retries: Optional[int] = None,
    backoff_factor: Optional[float] = None,
    exceptions: tuple = (Exception,)
):
    """Decorator for retry with exponential backoff"""
    max_retries = max_retries or Config.MAX_RETRIES
    backoff_factor = backoff_factor or Config.RETRY_BACKOFF_FACTOR
    
    def decorator(func: Callable[[], T]) -> Callable[[], T]:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        wait_time = backoff_factor ** attempt
                        logger.warning(f"Retry {attempt + 1}/{max_retries} after {wait_time:.2f}s: {str(e)}")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Max retries exceeded for {func.__name__}: {str(e)}")
            
            raise last_exception
        return wrapper
    return decorator


def graceful_degradation(fallback_func: Optional[Callable] = None):
    """Decorator for graceful degradation"""
    def decorator(func: Callable[[], T]) -> Callable[[], T]:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Function {func.__name__} failed, using fallback: {str(e)}")
                if fallback_func:
                    return fallback_func(*args, **kwargs)
                raise e
        return wrapper
    return decorator

