"""API client for AI Neural Engine service."""

import requests
import logging
from typing import Dict, Any, Optional, List


logger = logging.getLogger(__name__)


class AIEngineClient:
    """Client for interacting with AI Neural Engine API."""
    
    def __init__(self, base_url: str, timeout: int = 30):
        """
        Initialize AI Engine client.
        
        Args:
            base_url: Base URL of the AI engine service
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
    
    def predict(
        self,
        error_code: str,
        severity: str,
        description: str,
        message: str,
        file_path: str,
        precheck_name: str,
        ingredient: str,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Get AI prediction for a precheck failure.
        
        Args:
            error_code: Error code
            severity: Severity level
            description: Error description
            message: Error message
            file_path: File path where error occurred
            precheck_name: Name of the precheck
            ingredient: Ingredient name
            additional_context: Additional context for prediction
            
        Returns:
            Dictionary with prediction results
        """
        endpoint = f"{self.base_url}/api/v1/predict"
        
        # Map to the core API expected format
        payload = {
            'task_id': f"{precheck_name}_{error_code}",
            'domain': 'precheck_validation',
            'task_type': 'classification',
            'input_data': {
                'error_code': error_code,
                'severity': severity,
                'description': description,
                'message': message,
                'file': file_path,
                'precheck_name': precheck_name,
                'ingredient': ingredient,
                'context': additional_context or {}
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Transform core API response to expected format
            # Core API returns: {task_id, prediction, confidence, execution_time, model_version}
            # Expected: {decision, confidence, explanation, risk_level, risk_score, metadata}
            transformed_result = {
                'decision': self._map_prediction_to_decision(result.get('prediction', [])),
                'confidence': result.get('confidence', 0.0),
                'explanation': f"AI prediction based on model v{result.get('model_version', 'unknown')}",
                'risk_level': self._calculate_risk_level(result.get('confidence', 0.0)),
                'risk_score': 1.0 - result.get('confidence', 0.0),
                'metadata': {
                    'task_id': result.get('task_id'),
                    'prediction': result.get('prediction'),
                    'execution_time': result.get('execution_time'),
                    'model_version': result.get('model_version')
                }
            }
            
            logger.info(f"AI prediction received for {precheck_name}: {transformed_result.get('decision')}")
            
            return transformed_result
            
        except requests.exceptions.Timeout:
            logger.error(f"AI prediction request timed out after {self.timeout}s")
            return self._get_fallback_response("Request timeout")
        
        except requests.exceptions.RequestException as e:
            logger.error(f"AI prediction request failed: {e}")
            return self._get_fallback_response(str(e))
        
        except Exception as e:
            logger.error(f"Unexpected error during AI prediction: {e}")
            return self._get_fallback_response(str(e))
    
    def submit_training_feedback(
        self,
        prediction_id: str,
        actual_decision: str,
        feedback_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Submit training feedback to AI engine.
        
        Args:
            prediction_id: ID of the prediction
            actual_decision: Actual decision made by human
            feedback_type: Type of feedback ('accepted', 'rejected', 'modified')
            metadata: Additional metadata
            
        Returns:
            True if feedback submitted successfully
        """
        endpoint = f"{self.base_url}/api/v1/learn"
        
        payload = {
            'task_id': prediction_id,
            'domain': 'precheck_validation',
            'input_data': metadata.get('input_data', {}),
            'prediction': metadata.get('prediction'),
            'ground_truth': actual_decision,
            'feedback': {
                'feedback_type': feedback_type,
                'metadata': metadata or {}
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            logger.info(f"Training feedback submitted for prediction {prediction_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to submit training feedback: {e}")
            return False
    
    def get_model_stats(self) -> Optional[Dict[str, Any]]:
        """
        Get AI model statistics.
        
        Returns:
            Dictionary with model statistics or None
        """
        endpoint = f"{self.base_url}/api/v1/stats"
        
        try:
            response = requests.get(endpoint, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get model stats: {e}")
            return None
    
    def _map_prediction_to_decision(self, prediction: List[float]) -> str:
        """
        Map neural network prediction output to decision.
        
        Args:
            prediction: Prediction array from neural network
            
        Returns:
            Decision string (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)
        """
        if not prediction or len(prediction) == 0:
            return 'REQUIRE_MANUAL_REVIEW'
        
        # Get the max value from prediction array
        max_value = max(prediction)
        
        # Map based on prediction value ranges
        if max_value > 0.8:
            return 'AUTO_APPROVE'
        elif max_value < 0.3:
            return 'AUTO_REJECT'
        else:
            return 'REQUIRE_MANUAL_REVIEW'
    
    def _calculate_risk_level(self, confidence: float) -> str:
        """
        Calculate risk level based on confidence score.
        
        Args:
            confidence: Confidence score (0-1)
            
        Returns:
            Risk level string (LOW, MEDIUM, HIGH)
        """
        if confidence >= 0.8:
            return 'LOW'
        elif confidence >= 0.5:
            return 'MEDIUM'
        else:
            return 'HIGH'
    
    def _get_fallback_response(self, error_message: str) -> Dict[str, Any]:
        """
        Get fallback response when AI prediction fails.
        
        Args:
            error_message: Error message
            
        Returns:
            Fallback prediction response
        """
        return {
            'decision': 'REQUIRE_MANUAL_REVIEW',
            'confidence': 0.0,
            'explanation': f'AI prediction unavailable: {error_message}',
            'risk_level': 'HIGH',
            'risk_score': 1.0,
            'metadata': {
                'error': error_message,
                'fallback': True,
                'reason': 'AI service unavailable'
            }
        }
