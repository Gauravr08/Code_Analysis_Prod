"""
LangGraph State Graph Builder
Strict implementation using LangGraph framework only
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.prebuilt import ToolNode
from typing import Literal

from src.graph.state import AnalysisState
from src.nodes.input_parser import parse_input
from src.nodes.code_fetcher import fetch_code
from src.nodes.code_indexer import index_code
from src.nodes.router import route_analysis
from src.nodes.security_analyzer import analyze_security
from src.nodes.quality_analyzer import analyze_quality
from src.nodes.performance_analyzer import analyze_performance
from src.nodes.architecture_analyzer import analyze_architecture
from src.nodes.dependency_analyzer import analyze_dependencies
from src.nodes.aggregator import aggregate_results
from src.nodes.report_generator import generate_report
from src.config import Config


def create_analysis_graph() -> StateGraph:
    """
    Create the LangGraph state graph for code analysis
    
    Architecture:
    [Input Parser] → [Code Fetcher] → [Code Indexer] → [Router]
                                                          │
                    ┌─────────────────────────────────────┘
                    │
        ┌───────────┼───────────┐
        │           │           │
    [Security]  [Quality]  [Performance]
        │           │           │
        └───────────┼───────────┘
                    │
            [Aggregator] → [Report Generator]
    
    All orchestration uses LangGraph primitives:
    - StateGraph for workflow definition
    - TypedDict for state management
    - Annotated reducers for parallel aggregation
    - PostgreSQL checkpointing for persistence
    - Built-in parallel execution via fan-out/fan-in
    """
    
    # Create state graph
    workflow = StateGraph(AnalysisState)
    
    # Add nodes (each analysis component as a LangGraph node)
    workflow.add_node("input_parser", parse_input)
    workflow.add_node("code_fetcher", fetch_code)
    workflow.add_node("code_indexer", index_code)
    workflow.add_node("router", route_analysis)
    
    # Parallel analysis nodes (fan-out pattern)
    workflow.add_node("security_analyzer", analyze_security)
    workflow.add_node("quality_analyzer", analyze_quality)
    workflow.add_node("performance_analyzer", analyze_performance)
    workflow.add_node("architecture_analyzer", analyze_architecture)
    workflow.add_node("dependency_analyzer", analyze_dependencies)
    
    # Aggregation and reporting
    workflow.add_node("aggregator", aggregate_results)
    workflow.add_node("report_generator", generate_report)
    
    # Define edges - sequential flow
    workflow.set_entry_point("input_parser")
    workflow.add_edge("input_parser", "code_fetcher")
    workflow.add_edge("code_fetcher", "code_indexer")
    workflow.add_edge("code_indexer", "router")
    
    # Fan-out: Router to parallel analysis nodes
    # LangGraph supports multiple edges - all will execute in parallel
    workflow.add_edge("router", "security_analyzer")
    workflow.add_edge("router", "quality_analyzer")
    workflow.add_edge("router", "performance_analyzer")
    workflow.add_edge("router", "architecture_analyzer")
    workflow.add_edge("router", "dependency_analyzer")
    
    # Fan-in: All analysis nodes to aggregator
    # Aggregator will receive state updates from all parallel nodes
    workflow.add_edge("security_analyzer", "aggregator")
    workflow.add_edge("quality_analyzer", "aggregator")
    workflow.add_edge("performance_analyzer", "aggregator")
    workflow.add_edge("architecture_analyzer", "aggregator")
    workflow.add_edge("dependency_analyzer", "aggregator")
    
    # Final flow
    workflow.add_edge("aggregator", "report_generator")
    workflow.add_edge("report_generator", END)
    
    return workflow


def compile_graph(checkpointer: PostgresSaver | None = None) -> StateGraph:
    """
    Compile the graph with PostgreSQL checkpointing
    
    Args:
        checkpointer: PostgreSQL checkpointer for state persistence
        
    Returns:
        Compiled LangGraph ready for execution
    """
    graph = create_analysis_graph()
    
    # Compile with checkpointing for production-grade state management
    if checkpointer:
        compiled = graph.compile(
            checkpointer=checkpointer,
            interrupt_before=["human_feedback"]  # Human-in-the-loop support
        )
    else:
        # Development mode without checkpointing
        compiled = graph.compile()
    
    return compiled


def get_checkpointer() -> PostgresSaver:
    """
    Create PostgreSQL checkpointer for state persistence
    
    Benefits:
    - Resume interrupted analyses after API failures
    - Pause/resume for human review
    - State inspection for debugging
    - Survives process restarts (critical for cloud)
    """
    return PostgresSaver.from_conn_string(Config.POSTGRES_URL)

