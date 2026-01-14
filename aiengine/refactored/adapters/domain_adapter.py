"""
Domain Adapter
Handles domain-specific analysis and adaptation
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class DomainAdapter:
    """
    Domain adapter for pre/post processing and domain-specific logic
    """
    
    # Domain configurations
    DOMAIN_CONFIGS = {
        'precheck_validation': {
            'description': 'Precheck validation and compliance analysis',
            'feature_weights': {
                'test_coverage': 1.0,
                'failed_tests': 0.9,
                'security_issues': 0.95,
                'build_quality': 0.8
            },
            'confidence_threshold': 0.7,
            'output_mapping': {
                0: 'APPROVE',
                1: 'APPROVE_WITH_CONDITIONS',
                2: 'REQUIRE_MANUAL_REVIEW',
                3: 'REJECT',
                4: 'ESCALATE'
            }
        },
        'infrastructure': {
            'description': 'Infrastructure monitoring and optimization',
            'feature_weights': {
                'cpu': 1.0,
                'memory': 0.9,
                'network': 0.8,
                'disk': 0.7
            },
            'confidence_threshold': 0.8,
            'output_mapping': {
                0: 'scale_up',
                1: 'scale_down',
                2: 'optimize',
                3: 'maintain',
                4: 'alert'
            }
        },
        'finance': {
            'description': 'Financial analysis and prediction',
            'feature_weights': {
                'price': 1.0,
                'risk': 0.9,
                'volume': 0.8,
                'volatility': 0.85
            },
            'confidence_threshold': 0.75
        },
        'healthcare': {
            'description': 'Healthcare analysis and decision support',
            'feature_weights': {
                'temperature': 0.9,
                'heart_rate': 0.85,
                'blood_pressure': 0.9,
                'symptoms': 1.0
            },
            'confidence_threshold': 0.85,
            'output_mapping': {
                0: 'normal',
                1: 'mild_concern',
                2: 'moderate_concern',
                3: 'severe_concern',
                4: 'critical'
            }
        },
        'natural_language': {
            'description': 'Natural language processing',
            'feature_weights': {
                'word_frequency': 0.8,
                'sentiment_words': 1.0,
                'context': 0.9
            },
            'confidence_threshold': 0.7
        }
    }
    
    def __init__(self):
        logger.info("DomainAdapter initialized")
    
    def get_domain_config(self, domain: str) -> Dict[str, Any]:
        """Get configuration for a domain"""
        return self.DOMAIN_CONFIGS.get(domain, {
            'description': f'Generic {domain} domain',
            'feature_weights': {},
            'confidence_threshold': 0.6
        })
    
    def preprocess(self, domain: str, input_data: Any) -> Any:
        """
        Preprocess input data based on domain
        
        Args:
            domain: Domain name
            input_data: Raw input data
            
        Returns:
            Preprocessed data
        """
        try:
            if domain == 'precheck_validation':
                return self._preprocess_precheck(input_data)
            elif domain == 'infrastructure':
                return self._preprocess_infrastructure(input_data)
            elif domain == 'finance':
                return self._preprocess_finance(input_data)
            elif domain == 'healthcare':
                return self._preprocess_healthcare(input_data)
            elif domain == 'natural_language':
                return self._preprocess_nlp(input_data)
            else:
                return self._preprocess_generic(input_data)
                
        except Exception as e:
            logger.error(f"Preprocessing failed for {domain}: {e}")
            return input_data
    
    def postprocess(self, domain: str, prediction: Any, input_data: Any = None) -> Dict[str, Any]:
        """
        Postprocess prediction based on domain
        
        Args:
            domain: Domain name
            prediction: Raw prediction from neural network
            input_data: Original input data (optional)
            
        Returns:
            Formatted output
        """
        try:
            config = self.get_domain_config(domain)
            
            # Extract predicted class if available
            if isinstance(prediction, list):
                import numpy as np
                probabilities = np.array(prediction)
                predicted_class = int(np.argmax(probabilities))
            else:
                predicted_class = 0
                probabilities = [1.0]
            
            # Map to domain-specific output
            output_mapping = config.get('output_mapping', {})
            if output_mapping:
                decision = output_mapping.get(predicted_class, f"class_{predicted_class}")
                return {
                    'decision': decision,
                    'predicted_class': predicted_class,
                    'probabilities': probabilities.tolist() if hasattr(probabilities, 'tolist') else probabilities
                }
            else:
                return {
                    'prediction': prediction,
                    'predicted_class': predicted_class
                }
                
        except Exception as e:
            logger.error(f"Postprocessing failed for {domain}: {e}")
            return {'prediction': prediction}
    
    def _preprocess_precheck(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Preprocess precheck data"""
        # Extract and normalize test metrics
        return {
            'test_coverage': float(input_data.get('test_coverage', 0.0)),
            'failed_tests': int(input_data.get('failed_tests', 0)),
            'security_issues': int(input_data.get('security_issues', 0)),
            'build_quality': float(input_data.get('build_quality', 0.5))
        }
    
    def _preprocess_infrastructure(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Preprocess infrastructure data"""
        # Normalize metrics
        return {
            'cpu_usage': float(input_data.get('cpu_usage', 0.0)),
            'memory_usage': float(input_data.get('memory_usage', 0.0)),
            'network_latency': float(input_data.get('network_latency', 0.0)),
            'disk_usage': float(input_data.get('disk_usage', 0.0))
        }
    
    def _preprocess_finance(self, input_data: Any) -> Any:
        """Preprocess finance data"""
        # Normalize financial data
        if isinstance(input_data, list):
            # Time series data
            import numpy as np
            data = np.array(input_data)
            if len(data) > 1:
                # Calculate returns
                returns = [(data[i] - data[i-1]) / data[i-1] for i in range(1, len(data))]
                return {'price_data': data.tolist(), 'returns': returns}
        return input_data
    
    def _preprocess_healthcare(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Preprocess healthcare data"""
        # Extract vital signs
        return {
            'temperature': float(input_data.get('temperature', 98.6)),
            'heart_rate': float(input_data.get('heart_rate', 70)),
            'blood_pressure_systolic': float(input_data.get('blood_pressure_systolic', 120)),
            'blood_pressure_diastolic': float(input_data.get('blood_pressure_diastolic', 80))
        }
    
    def _preprocess_nlp(self, input_data: Any) -> Any:
        """Preprocess NLP data"""
        if isinstance(input_data, str):
            # Basic text preprocessing
            text = input_data.lower().strip()
            return {'text': text, 'word_count': len(text.split())}
        return input_data
    
    def _preprocess_generic(self, input_data: Any) -> Any:
        """Generic preprocessing"""
        return input_data
    
    def apply_feature_weights(self, domain: str, features: Dict[str, float]) -> Dict[str, float]:
        """Apply domain-specific feature weights"""
        config = self.get_domain_config(domain)
        feature_weights = config.get('feature_weights', {})
        
        weighted_features = {}
        for feature, value in features.items():
            weight = feature_weights.get(feature, 1.0)
            weighted_features[feature] = value * weight
        
        return weighted_features
