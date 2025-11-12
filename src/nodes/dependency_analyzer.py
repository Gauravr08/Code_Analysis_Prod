"""
Dependency Analyzer Node
Analyzes dependency issues and conflicts
"""

from pathlib import Path
from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisIssue, Severity
from src.utils.models import ModelRouter, retry_with_backoff
import json
import re


def analyze_dependencies(state: AnalysisState) -> AnalysisState:
    """
    Analyze dependency issues
    
    Args:
        state: Current analysis state
        
    Returns:
        Updated state with dependency_issues populated
    """
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    model_route = state.get("model_route", "gpt5")
    dependency_graph = state.get("dependency_graph", {})
    analysis_tasks = state.get("analysis_tasks", [])
    
    # Only analyze if dependencies is in tasks
    if "dependencies" not in analysis_tasks:
        return {"dependency_issues": []}
    
    if not dependency_graph:
        return {"dependency_issues": []}
    
    system_prompt = """You are a dependency management expert analyzing:
- Outdated dependencies
- Security vulnerabilities in dependencies
- Dependency conflicts
- Missing dependencies
- Circular dependencies
- Unused dependencies
- Version compatibility issues

Return findings as JSON array with: type, severity, message, location, suggestion."""
    
    prompt = f"""Analyze these dependencies for issues:

```json
{json.dumps(dependency_graph, indent=2)}
```

Return JSON array of dependency issues found."""
    
    router = ModelRouter()
    
    def analyze():
        result = router.analyze(prompt, system_prompt, model_route)
        return _parse_dependency_issues(result, code_path or repo_path)
    
    try:
        issues = retry_with_backoff(analyze)
    except Exception as e:
        issues = []
    
    return {
        "dependency_issues": issues
    }


def _parse_dependency_issues(response: str, file_path: str) -> list[AnalysisIssue]:
    """Parse LLM response into structured dependency issues"""
    issues = []
    
    try:
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
            for item in parsed:
                issues.append({
                    "type": "dependency",
                    "severity": _map_severity(item.get("severity", "medium")),
                    "message": item.get("message", "Dependency issue detected"),
                    "location": item.get("location", file_path),
                    "suggestion": item.get("suggestion", ""),
                    "confidence": 0.8
                })
    except:
        pass
    
    return issues


def _map_severity(severity_str: str) -> Severity:
    """Map string severity to enum"""
    severity_lower = severity_str.lower()
    if 'critical' in severity_lower:
        return Severity.CRITICAL
    elif 'high' in severity_lower:
        return Severity.HIGH
    elif 'medium' in severity_lower:
        return Severity.MEDIUM
    elif 'low' in severity_lower:
        return Severity.LOW
    else:
        return Severity.INFO

