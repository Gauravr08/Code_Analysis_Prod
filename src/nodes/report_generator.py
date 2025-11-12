"""
Report Generator Node
Generates reports in JSON, Markdown, and SARIF formats
"""

from src.graph.state import AnalysisState
from src.models.analysis_result import AnalysisResult, Severity
from src.config import Config
import json
from datetime import datetime


def generate_report(state: AnalysisState) -> AnalysisState:
    """
    Generate reports in multiple formats
    
    Args:
        state: Current state with aggregated results
        
    Returns:
        Updated state with report_json, report_markdown, and report_sarif
    """
    aggregated = state.get("aggregated_result")
    if not aggregated:
        return {}
    
    # Generate JSON report
    report_json = _generate_json_report(aggregated, state)
    
    # Generate Markdown report
    report_markdown = _generate_markdown_report(aggregated, state)
    
    # Generate SARIF report (for security tool integration)
    report_sarif = _generate_sarif_report(aggregated, state)
    
    return {
        "report_json": report_json,
        "report_markdown": report_markdown,
        "report_sarif": report_sarif
    }


def _generate_json_report(result: AnalysisResult, state: AnalysisState) -> dict:
    """Generate JSON format report"""
    return {
        "analysis_id": state.get("analysis_id"),
        "timestamp": datetime.now().isoformat(),
        "summary": result["summary"],
        "metrics": result["metrics"],
        "issues": result["issues"],
        "model_used": result["model_used"],
        "analysis_time": result["analysis_time"],
        "files_analyzed": result["files_analyzed"]
    }


def _generate_markdown_report(result: AnalysisResult, state: AnalysisState) -> str:
    """Generate Markdown format report"""
    metrics = result["metrics"]
    issues = result["issues"]
    
    md = f"""# Code Analysis Report

**Analysis ID**: {state.get('analysis_id', 'N/A')}  
**Timestamp**: {datetime.now().isoformat()}  
**Model Used**: {result['model_used']}  
**Analysis Time**: {result['analysis_time']:.2f} seconds  
**Files Analyzed**: {result['files_analyzed']}

## Summary

{result['summary']}

## Metrics

- **Total Issues**: {metrics['total_issues']}
- **Critical**: {metrics['critical_count']}
- **High**: {metrics['high_count']}
- **Medium**: {metrics['medium_count']}
- **Low**: {metrics['low_count']}
- **Average Confidence**: {metrics['average_confidence']:.2%}

## Issues by Category

"""
    
    for category, count in metrics.get("issues_by_type", {}).items():
        md += f"- **{category.capitalize()}**: {count}\n"
    
    md += "\n## Detailed Issues\n\n"
    
    # Group by severity
    for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
        severity_issues = [i for i in issues if i.get("severity") == severity]
        if severity_issues:
            md += f"### {severity.value.upper()} Severity\n\n"
            for issue in severity_issues:
                md += f"#### {issue.get('type', 'unknown').capitalize()}: {issue.get('message', 'N/A')}\n\n"
                md += f"- **Location**: {issue.get('location', 'unknown')}\n"
                md += f"- **Confidence**: {issue.get('confidence', 0):.2%}\n"
                if issue.get('suggestion'):
                    md += f"- **Suggestion**: {issue.get('suggestion')}\n"
                md += "\n"
    
    return md


def _generate_sarif_report(result: AnalysisResult, state: AnalysisState) -> dict:
    """Generate SARIF format report for security tool integration"""
    issues = result["issues"]
    
    # SARIF format structure
    sarif = {
        "version": "2.1.0",
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "Code Analyzer",
                    "version": "1.0.0",
                    "informationUri": "https://github.com/your-org/code-analyzer"
                }
            },
            "results": []
        }]
    }
    
    # Convert issues to SARIF results
    for issue in issues:
        # Only include security issues in SARIF (standard practice)
        if issue.get("type") == "security":
            sarif_result = {
                "ruleId": f"{issue.get('type', 'unknown')}-{issue.get('severity', 'medium')}",
                "level": _severity_to_sarif_level(issue.get("severity")),
                "message": {
                    "text": issue.get("message", "")
                },
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": issue.get("location", "unknown")
                        }
                    }
                }]
            }
            sarif["runs"][0]["results"].append(sarif_result)
    
    return sarif


def _severity_to_sarif_level(severity: Severity) -> str:
    """Convert severity to SARIF level"""
    mapping = {
        Severity.CRITICAL: "error",
        Severity.HIGH: "error",
        Severity.MEDIUM: "warning",
        Severity.LOW: "note",
        Severity.INFO: "note"
    }
    return mapping.get(severity, "warning")

