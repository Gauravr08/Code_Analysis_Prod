"""
Security Analyzer Node
Detects security vulnerabilities using LLM analysis
"""

from typing import TypedDict
from pathlib import Path
from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisIssue, Severity
from src.utils.models import ModelRouter, retry_with_backoff
import json
import re


def analyze_security(state: AnalysisState) -> AnalysisState:
    """
    Analyze code for security vulnerabilities
    
    Args:
        state: Current analysis state
        
    Returns:
        Updated state with security_issues populated
    """
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    model_route = state.get("model_route", "claude")
    language = state.get("language", "python")
    
    # Check for errors first
    if state.get("error"):
        return {"security_issues": []}
    
    # Read code content
    code_content = ""
    files_read = 0
    if code_path:
        try:
            with open(code_path, 'r', encoding='utf-8', errors='ignore') as f:
                code_content = f.read()
            files_read = 1
        except Exception as e:
            return {"security_issues": []}
    elif repo_path:
        # Analyze all code files in repo (support multiple languages)
        repo = Path(repo_path)
        if not repo.exists():
            return {"security_issues": []}
        
        code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
        code_files = []
        for ext in code_extensions:
            try:
                code_files.extend(list(repo.rglob(ext))[:20])  # Limit per extension
            except:
                continue
        
        code_files = code_files[:30]  # Total limit
        files_read = len(code_files)
        
        if not code_files:
            return {"security_issues": []}
        
        code_content_parts = []
        for f in code_files:
            try:
                with open(f, 'r', encoding='utf-8', errors='ignore') as file:
                    content = file.read()
                    if content.strip():  # Only add non-empty files
                        code_content_parts.append(f"# File: {f.relative_to(repo)}\n{content}")
            except Exception:
                continue
        
        code_content = "\n\n".join(code_content_parts)
    
    if not code_content or not code_content.strip():
        return {"security_issues": []}
    
    # Create security analysis prompt
    system_prompt = """You are a security expert analyzing code for vulnerabilities.
Focus on:
- SQL injection
- XSS vulnerabilities
- Authentication/authorization issues
- Hardcoded secrets/API keys
- Insecure random number generation
- Path traversal
- Command injection
- Insecure deserialization
- Missing input validation
- Insecure cryptographic storage

Return findings as JSON array with: type, severity (critical/high/medium/low), message, location (file:line), suggestion."""
    
    prompt = f"""Analyze this {language} code for security vulnerabilities:

```{language}
{code_content[:10000]}  # Limit to 10k chars
```

Return JSON array of vulnerabilities found."""
    
    # Route to appropriate model
    router = ModelRouter()
    
    def analyze():
        if "security" in state.get("analysis_tasks", []):
            # Security always uses both models for consensus if complexity is high
            if model_route == "both":
                result = router.analyze_with_both(prompt, system_prompt)
                # Parse both results
                issues = []
                if isinstance(result, dict):
                    if 'claude' in result:
                        issues.extend(_parse_security_issues(result['claude'], code_path or repo_path))
                    if 'gpt5' in result:
                        issues.extend(_parse_security_issues(result['gpt5'], code_path or repo_path))
                return issues
            else:
                result = router.analyze(prompt, system_prompt, model_route)
                return _parse_security_issues(result, code_path or repo_path)
        return []
    
    try:
        issues = retry_with_backoff(analyze)
    except Exception as e:
        # Fallback: return error issue
        issues = [{
            "type": "security",
            "severity": "high",
            "message": f"Security analysis failed: {str(e)}",
            "location": "unknown",
            "suggestion": "Review code manually",
            "confidence": 0.5
        }]
    
    return {
        "security_issues": issues
    }


def _parse_security_issues(response: str, file_path: str) -> list[AnalysisIssue]:
    """Parse LLM response into structured security issues"""
    issues = []
    
    # Try to extract JSON from response
    try:
        # Look for JSON array in response
        json_match = re.search(r'\[.*\]', response, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
            for item in parsed:
                issues.append({
                    "type": "security",
                    "severity": _map_severity(item.get("severity", "medium")),
                    "message": item.get("message", "Security issue detected"),
                    "location": item.get("location", file_path),
                    "suggestion": item.get("suggestion", ""),
                    "confidence": 0.8
                })
    except:
        # Fallback: parse text response
        lines = response.split('\n')
        current_issue = {}
        for line in lines:
            if 'severity' in line.lower() or 'vulnerability' in line.lower():
                if current_issue:
                    issues.append(_create_issue_from_dict(current_issue, file_path))
                current_issue = {}
            # Simple parsing logic
            if ':' in line:
                key, value = line.split(':', 1)
                current_issue[key.strip().lower()] = value.strip()
        
        if current_issue:
            issues.append(_create_issue_from_dict(current_issue, file_path))
    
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


def _create_issue_from_dict(issue_dict: dict, file_path: str) -> AnalysisIssue:
    """Create issue from parsed dictionary"""
    return {
        "type": "security",
        "severity": _map_severity(issue_dict.get("severity", "medium")),
        "message": issue_dict.get("message", "Security issue detected"),
        "location": issue_dict.get("location", file_path),
        "suggestion": issue_dict.get("suggestion", ""),
        "confidence": 0.7
    }

