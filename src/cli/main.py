"""
CLI Tool for Code Analyzer
"""

import argparse
import sys
import json
from pathlib import Path
import time
import os

# Load environment variables from .env file
from dotenv import load_dotenv
project_root = Path(__file__).parent.parent.parent
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    # Try loading from current directory
    load_dotenv()

from src.graph.builder import compile_graph
from src.graph.state import AnalysisState
from src.config import Config


def analyze_snippet(code: str, output_format: str = "json", model_choice: str = "auto"):
    """Analyze a code snippet"""
    initial_state: AnalysisState = {
        "raw_input": code,
        "input_type": "snippet",
        "validated": True,
        "error": None,
        "code_path": None,
        "cloned_repo_path": None,
        "file_hash": None,
        "complexity_score": 0.0,
        "model_choice": model_choice,
        "model_route": "claude",
        "analysis_tasks": [],
        "ast_data": None,
        "dependency_graph": None,
        "language": None,
        "file_structure": None,
        "security_issues": [],
        "quality_issues": [],
        "performance_issues": [],
        "architecture_issues": [],
        "dependency_issues": [],
        "aggregated_result": None,
        "report_json": None,
        "report_markdown": None,
        "report_sarif": None,
        "analysis_id": None,
        "start_time": time.time(),
        "end_time": None,
        "model_used": None,
        "files_analyzed": 0,
        "human_feedback": None,
        "requires_feedback": False
    }
    
    graph = compile_graph(None)  # No checkpointing for CLI
    config = {"configurable": {"thread_id": "cli"}}
    
    print("Starting analysis...", file=sys.stderr)
    final_state = None
    for state in graph.stream(initial_state, config):
        final_state = state
    
    if final_state:
        final_node_state = list(final_state.values())[0] if final_state else {}
        
        if output_format == "json":
            print(json.dumps(final_node_state.get("report_json", {}), indent=2))
        elif output_format == "markdown":
            print(final_node_state.get("report_markdown", ""))
        elif output_format == "sarif":
            print(json.dumps(final_node_state.get("report_sarif", {}), indent=2))
    else:
        print("Analysis failed", file=sys.stderr)
        sys.exit(1)


def analyze_file(file_path: str, output_format: str = "json", model_choice: str = "auto"):
    """Analyze a file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        code = f.read()
    analyze_snippet(code, output_format, model_choice)


def analyze_github(github_url: str, output_format: str = "json", model_choice: str = "auto"):
    """Analyze a GitHub repository"""
    initial_state: AnalysisState = {
        "raw_input": github_url,
        "input_type": "github_url",
        "validated": True,
        "error": None,
        "code_path": None,
        "cloned_repo_path": None,
        "file_hash": None,
        "complexity_score": 0.0,
        "model_choice": model_choice,
        "model_route": "claude",
        "analysis_tasks": [],
        "ast_data": None,
        "dependency_graph": None,
        "language": None,
        "file_structure": None,
        "security_issues": [],
        "quality_issues": [],
        "performance_issues": [],
        "architecture_issues": [],
        "dependency_issues": [],
        "aggregated_result": None,
        "report_json": None,
        "report_markdown": None,
        "report_sarif": None,
        "analysis_id": None,
        "start_time": time.time(),
        "end_time": None,
        "model_used": None,
        "files_analyzed": 0,
        "human_feedback": None,
        "requires_feedback": False
    }
    
    graph = compile_graph(None)
    config = {"configurable": {"thread_id": "cli"}}
    
    print(f"Analyzing GitHub repository: {github_url}...", file=sys.stderr)
    final_state = None
    for state in graph.stream(initial_state, config):
        final_state = state
    
    if final_state:
        final_node_state = list(final_state.values())[0] if final_state else {}
        
        if output_format == "json":
            print(json.dumps(final_node_state.get("report_json", {}), indent=2))
        elif output_format == "markdown":
            print(final_node_state.get("report_markdown", ""))
        elif output_format == "sarif":
            print(json.dumps(final_node_state.get("report_sarif", {}), indent=2))
    else:
        print("Analysis failed", file=sys.stderr)
        sys.exit(1)


def main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(description="Code Analyzer CLI")
    parser.add_argument("--snippet", type=str, help="Code snippet to analyze")
    parser.add_argument("--file", type=str, help="File path to analyze")
    parser.add_argument("--github", type=str, help="GitHub URL to analyze")
    parser.add_argument("--format", choices=["json", "markdown", "sarif"], default="json", help="Output format")
    parser.add_argument("--model", choices=["auto", "claude", "gpt5", "both"], default="auto", help="AI model to use (default: auto)")
    
    args = parser.parse_args()
    
    # Validate config
    missing = Config.validate()
    if missing:
        print(f"Error: Missing required configuration: {', '.join(missing)}", file=sys.stderr)
        print("Please set environment variables or create a .env file", file=sys.stderr)
        sys.exit(1)
    
    if args.snippet:
        analyze_snippet(args.snippet, args.format, args.model)
    elif args.file:
        analyze_file(args.file, args.format, args.model)
    elif args.github:
        analyze_github(args.github, args.format, args.model)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

