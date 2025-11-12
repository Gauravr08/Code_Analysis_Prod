"""
Multi-tier Caching Layer
In-memory LRU + Redis for distributed caching
"""

import hashlib
import json
import time
from typing import Any, Optional
from functools import lru_cache
import redis
from src.config import Config


class CacheManager:
    """Multi-tier cache manager with in-memory LRU and Redis"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self._in_memory_cache: dict = {}
        self._cache_timestamps: dict = {}
        
        # Try to connect to Redis
        try:
            self.redis_client = redis.from_url(Config.REDIS_URL, decode_responses=True)
            self.redis_client.ping()  # Test connection
        except Exception:
            # Fallback to in-memory only
            self.redis_client = None
    
    def _make_key(self, file_hash: str, analysis_type: str, model: str) -> str:
        """Create cache key"""
        return f"analysis:{file_hash}:{analysis_type}:{model}"
    
    def get(self, file_hash: str, analysis_type: str, model: str) -> Optional[Any]:
        """Get cached result"""
        key = self._make_key(file_hash, analysis_type, model)
        
        # Try in-memory first
        if key in self._in_memory_cache:
            # Check TTL
            ttl = Config.CACHE_TTL_SNIPPETS if analysis_type == "snippet" else Config.CACHE_TTL_REPOS
            if time.time() - self._cache_timestamps.get(key, 0) < ttl:
                return self._in_memory_cache[key]
            else:
                # Expired, remove
                del self._in_memory_cache[key]
                del self._cache_timestamps[key]
        
        # Try Redis
        if self.redis_client:
            try:
                cached = self.redis_client.get(key)
                if cached:
                    result = json.loads(cached)
                    # Also store in memory for faster access
                    self._in_memory_cache[key] = result
                    self._cache_timestamps[key] = time.time()
                    return result
            except Exception:
                pass
        
        return None
    
    def set(self, file_hash: str, analysis_type: str, model: str, value: Any, ttl: Optional[int] = None):
        """Set cache value"""
        key = self._make_key(file_hash, analysis_type, model)
        
        # Store in memory
        self._in_memory_cache[key] = value
        self._cache_timestamps[key] = time.time()
        
        # Store in Redis
        if self.redis_client:
            try:
                ttl = ttl or (Config.CACHE_TTL_SNIPPETS if analysis_type == "snippet" else Config.CACHE_TTL_REPOS)
                self.redis_client.setex(
                    key,
                    ttl,
                    json.dumps(value)
                )
            except Exception:
                pass
    
    def invalidate(self, file_hash: str):
        """Invalidate all cache entries for a file hash"""
        # Invalidate in memory
        keys_to_remove = [k for k in self._in_memory_cache.keys() if file_hash in k]
        for key in keys_to_remove:
            del self._in_memory_cache[key]
            if key in self._cache_timestamps:
                del self._cache_timestamps[key]
        
        # Invalidate in Redis
        if self.redis_client:
            try:
                pattern = f"analysis:{file_hash}:*"
                keys = self.redis_client.keys(pattern)
                if keys:
                    self.redis_client.delete(*keys)
            except Exception:
                pass
    
    def clear(self):
        """Clear all cache"""
        self._in_memory_cache.clear()
        self._cache_timestamps.clear()
        if self.redis_client:
            try:
                self.redis_client.flushdb()
            except Exception:
                pass


# Global cache instance
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """Get or create cache manager instance"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager

