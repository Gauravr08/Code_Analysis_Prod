"""
Quality Analyzer Node
Analyzes code quality, maintainability, and best practices
"""

from typing import TypedDict
from pathlib import Path
from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisIssue, Severity
from src.utils.models import ModelRouter, retry_with_backoff
import json
import re


def analyze_quality(state: AnalysisState) -> AnalysisState:
    """
    Analyze code quality and maintainability
    
    Args:
        state: Current analysis state
        
    Returns:
        Updated state with quality_issues populated
    """
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    model_route = state.get("model_route", "claude")
    language = state.get("language", "python")
    
    # Check for errors first
    if state.get("error"):
        return {"quality_issues": []}
    
    # Read code content
    code_content = ""
    if code_path:
        try:
            with open(code_path, 'r', encoding='utf-8', errors='ignore') as f:
                code_content = f.read()
        except Exception:
            return {"quality_issues": []}
    elif repo_path:
        repo = Path(repo_path)
        if not repo.exists():
            return {"quality_issues": []}
        
        code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
        code_files = []
        for ext in code_extensions:
            try:
                code_files.extend(list(repo.rglob(ext))[:15])
            except:
                continue
        
        code_files = code_files[:30]
        
        if not code_files:
            return {"quality_issues": []}
        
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
        return {"quality_issues": []}
    
    system_prompt = """You are a code quality expert analyzing code for:
- Code smells (long methods, large classes, duplicate code)
- Maintainability issues
- Best practice violations
- Code style inconsistencies
- Documentation quality
- Test coverage gaps
- Complexity issues (cyclomatic complexity)

Return findings as JSON array with: type, severity, message, location, suggestion."""
    
    prompt = f"""Analyze this {language} code for quality and maintainability issues:

```{language}
{code_content[:10000]}
```

Return JSON array of quality issues found."""
    
    router = ModelRouter()
    
    def analyze():
        result = router.analyze(prompt, system_prompt, model_route)
        return _parse_quality_issues(result, code_path or repo_path)
    
    try:
        issues = retry_with_backoff(analyze)
    except Exception as e:
        issues = [{
            "type": "quality",
            "severity": "medium",
            "message": f"Quality analysis failed: {str(e)}",
            "location": "unknown",
            "suggestion": "Review code manually",
            "confidence": 0.5
        }]
    
    return {
        "quality_issues": issues
    }


def _parse_quality_issues(response: str, file_path: str) -> list[AnalysisIssue]:
    """Parse LLM response into structured quality issues"""
    issues = []
    
    try:
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
            for item in parsed:
                issues.append({
                    "type": "quality",
                    "severity": _map_severity(item.get("severity", "medium")),
                    "message": item.get("message", "Quality issue detected"),
                    "location": item.get("location", file_path),
                    "suggestion": item.get("suggestion", ""),
                    "confidence": 0.8
                })
    except:
        # Fallback parsing
        lines = response.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['issue', 'problem', 'improve', 'refactor']):
                issues.append({
                    "type": "quality",
                    "severity": Severity.MEDIUM,
                    "message": line.strip(),
                    "location": file_path,
                    "suggestion": "",
                    "confidence": 0.6
                })
    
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

