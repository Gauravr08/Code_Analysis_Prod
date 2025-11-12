"""
Input Parser Node
Determines if input is a snippet or GitHub URL and validates it
"""

from typing import TypedDict, Literal
import re


class InputState(TypedDict):
    """State passed between LangGraph nodes"""
    input_type: Literal["snippet", "github_url", None]
    raw_input: str
    validated: bool
    error: str | None


def parse_input(state: InputState) -> dict:
    """
    Parse and validate input to determine if it's a snippet or GitHub URL
    
    Args:
        state: Current state with raw_input
        
    Returns:
        Updated state with input_type and validation results (only changed fields)
    """
    raw_input = state.get("raw_input", "").strip()
    
    # GitHub URL pattern
    github_pattern = r'https?://(?:www\.)?github\.com/[\w\-\.]+/[\w\-\.]+'
    
    if re.match(github_pattern, raw_input):
        return {
            "input_type": "github_url",
            "validated": True,
            "error": None
        }
    elif raw_input:
        # Assume it's a code snippet
        return {
            "input_type": "snippet",
            "validated": True,
            "error": None
        }
    else:
        return {
            "input_type": None,
            "validated": False,
            "error": "Empty input provided"
        }

