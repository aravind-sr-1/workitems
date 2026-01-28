"""Statistics tracking service."""

import logging
from typing import Dict, Any
from datetime import datetime, timedelta
from threading import Lock
from collections import defaultdict


logger = logging.getLogger(__name__)


class StatisticsTracker:
    """
    Service for tracking and aggregating prediction statistics.
    """
    
    def __init__(self, aggregation_interval_seconds: int = 60):
        """
        Initialize statistics tracker.
        
        Args:
            aggregation_interval_seconds: Interval for aggregating statistics
        """
        self.aggregation_interval = aggregation_interval_seconds
        self.lock = Lock()
        self.current_period_start = datetime.utcnow()
        
        # Counters
        self.total_events_processed = 0
        self.total_failures_analyzed = 0
        self.predictions_requested = 0
        self.predictions_succeeded = 0
        self.predictions_failed = 0
        self.predictions_accepted = 0
        self.predictions_rejected = 0
        self.predictions_modified = 0
        self.training_feedbacks_submitted = 0
        self.org_decisions_applied = 0
        self.manual_reviews_required = 0
        
        # Confidence tracking
        self.confidence_sum = 0.0
        self.confidence_count = 0
        
        # Breakdown counters
        self.by_ingredient = defaultdict(int)
        self.by_precheck = defaultdict(int)
        self.by_severity = defaultdict(int)
        self.by_decision = defaultdict(int)
    
    def record_event_processed(self, ingredient: str):
        """Record that an event was processed."""
        with self.lock:
            self.total_events_processed += 1
            self.by_ingredient[ingredient] += 1
    
    def record_failure_analyzed(self, precheck_name: str, severity: str):
        """Record that a failure was analyzed."""
        with self.lock:
            self.total_failures_analyzed += 1
            self.by_precheck[precheck_name] += 1
            self.by_severity[severity] += 1
    
    def record_prediction_requested(self):
        """Record that a prediction was requested."""
        with self.lock:
            self.predictions_requested += 1
    
    def record_prediction_succeeded(self, decision: str, confidence: float):
        """Record a successful prediction."""
        with self.lock:
            self.predictions_succeeded += 1
            self.by_decision[decision] += 1
            self.confidence_sum += confidence
            self.confidence_count += 1
    
    def record_prediction_failed(self):
        """Record a failed prediction."""
        with self.lock:
            self.predictions_failed += 1
    
    def record_prediction_accepted(self):
        """Record that a prediction was accepted."""
        with self.lock:
            self.predictions_accepted += 1
    
    def record_prediction_rejected(self):
        """Record that a prediction was rejected."""
        with self.lock:
            self.predictions_rejected += 1
    
    def record_prediction_modified(self):
        """Record that a prediction was modified."""
        with self.lock:
            self.predictions_modified += 1
    
    def record_training_feedback_submitted(self):
        """Record that training feedback was submitted."""
        with self.lock:
            self.training_feedbacks_submitted += 1
    
    def record_org_decision_applied(self):
        """Record that an org decision was applied."""
        with self.lock:
            self.org_decisions_applied += 1
    
    def record_manual_review_required(self):
        """Record that manual review was required."""
        with self.lock:
            self.manual_reviews_required += 1
    
    def get_current_statistics(self) -> Dict[str, Any]:
        """
        Get current statistics.
        
        Returns:
            Dictionary with current statistics
        """
        with self.lock:
            avg_confidence = (
                self.confidence_sum / self.confidence_count
                if self.confidence_count > 0
                else 0.0
            )
            
            success_rate = (
                self.predictions_accepted / self.predictions_succeeded
                if self.predictions_succeeded > 0
                else 0.0
            )
            
            return {
                'period_start': self.current_period_start,
                'period_end': datetime.utcnow(),
                'total_events_processed': self.total_events_processed,
                'total_failures_analyzed': self.total_failures_analyzed,
                'predictions_requested': self.predictions_requested,
                'predictions_succeeded': self.predictions_succeeded,
                'predictions_failed': self.predictions_failed,
                'predictions_accepted': self.predictions_accepted,
                'predictions_rejected': self.predictions_rejected,
                'predictions_modified': self.predictions_modified,
                'training_feedbacks_submitted': self.training_feedbacks_submitted,
                'org_decisions_applied': self.org_decisions_applied,
                'manual_reviews_required': self.manual_reviews_required,
                'avg_confidence': avg_confidence,
                'success_rate': success_rate,
                'by_ingredient': dict(self.by_ingredient),
                'by_precheck': dict(self.by_precheck),
                'by_severity': dict(self.by_severity),
                'by_decision': dict(self.by_decision)
            }
    
    def reset_statistics(self):
        """Reset all statistics counters."""
        with self.lock:
            self.current_period_start = datetime.utcnow()
            self.total_events_processed = 0
            self.total_failures_analyzed = 0
            self.predictions_requested = 0
            self.predictions_succeeded = 0
            self.predictions_failed = 0
            self.predictions_accepted = 0
            self.predictions_rejected = 0
            self.predictions_modified = 0
            self.training_feedbacks_submitted = 0
            self.org_decisions_applied = 0
            self.manual_reviews_required = 0
            self.confidence_sum = 0.0
            self.confidence_count = 0
            self.by_ingredient.clear()
            self.by_precheck.clear()
            self.by_severity.clear()
            self.by_decision.clear()
    
    def should_aggregate(self) -> bool:
        """
        Check if it's time to aggregate statistics.
        
        Returns:
            True if aggregation interval has passed
        """
        elapsed = (datetime.utcnow() - self.current_period_start).total_seconds()
        return elapsed >= self.aggregation_interval
    
    def get_and_reset_statistics(self) -> Dict[str, Any]:
        """
        Get current statistics and reset counters.
        
        Returns:
            Dictionary with current statistics
        """
        stats = self.get_current_statistics()
        self.reset_statistics()
        return stats
    
    def get_summary_report(self) -> str:
        """
        Get a human-readable summary report.
        
        Returns:
            Summary report string
        """
        stats = self.get_current_statistics()
        
        report = f"""
Statistics Summary
==================
Period: {stats['period_start'].strftime('%Y-%m-%d %H:%M:%S')} to {stats['period_end'].strftime('%Y-%m-%d %H:%M:%S')}

Events Processed: {stats['total_events_processed']}
Failures Analyzed: {stats['total_failures_analyzed']}

Predictions:
  - Requested: {stats['predictions_requested']}
  - Succeeded: {stats['predictions_succeeded']}
  - Failed: {stats['predictions_failed']}
  - Accepted: {stats['predictions_accepted']}
  - Rejected: {stats['predictions_rejected']}
  - Modified: {stats['predictions_modified']}

Average Confidence: {stats['avg_confidence']:.2%}
Success Rate: {stats['success_rate']:.2%}

Training Feedbacks Submitted: {stats['training_feedbacks_submitted']}
Org Decisions Applied: {stats['org_decisions_applied']}
Manual Reviews Required: {stats['manual_reviews_required']}

Breakdown by Ingredient:
{self._format_breakdown(stats['by_ingredient'])}

Breakdown by Precheck:
{self._format_breakdown(stats['by_precheck'])}

Breakdown by Severity:
{self._format_breakdown(stats['by_severity'])}

Breakdown by Decision:
{self._format_breakdown(stats['by_decision'])}
"""
        return report
    
    def _format_breakdown(self, breakdown: Dict[str, int]) -> str:
        """Format breakdown dictionary for display."""
        if not breakdown:
            return "  None"
        
        lines = []
        for key, value in sorted(breakdown.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  - {key}: {value}")
        
        return "\n".join(lines)
