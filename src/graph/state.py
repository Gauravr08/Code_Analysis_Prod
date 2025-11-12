"""
LangGraph State Definition
Strict use of LangGraph TypedDict with annotated reducers for parallel aggregation
"""

from typing import Literal, Annotated
from typing_extensions import TypedDict
from operator import add
from src.models.analysis_result import AnalysisIssue, AnalysisResult


def add_lists(left: list, right: list) -> list:
    """Reducer function to combine lists from parallel nodes"""
    return left + right


class AnalysisState(TypedDict):
    """
    Main state for LangGraph code analysis workflow
    All state management uses LangGraph primitives
    """
    # Input
    raw_input: str
    input_type: Literal["snippet", "github_url", None]
    validated: bool
    error: str | None
    
    # Code Fetching
    code_path: str | None
    cloned_repo_path: str | None
    file_hash: str | None  # For caching
    
    # Complexity & Routing
    complexity_score: float
    model_choice: Literal["auto", "claude", "gpt5", "both"]  # User's model choice
    model_route: Literal["claude", "gpt5", "both"]  # Final routing decision
    analysis_tasks: list[str]
    
    # AST & Indexing
    ast_data: dict | None
    dependency_graph: dict | None
    language: str | None
    file_structure: dict | None
    
    # Parallel Analysis Results (aggregated with reducers)
    security_issues: Annotated[list[AnalysisIssue], add_lists]
    quality_issues: Annotated[list[AnalysisIssue], add_lists]
    performance_issues: Annotated[list[AnalysisIssue], add_lists]
    architecture_issues: Annotated[list[AnalysisIssue], add_lists]
    dependency_issues: Annotated[list[AnalysisIssue], add_lists]
    
    # Aggregation
    aggregated_result: AnalysisResult | None
    
    # Report Generation
    report_json: dict | None
    report_markdown: str | None
    report_sarif: dict | None
    
    # Metadata
    analysis_id: str | None
    start_time: float | None
    end_time: float | None
    model_used: str | None
    files_analyzed: int
    
    # Human-in-the-loop
    human_feedback: str | None
    requires_feedback: bool

