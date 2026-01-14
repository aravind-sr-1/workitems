"""
Shared types and data models for all services
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import time


class DomainType(Enum):
    """Core domain types"""
    PRECHECK_VALIDATION = "precheck_validation"
    INFRASTRUCTURE = "infrastructure"
    FINANCE = "finance"
    HEALTHCARE = "healthcare"
    NATURAL_LANGUAGE = "natural_language"
    UNKNOWN = "unknown"
    GENERIC = "generic"


class TaskType(Enum):
    """Core task types"""
    # Prediction Tasks
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    TIME_SERIES_FORECASTING = "time_series_forecasting"
    ANOMALY_DETECTION = "anomaly_detection"
    
    # Precheck-specific tasks
    WAIVER_DECISION = "waiver_decision"
    EXCEPTION_ROUTING = "exception_routing"
    COMPLIANCE_VALIDATION = "compliance_validation"
    RISK_ASSESSMENT = "risk_assessment"
    APPROVAL_PREDICTION = "approval_prediction"
    PRECHECK_ANALYSIS = "precheck_analysis"
    
    # Generation Tasks
    TEXT_GENERATION = "text_generation"
    
    # Analysis Tasks
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    PATTERN_RECOGNITION = "pattern_recognition"
    
    # Decision Making
    DECISION_SUPPORT = "decision_support"


@dataclass
class PredictionRequest:
    """Request for neural network prediction"""
    task_id: str
    domain: DomainType
    task_type: TaskType
    input_data: Any
    metadata: Dict[str, Any] = field(default_factory=dict)
    user_id: str = "system"
    timestamp: float = field(default_factory=time.time)


@dataclass
class PredictionResponse:
    """Response from neural network prediction"""
    task_id: str
    prediction: Any
    confidence: float
    execution_time: float
    model_version: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LearningData:
    """Data for learning/training"""
    task_id: str
    domain: DomainType
    input_data: Any
    ground_truth: Optional[Any] = None
    feedback: Optional[Dict[str, Any]] = None
    timestamp: float = field(default_factory=time.time)


@dataclass
class MonitoringEvent:
    """Event for monitoring"""
    service_name: str
    event_type: str
    severity: str  # INFO, WARNING, ERROR, CRITICAL
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class HealthStatus:
    """Health status of a service"""
    service_name: str
    status: str  # healthy, degraded, unhealthy
    uptime: float
    total_requests: int
    successful_requests: int
    average_response_time: float
    last_error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
