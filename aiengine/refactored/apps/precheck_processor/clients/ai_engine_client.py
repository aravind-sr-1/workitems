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
            
            # Use the processed confidence score for decision mapping (not raw prediction array)
            # This ensures temperature-scaled confidence (12%) is used for thresholds
            confidence_score = result.get('confidence', 0.0)
            
            transformed_result = {
                'decision': self._map_confidence_to_decision(confidence_score),
                'confidence': confidence_score,
                'explanation': f"AI prediction based on model v{result.get('model_version', 'unknown')}",
                'risk_level': self._calculate_risk_level(confidence_score),
                'risk_score': 1.0 - confidence_score,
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
        
        metadata = metadata or {}
        
        # Build input_data from metadata
        input_data = {
            'error_code': metadata.get('error_code', ''),
            'severity': metadata.get('severity', ''),
            'ingredient': metadata.get('ingredient', ''),
            'precheck_name': metadata.get('precheck_name', '')
        }
        
        # Build prediction object (required by AI Engine)
        prediction_obj = {
            'decision': metadata.get('prediction', metadata.get('predicted_decision', 'UNKNOWN')),
            'confidence': metadata.get('confidence', 0.0),
            'risk_score': metadata.get('risk_score', 0.0)
        }
        
        # Build ground_truth object (required by AI Engine)
        ground_truth_obj = {
            'decision': actual_decision,
            'provided_by': metadata.get('user', 'human_reviewer')
        }
        
        payload = {
            'task_id': prediction_id,
            'domain': 'precheck_validation',
            'input_data': input_data,
            'prediction': prediction_obj,
            'ground_truth': ground_truth_obj,
            'feedback': {
                'feedback_type': feedback_type,
                'metadata': metadata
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
        
        Recalibrated thresholds (2026-01-29):
        - HIGH confidence (>0.7): AUTO_APPROVE - AI very confident it's safe
        - MEDIUM uncertainty (0.1-0.7): REQUIRE_MANUAL_REVIEW - Delegate to humans
        - LOW confidence (<0.1): AUTO_REJECT - AI very confident it's unsafe
        
        Args:
            prediction: Prediction array from neural network
            
        Returns:
            Decision string (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)
        """
        if not prediction or len(prediction) == 0:
            return 'REQUIRE_MANUAL_REVIEW'
        
        # Get the max value from prediction array
        max_value = max(prediction)
        
        # Recalibrated thresholds - much more conservative
        if max_value > 0.7:  # Was 0.8 - High confidence approval
            return 'AUTO_APPROVE'
        elif max_value < 0.05:  # Was 0.1 - Only reject when EXTREMELY confident it's bad
            return 'AUTO_REJECT'
        else:
            # Uncertainty zone: 0.05 to 0.7 - delegate to human experts
            # Undertrained models (12-15% confidence) will fall here
            return 'REQUIRE_MANUAL_REVIEW'
    
    def _map_confidence_to_decision(self, confidence: float) -> str:
        """
        Map AI confidence score to decision (uses temperature-scaled confidence).
        
        This is the CORRECT method that uses the calibrated confidence score
        from the AI Engine, which includes temperature scaling and confidence floors.
        
        Recalibrated thresholds (2026-01-30):
        - HIGH confidence (>70%): AUTO_APPROVE - AI very confident it's safe
        - MEDIUM uncertainty (5-70%): REQUIRE_MANUAL_REVIEW - Delegate to humans
        - LOW confidence (<5%): AUTO_REJECT - AI very confident it's unsafe
        
        Args:
            confidence: Calibrated confidence score from AI Engine (0.0 to 1.0)
            
        Returns:
            Decision string (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)
        """
        if confidence > 0.7:  # 70%+ confidence
            return 'AUTO_APPROVE'
        elif confidence < 0.05:  # Less than 5% confidence
            return 'AUTO_REJECT'
        else:
            # 5-70% confidence: Uncertainty zone
            # Undertrained models (12%) fall here → REQUIRE_MANUAL_REVIEW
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
