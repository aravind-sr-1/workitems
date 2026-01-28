"""
Precheck Service
Independent service for precheck validation
"""

from flask import Flask, request, jsonify
import logging
import sys
import os
import requests
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent / '.env')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from adapters.domain_adapter import DomainAdapter
from adapters.authentication import AuthManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize components
domain_adapter = DomainAdapter()
auth_manager = AuthManager()

# Configuration
CORE_API_URL = os.getenv('CORE_API_URL', 'http://localhost:8001')

logger.info("Precheck Service initialized")


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'precheck-service',
        'version': '1.0.0'
    })


@app.route('/api/v1/precheck/validate', methods=['POST'])
def validate():
    """
    Validate precheck data
    
    Request body:
    {
        "task_id": "task_123",
        "test_coverage": 0.85,
        "failed_tests": 2,
        "security_issues": 0,
        "build_quality": 0.9
    }
    """
    try:
        data = request.get_json()
        task_id = data.get('task_id', 'unknown')
        
        # Preprocess data using domain adapter
        preprocessed = domain_adapter.preprocess('precheck_validation', data)
        
        # Call core API for prediction
        response = requests.post(
            f"{CORE_API_URL}/api/v1/predict",
            json={
                'task_id': task_id,
                'domain': 'precheck_validation',
                'task_type': 'classification',
                'input_data': preprocessed
            }
        )
        
        if response.status_code != 200:
            return jsonify({'error': 'Core API call failed'}), 500
        
        prediction_result = response.json()
        
        # Postprocess using domain adapter
        formatted_result = domain_adapter.postprocess(
            'precheck_validation',
            prediction_result['prediction'],
            preprocessed
        )
        
        # Determine action based on decision
        decision = formatted_result.get('decision', 'REQUIRE_MANUAL_REVIEW')
        
        result = {
            'task_id': task_id,
            'decision': decision,
            'confidence': prediction_result['confidence'],
            'details': formatted_result,
            'recommendations': self._generate_recommendations(decision, preprocessed)
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        return jsonify({'error': str(e)}), 500


def _generate_recommendations(decision: str, data: Dict[str, Any]) -> list:
    """Generate recommendations based on decision"""
    recommendations = []
    
    if decision == 'APPROVE':
        recommendations.append("All checks passed. Ready to proceed.")
    elif decision == 'APPROVE_WITH_CONDITIONS':
        if data.get('test_coverage', 1.0) < 0.8:
            recommendations.append("Increase test coverage to at least 80%")
        if data.get('security_issues', 0) > 0:
            recommendations.append("Address security issues before deployment")
    elif decision == 'REQUIRE_MANUAL_REVIEW':
        recommendations.append("Manual review required due to borderline metrics")
        if data.get('failed_tests', 0) > 5:
            recommendations.append("High number of test failures detected")
    elif decision == 'REJECT':
        recommendations.append("Multiple critical issues detected")
        if data.get('test_coverage', 1.0) < 0.5:
            recommendations.append("Test coverage critically low")
        if data.get('security_issues', 0) > 5:
            recommendations.append("Multiple security issues must be resolved")
    elif decision == 'ESCALATE':
        recommendations.append("Critical issues require immediate attention")
    
    return recommendations


@app.route('/api/v1/precheck/learn', methods=['POST'])
def learn():
    """
    Submit learning data for precheck validation
    
    Request body:
    {
        "task_id": "task_123",
        "input_data": {...},
        "prediction": {...},
        "actual_outcome": "APPROVE",
        "feedback": {...}
    }
    """
    try:
        data = request.get_json()
        
        # Call core API for learning
        response = requests.post(
            f"{CORE_API_URL}/api/v1/learn",
            json={
                'task_id': data.get('task_id'),
                'domain': 'precheck_validation',
                'input_data': data.get('input_data'),
                'prediction': data.get('prediction'),
                'ground_truth': data.get('actual_outcome'),
                'feedback': data.get('feedback')
            }
        )
        
        if response.status_code != 200:
            return jsonify({'error': 'Core API call failed'}), 500
        
        return jsonify(response.json())
        
    except Exception as e:
        logger.error(f"Learning failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/v1/precheck/rules', methods=['GET'])
def get_rules():
    """Get precheck validation rules"""
    config = domain_adapter.get_domain_config('precheck_validation')
    
    return jsonify({
        'domain': 'precheck_validation',
        'description': config['description'],
        'feature_weights': config['feature_weights'],
        'confidence_threshold': config['confidence_threshold'],
        'output_mapping': config['output_mapping']
    })


if __name__ == '__main__':
    port = 8002  # Precheck service port
    logger.info(f"Starting Precheck Service on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
