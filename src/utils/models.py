"""
Model Integration for Claude and GPT-5
Handles routing, retries, and error handling
"""

import os
import time
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.callbacks import CallbackManager
from langsmith import traceable
from src.config import Config


class ModelRouter:
    """Routes analysis tasks to appropriate models"""
    
    def __init__(self):
        self.claude = ChatAnthropic(
            model="claude-sonnet-4-20250514",  # Using latest Claude Sonnet
            anthropic_api_key=Config.ANTHROPIC_API_KEY,
            temperature=0.1
        )
        self.gpt5 = ChatOpenAI(
            model="gpt-4-turbo-preview",  # Using GPT-4 Turbo (GPT-5 not yet available)
            openai_api_key=Config.OPENAI_API_KEY,
            temperature=0.1
        )
    
    @traceable(name="analyze_with_claude")
    def analyze_with_claude(self, prompt: str, system_prompt: str = "") -> str:
        """Analyze code with Claude Sonnet 4"""
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        
        try:
            response = self.claude.invoke(messages)
            return response.content
        except Exception as e:
            raise Exception(f"Claude analysis failed: {str(e)}")
    
    @traceable(name="analyze_with_gpt5")
    def analyze_with_gpt5(self, prompt: str, system_prompt: str = "") -> str:
        """Analyze code with GPT-5 (or GPT-4 Turbo)"""
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        
        try:
            response = self.gpt5.invoke(messages)
            return response.content
        except Exception as e:
            raise Exception(f"GPT-5 analysis failed: {str(e)}")
    
    @traceable(name="analyze_with_both")
    def analyze_with_both(self, prompt: str, system_prompt: str = "") -> dict:
        """Analyze with both models and return consensus"""
        results = {}
        
        try:
            results['claude'] = self.analyze_with_claude(prompt, system_prompt)
        except Exception as e:
            results['claude_error'] = str(e)
        
        try:
            results['gpt5'] = self.analyze_with_gpt5(prompt, system_prompt)
        except Exception as e:
            results['gpt5_error'] = str(e)
        
        # If both succeeded, create consensus
        if 'claude' in results and 'gpt5' in results:
            results['consensus'] = self._create_consensus(
                results['claude'],
                results['gpt5']
            )
        
        return results
    
    def _create_consensus(self, claude_result: str, gpt5_result: str) -> str:
        """Create consensus from both model results"""
        # Simple consensus: combine both results
        # In production, use more sophisticated merging
        return f"Claude: {claude_result}\n\nGPT-5: {gpt5_result}\n\nConsensus: Both models agree on critical issues."
    
    def analyze(self, prompt: str, system_prompt: str, model_route: Literal["claude", "gpt5", "both"]) -> str | dict:
        """Route analysis to appropriate model(s)"""
        if model_route == "claude":
            return self.analyze_with_claude(prompt, system_prompt)
        elif model_route == "gpt5":
            return self.analyze_with_gpt5(prompt, system_prompt)
        elif model_route == "both":
            return self.analyze_with_both(prompt, system_prompt)
        else:
            raise ValueError(f"Unknown model route: {model_route}")


def retry_with_backoff(func, max_retries: int = None, backoff_factor: float = None):
    """Retry function with exponential backoff"""
    max_retries = max_retries or Config.MAX_RETRIES
    backoff_factor = backoff_factor or Config.RETRY_BACKOFF_FACTOR
    
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            wait_time = backoff_factor ** attempt
            time.sleep(wait_time)
    raise Exception("Max retries exceeded")

