"""API client for Monitoring service."""

import requests
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime


logger = logging.getLogger(__name__)


class MonitoringClient:
    """Client for interacting with Monitoring service API."""
    
    def __init__(self, base_url: str, timeout: int = 10):
        """
        Initialize Monitoring client.
        
        Args:
            base_url: Base URL of the monitoring service
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
    
    def send_alert(
        self,
        alert_type: str,
        severity: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Send an alert to the monitoring service.
        
        Args:
            alert_type: Type of alert (e.g., 'prediction_failure', 'ai_unavailable')
            severity: Alert severity ('INFO', 'WARNING', 'ERROR', 'CRITICAL')
            message: Alert message
            details: Additional details
            
        Returns:
            True if alert sent successfully
        """
        endpoint = f"{self.base_url}/api/v1/metrics/record"
        
        payload = {
            'service': 'precheck-processor',
            'metric_type': 'error',
            'value': 1,
            'metadata': {
                'alert_type': alert_type,
                'severity': severity,
                'message': message,
                'details': details or {},
                'timestamp': datetime.utcnow().isoformat()
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            logger.debug(f"Alert sent: {alert_type} - {severity}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
            return False
    
    def send_metrics(self, metrics: Dict[str, Any]) -> bool:
        """
        Send metrics to the monitoring service.
        
        Args:
            metrics: Dictionary of metrics
            
        Returns:
            True if metrics sent successfully
        """
        endpoint = f"{self.base_url}/api/v1/metrics/record"
        
        payload = {
            'service': 'precheck-processor',
            'metric_type': 'request',
            'value': 1,
            'metadata': {
                'metrics': metrics,
                'timestamp': datetime.utcnow().isoformat()
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            logger.debug(f"Metrics sent: {len(metrics)} items")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send metrics: {e}")
            return False
    
    def send_event(
        self,
        event_type: str,
        event_data: Dict[str, Any]
    ) -> bool:
        """
        Send an event to the monitoring service.
        
        Args:
            event_type: Type of event
            event_data: Event data
            
        Returns:
            True if event sent successfully
        """
        endpoint = f"{self.base_url}/api/v1/metrics/record"
        
        payload = {
            'service': 'precheck-processor',
            'metric_type': 'prediction',
            'value': event_data.get('confidence', 0),
            'metadata': {
                'event_type': event_type,
                'event_data': event_data,
                'timestamp': datetime.utcnow().isoformat()
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            logger.debug(f"Event sent: {event_type}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send event: {e}")
            return False
    
    def notify_prediction_result(
        self,
        event_guid: str,
        precheck_name: str,
        ingredient: str,
        ai_decision: str,
        confidence: float,
        org_decision: Optional[Dict[str, Any]] = None,
        human_decision: Optional[str] = None
    ) -> bool:
        """
        Notify monitoring service about a prediction result.
        
        Args:
            event_guid: Event GUID
            precheck_name: Precheck name
            ingredient: Ingredient name
            ai_decision: AI decision
            confidence: Confidence score
            org_decision: Organizational decision (if any)
            human_decision: Human decision (if any)
            
        Returns:
            True if notification sent successfully
        """
        event_data = {
            'event_guid': event_guid,
            'precheck_name': precheck_name,
            'ingredient': ingredient,
            'ai_decision': ai_decision,
            'confidence': confidence
        }
        
        if org_decision:
            event_data['org_decision'] = org_decision
            event_data['has_org_override'] = True
        
        if human_decision:
            event_data['human_decision'] = human_decision
            event_data['decision_match'] = (ai_decision == human_decision)
        
        return self.send_event('prediction_result', event_data)
    
    def notify_failure(
        self,
        failure_type: str,
        error_message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Notify monitoring service about a failure.
        
        Args:
            failure_type: Type of failure
            error_message: Error message
            context: Additional context
            
        Returns:
            True if notification sent successfully
        """
        return self.send_alert(
            alert_type=failure_type,
            severity='ERROR',
            message=error_message,
            details=context
        )
