"""
Aggregator Node
Combines results from parallel analysis nodes
"""

from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisResult, AnalysisIssue, Severity
from typing import Literal
import time


def aggregate_results(state: AnalysisState) -> AnalysisState:
    """
    Aggregate results from all parallel analysis nodes
    
    Args:
        state: Current state with all analysis results
        
    Returns:
        Updated state with aggregated_result populated
    """
    # Check for errors in state
    error = state.get("error")
    if error:
        # Return error in summary
        return {
            "aggregated_result": {
                "issues": [],
                "metrics": {
                    "total_issues": 0,
                    "critical_count": 0,
                    "high_count": 0,
                    "medium_count": 0,
                    "low_count": 0,
                    "issues_by_type": {},
                    "average_confidence": 0.0
                },
                "summary": f"Analysis failed: {error}",
                "model_used": state.get("model_route", "unknown"),
                "analysis_time": time.time() - state.get("start_time", time.time()),
                "files_analyzed": 0
            },
            "end_time": time.time()
        }
    
    # Collect all issues
    all_issues: list[AnalysisIssue] = []
    
    all_issues.extend(state.get("security_issues", []))
    all_issues.extend(state.get("quality_issues", []))
    all_issues.extend(state.get("performance_issues", []))
    all_issues.extend(state.get("architecture_issues", []))
    all_issues.extend(state.get("dependency_issues", []))
    
    # Calculate metrics
    total_issues = len(all_issues)
    critical_count = sum(1 for i in all_issues if i.get("severity") == Severity.CRITICAL)
    high_count = sum(1 for i in all_issues if i.get("severity") == Severity.HIGH)
    medium_count = sum(1 for i in all_issues if i.get("severity") == Severity.MEDIUM)
    low_count = sum(1 for i in all_issues if i.get("severity") == Severity.LOW)
    
    # Group by type
    issues_by_type = {}
    for issue in all_issues:
        issue_type = issue.get("type", "unknown")
        if issue_type not in issues_by_type:
            issues_by_type[issue_type] = []
        issues_by_type[issue_type].append(issue)
    
    # Calculate average confidence
    avg_confidence = sum(i.get("confidence", 0.5) for i in all_issues) / len(all_issues) if all_issues else 0.0
    
    # Count files analyzed - try multiple methods
    files_analyzed = 0
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    
    # First, try from file_structure
    file_structure = state.get("file_structure", {})
    if isinstance(file_structure, dict):
        files_list = file_structure.get("files", [])
        if isinstance(files_list, list) and len(files_list) > 0:
            files_analyzed = len(files_list)
    
    # If no files found in structure, count from paths
    if files_analyzed == 0:
        if code_path:
            from pathlib import Path
            if Path(code_path).exists():
                files_analyzed = 1
        elif repo_path:
            from pathlib import Path
            repo = Path(repo_path)
            if repo.exists():
                code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
                for ext in code_extensions:
                    try:
                        files_analyzed += len(list(repo.rglob(ext)))
                    except:
                        pass
    
    # Fallback to 1 if still 0 (for snippet analysis)
    if files_analyzed == 0:
        files_analyzed = 1
    
    # Create summary
    start_time = state.get("start_time", time.time())
    end_time = time.time()
    analysis_time = end_time - start_time
    
    summary = f"""Analysis completed in {analysis_time:.2f} seconds.
Analyzed {files_analyzed} file(s).
Found {total_issues} issues:
- {critical_count} critical
- {high_count} high
- {medium_count} medium
- {low_count} low

Issues by category:
- Security: {len(issues_by_type.get('security', []))}
- Quality: {len(issues_by_type.get('quality', []))}
- Performance: {len(issues_by_type.get('performance', []))}
- Architecture: {len(issues_by_type.get('architecture', []))}
- Dependencies: {len(issues_by_type.get('dependency', []))}"""
    
    # Create aggregated result
    aggregated_result: AnalysisResult = {
        "issues": all_issues,
        "metrics": {
            "total_issues": total_issues,
            "critical_count": critical_count,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
            "issues_by_type": {k: len(v) for k, v in issues_by_type.items()},
            "average_confidence": avg_confidence
        },
        "summary": summary,
        "model_used": state.get("model_route", "unknown"),
        "analysis_time": analysis_time,
        "files_analyzed": files_analyzed
    }
    
    return {
        "aggregated_result": aggregated_result,
        "end_time": end_time
    }

