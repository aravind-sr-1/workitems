"""
Core API Service with NLP Support
REST API for neural engine with natural language processing
"""

from flask import Flask, request, jsonify
from flask_restx import Api, Resource, fields
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.nlp_engine import NLPEngine
from core.database import DatabaseManager
from core.learning import LearningManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize Flask-RESTX with Swagger UI
api = Api(
    app,
    version='2.0.0',
    title='AI Core Engine API with NLP',
    description='Universal Neural Network System - Core Service with Natural Language Processing',
    doc='/api/docs',
    prefix='/api/v1'
)

# Initialize NLP engine
nlp_config = {
    'model_name': 'distilbert-base-uncased-distilled-squad',  # Good for Q&A
    'task_type': 'qa',
    'use_gpu': False  # Set to True if GPU available
}

nlp_engine = NLPEngine(nlp_config)
db_manager = DatabaseManager({'db_type': 'json', 'storage_path': 'data/core'})
learning_manager = LearningManager(nlp_engine)

logger.info("Core API Service with NLP initialized")

# Define namespaces
ns_health = api.namespace('health', description='Health check operations')
ns_predict = api.namespace('predict', description='Prediction operations')
ns_qa = api.namespace('qa', description='Question answering operations')
ns_embed = api.namespace('embed', description='Text embedding operations')
ns_stats = api.namespace('stats', description='Statistics operations')

# Define models for Swagger documentation
prediction_input = api.model('PredictionInput', {
    'task_id': fields.String(required=True, description='Unique task identifier'),
    'domain': fields.String(required=False, description='Domain of the task'),
    'task_type': fields.String(required=False, description='Type of task'),
    'input_data': fields.Raw(required=True, description='Input data (text or numerical)')
})

qa_input = api.model('QAInput', {
    'question': fields.String(required=True, description='Question to answer', example='Why is the sky blue?'),
    'context': fields.String(required=False, description='Context for the question', 
                            example='The sky appears blue due to Rayleigh scattering of sunlight in the atmosphere.')
})

text_input = api.model('TextInput', {
    'text': fields.String(required=True, description='Text to embed', example='What is machine learning?')
})


@ns_health.route('')
class Health(Resource):
    @ns_health.doc('health_check')
    @ns_health.response(200, 'Success')
    def get(self):
        """Health check endpoint"""
        stats = nlp_engine.get_stats()
        return {
            'status': 'healthy',
            'service': 'core-api-nlp',
            'version': '2.0.0',
            'nlp_enabled': stats['transformers_available'],
            'model': stats['model_name']
        }


@ns_predict.route('')
class Predict(Resource):
    @ns_predict.doc('make_prediction')
    @ns_predict.expect(prediction_input, validate=True)
    @ns_predict.response(200, 'Success')
    @ns_predict.response(400, 'Invalid input')
    @ns_predict.response(500, 'Server error')
    def post(self):
        """
        Make a prediction - supports both text and numerical inputs
        
        Examples:
        - Text: {"task_id": "t1", "input_data": "Why is the sky blue?"}
        - Numerical: {"task_id": "t2", "input_data": {"coverage": 0.85}}
        """
        try:
            data = request.get_json()
            
            task_id = data.get('task_id')
            domain = data.get('domain', 'generic')
            input_data = data.get('input_data')
            
            if not input_data:
                api.abort(400, 'input_data is required')
            
            # Make prediction (handles text or numerical)
            result = nlp_engine.predict(input_data)
            
            # Save to database
            db_manager.save_prediction(
                task_id=task_id,
                domain=domain,
                prediction=result['prediction'],
                confidence=result['confidence'],
                execution_time=result['execution_time']
            )
            
            return {
                'task_id': task_id,
                'prediction': result['prediction'],
                'confidence': result['confidence'],
                'execution_time': result['execution_time'],
                'model_version': result['model_version']
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            api.abort(500, str(e))


@ns_qa.route('')
class QuestionAnswer(Resource):
    @ns_qa.doc('answer_question')
    @ns_qa.expect(qa_input, validate=True)
    @ns_qa.response(200, 'Success')
    @ns_qa.response(400, 'Invalid input')
    def post(self):
        """
        Answer a natural language question
        
        Without context: General knowledge question
        With context: Extract answer from provided context
        """
        try:
            data = request.get_json()
            question = data.get('question')
            context = data.get('context', '')
            
            if not question:
                api.abort(400, 'question is required')
            
            # Get answer
            result = nlp_engine.answer_question(question, context)
            
            return {
                'question': question,
                'answer': result.get('answer', result['prediction']),
                'confidence': result['confidence'],
                'execution_time': result['execution_time'],
                'context_provided': bool(context)
            }
            
        except Exception as e:
            logger.error(f"QA failed: {e}")
            api.abort(500, str(e))


@ns_embed.route('')
class Embedding(Resource):
    @ns_embed.doc('get_embedding')
    @ns_embed.expect(text_input, validate=True)
    @ns_embed.response(200, 'Success')
    @ns_embed.response(400, 'Invalid input')
    def post(self):
        """
        Get text embedding vector
        
        Useful for semantic search, similarity comparisons
        """
        try:
            data = request.get_json()
            text = data.get('text')
            
            if not text:
                api.abort(400, 'text is required')
            
            # Get embedding
            embedding = nlp_engine.get_embedding(text)
            
            return {
                'text': text[:100],
                'embedding': embedding.tolist(),
                'embedding_dim': len(embedding)
            }
            
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            api.abort(500, str(e))


@ns_stats.route('')
class Stats(Resource):
    @ns_stats.doc('get_statistics')
    @ns_stats.response(200, 'Success')
    def get(self):
        """Get engine and NLP statistics"""
        try:
            stats = nlp_engine.get_stats()
            return stats
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            api.abort(500, str(e))


if __name__ == '__main__':
    port = 8001
    logger.info(f"Starting Core API Service with NLP on port {port}")
    logger.info("Access Swagger UI at: http://localhost:8001/api/docs")
    app.run(host='0.0.0.0', port=port, debug=False)
