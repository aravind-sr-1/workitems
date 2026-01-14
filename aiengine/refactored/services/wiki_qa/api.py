"""
Wiki QA Service
Independent service for wiki question answering
"""

from flask import Flask, request, jsonify
import logging
import sys
import requests
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from adapters.domain_adapter import DomainAdapter

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize components
domain_adapter = DomainAdapter()

# Configuration
CORE_API_URL = "http://localhost:8001"  # Core service URL

logger.info("Wiki QA Service initialized")


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'wiki-qa-service',
        'version': '1.0.0'
    })


@app.route('/api/v1/qa/ask', methods=['POST'])
def ask_question():
    """
    Answer a question based on wiki content
    
    Request body:
    {
        "question": "What is the deployment process?",
        "context": "...",
        "task_id": "qa_123"
    }
    """
    try:
        data = request.get_json()
        question = data.get('question')
        context = data.get('context', '')
        task_id = data.get('task_id', 'unknown')
        
        if not question:
            return jsonify({'error': 'question is required'}), 400
        
        # Preprocess using NLP domain
        preprocessed = domain_adapter.preprocess('natural_language', {
            'text': question,
            'context': context
        })
        
        # Call core API for prediction
        response = requests.post(
            f"{CORE_API_URL}/api/v1/predict",
            json={
                'task_id': task_id,
                'domain': 'natural_language',
                'task_type': 'qa',
                'input_data': preprocessed
            }
        )
        
        if response.status_code != 200:
            return jsonify({'error': 'Core API call failed'}), 500
        
        prediction_result = response.json()
        
        result = {
            'task_id': task_id,
            'question': question,
            'answer': 'Based on analysis...',  # Placeholder for actual answer generation
            'confidence': prediction_result['confidence'],
            'sources': []  # Placeholder for source references
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"QA failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/v1/qa/search', methods=['POST'])
def search():
    """
    Search wiki content
    
    Request body:
    {
        "query": "deployment",
        "limit": 10
    }
    """
    try:
        data = request.get_json()
        query = data.get('query')
        limit = data.get('limit', 10)
        
        if not query:
            return jsonify({'error': 'query is required'}), 400
        
        # Placeholder for actual wiki search
        results = [
            {
                'title': 'Deployment Guide',
                'snippet': 'Complete guide to deploying applications...',
                'relevance': 0.95
            }
        ]
        
        return jsonify({
            'query': query,
            'results': results[:limit],
            'total': len(results)
        })
        
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = 8003  # Wiki QA service port
    logger.info(f"Starting Wiki QA Service on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
