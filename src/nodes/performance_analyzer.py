"""
Performance Analyzer Node
Identifies performance bottlenecks and optimization opportunities
"""

from pathlib import Path
from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisIssue, Severity
from src.utils.models import ModelRouter, retry_with_backoff
import json
import re


def analyze_performance(state: AnalysisState) -> AnalysisState:
    """
    Analyze code for performance issues
    
    Args:
        state: Current analysis state
        
    Returns:
        Updated state with performance_issues populated
    """
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    model_route = state.get("model_route", "gpt5")  # Performance usually needs GPT-5
    language = state.get("language", "python")
    analysis_tasks = state.get("analysis_tasks", [])
    
    # Only analyze if performance is in tasks
    if "performance" not in analysis_tasks:
        return {"performance_issues": []}
    
    # Check for errors first
    if state.get("error"):
        return {"performance_issues": []}
    
    code_content = ""
    if code_path:
        try:
            with open(code_path, 'r', encoding='utf-8', errors='ignore') as f:
                code_content = f.read()
        except Exception:
            return {"performance_issues": []}
    elif repo_path:
        repo = Path(repo_path)
        if not repo.exists():
            return {"performance_issues": []}
        
        code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
        code_files = []
        for ext in code_extensions:
            try:
                code_files.extend(list(repo.rglob(ext))[:15])
            except:
                continue
        
        code_files = code_files[:30]
        
        if not code_files:
            return {"performance_issues": []}
        
        code_content_parts = []
        for f in code_files:
            try:
                with open(f, 'r', encoding='utf-8', errors='ignore') as file:
                    content = file.read()
                    if content.strip():
                        code_content_parts.append(f"# File: {f.relative_to(repo)}\n{content}")
            except Exception:
                continue
        
        code_content = "\n\n".join(code_content_parts)
    
    if not code_content or not code_content.strip():
        return {"performance_issues": []}
    
    system_prompt = """You are a performance expert analyzing code for:
- Algorithmic inefficiencies (O(n²) when O(n) possible)
- Unnecessary loops and iterations
- Memory leaks and excessive allocations
- Database query optimization (N+1 problems)
- Caching opportunities
- I/O bottlenecks
- Synchronous blocking operations
- Resource cleanup issues

Return findings as JSON array with: type, severity, message, location, suggestion."""
    
    prompt = f"""Analyze this {language} code for performance bottlenecks:

```{language}
{code_content[:10000]}
```

Return JSON array of performance issues found."""
    
    router = ModelRouter()
    
    def analyze():
        result = router.analyze(prompt, system_prompt, model_route)
        return _parse_performance_issues(result, code_path or repo_path)
    
    try:
        issues = retry_with_backoff(analyze)
    except Exception as e:
        issues = []
    
    return {
        "performance_issues": issues
    }


def _parse_performance_issues(response: str, file_path: str) -> list[AnalysisIssue]:
    """Parse LLM response into structured performance issues"""
    issues = []
    
    try:
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
            for item in parsed:
                issues.append({
                    "type": "performance",
                    "severity": _map_severity(item.get("severity", "medium")),
                    "message": item.get("message", "Performance issue detected"),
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

