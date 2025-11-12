"""
Data models for analysis results
"""

from typing import TypedDict, List, Optional
from enum import Enum


class Severity(str, Enum):
    """Issue severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AnalysisIssue(TypedDict):
    """Individual analysis issue"""
    type: str  # security, quality, performance, etc.
    severity: Severity
    message: str
    location: str  # file path and line number
    suggestion: Optional[str]
    confidence: float  # 0.0 to 1.0


class AnalysisResult(TypedDict):
    """Complete analysis result"""
    issues: List[AnalysisIssue]
    metrics: dict  # Code quality metrics
    summary: str
    model_used: str
    analysis_time: float
    files_analyzed: int

