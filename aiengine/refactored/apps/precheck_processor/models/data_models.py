"""Data models for MongoDB collections."""

from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict


@dataclass
class ProcessedEvent:
    """Model for processed precheck events."""
    event_guid: str
    task_guid: str
    ingredient: str
    version: str
    precheck_name: str
    result: str
    severity: str
    error_codes: List[Dict[str, Any]]
    message: str
    processed_at: datetime
    prediction_id: Optional[str] = None
    ai_decision: Optional[str] = None
    org_decision: Optional[Dict[str, Any]] = None
    final_decision: Optional[str] = None
    confidence: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB."""
        data = asdict(self)
        data['processed_at'] = self.processed_at.isoformat()
        return data


@dataclass
class Prediction:
    """Model for AI predictions."""
    prediction_id: str
    event_guid: str
    precheck_name: str
    ingredient: str
    error_code: str
    severity: str
    decision: str
    confidence: float
    explanation: str
    risk_level: str
    risk_score: float
    metadata: Dict[str, Any]
    created_at: datetime
    org_decision: Optional[Dict[str, Any]] = None
    human_feedback: Optional[Dict[str, Any]] = None
    feedback_submitted: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data


@dataclass
class Statistics:
    """Model for statistics tracking."""
    period_start: datetime
    period_end: datetime
    total_events_processed: int = 0
    total_failures_analyzed: int = 0
    predictions_requested: int = 0
    predictions_succeeded: int = 0
    predictions_failed: int = 0
    predictions_accepted: int = 0
    predictions_rejected: int = 0
    predictions_modified: int = 0
    training_feedbacks_submitted: int = 0
    org_decisions_applied: int = 0
    manual_reviews_required: int = 0
    avg_confidence: float = 0.0
    success_rate: float = 0.0
    by_ingredient: Dict[str, int] = field(default_factory=dict)
    by_precheck: Dict[str, int] = field(default_factory=dict)
    by_severity: Dict[str, int] = field(default_factory=dict)
    by_decision: Dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB."""
        data = asdict(self)
        data['period_start'] = self.period_start.isoformat()
        data['period_end'] = self.period_end.isoformat()
        return data


@dataclass
class TrainingFeedback:
    """Model for training feedback."""
    feedback_id: str
    prediction_id: str
    event_guid: str
    precheck_name: str
    ingredient: str
    predicted_decision: str
    actual_decision: str
    feedback_type: str  # 'accepted', 'rejected', 'modified'
    confidence: float
    user: Optional[str] = None
    notes: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    submitted_to_ai: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data
