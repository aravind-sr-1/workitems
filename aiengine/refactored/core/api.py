"""
Core API Service
REST API for the neural engine
"""

from flask import Flask, request, jsonify
from flask_restx import Api, Resource, fields
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.neural_engine import NeuralEngine
from core.nlp_engine import NLPEngine
from core.database import DatabaseManager
from core.learning import LearningManager
from shared.types import PredictionRequest, DomainType, TaskType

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
    description='Universal Neural Network System - Core Service API with Natural Language Processing',
    doc='/api/docs',  # Swagger UI will be available at /api/docs
    prefix='/api/v1'
)

# Initialize core components
config = {
    'input_dim': 512,
    'hidden_dims': [512, 256, 128],
    'output_dim': 256
}

neural_engine = NeuralEngine(config)
db_manager = DatabaseManager({'db_type': 'json', 'storage_path': 'data/core'})
learning_manager = LearningManager(neural_engine)

# Initialize NLP engine (optional - graceful fallback if transformers not installed)
try:
    nlp_config = {
        'model_name': 'distilbert-base-uncased-distilled-squad',
        'task_type': 'qa',
        'use_gpu': False
    }
    nlp_engine = NLPEngine(nlp_config)
    nlp_enabled = True
    logger.info("NLP Engine initialized")
except Exception as e:
    nlp_engine = None
    nlp_enabled = False
    logger.warning(f"NLP Engine not available: {e}")

logger.info("Core API Service initialized")

# Define namespaces
ns_health = api.namespace('health', description='Health check operations')
ns_predict = api.namespace('predict', description='Prediction operations')
ns_learn = api.namespace('learn', description='Learning operations')
ns_stats = api.namespace('stats', description='Statistics operations')
ns_model = api.namespace('model', description='Model management operations')
ns_qa = api.namespace('qa', description='Question answering operations (NLP)')
ns_embed = api.namespace('embed', description='Text embedding operations (NLP)')

# Define models for Swagger documentation
prediction_input = api.model('PredictionInput', {
    'task_id': fields.String(required=True, description='Unique task identifier', example='task_123'),
    'domain': fields.String(required=False, description='Domain of the task', example='precheck_validation'),
    'task_type': fields.String(required=False, description='Type of task', example='classification'),
    'input_data': fields.Raw(required=True, description='Input data for prediction', example={'test_coverage': 0.85, 'failed_tests': 2})
})

prediction_output = api.model('PredictionOutput', {
    'task_id': fields.String(description='Task identifier'),
    'prediction': fields.List(fields.Float, description='Prediction output'),
    'confidence': fields.Float(description='Confidence score'),
    'execution_time': fields.Float(description='Execution time in seconds'),
    'model_version': fields.String(description='Model version')
})

learning_input = api.model('LearningInput', {
    'task_id': fields.String(required=True, description='Unique task identifier'),
    'domain': fields.String(required=False, description='Domain of the task'),
    'input_data': fields.Raw(required=True, description='Input data'),
    'prediction': fields.Raw(required=False, description='Model prediction'),
    'ground_truth': fields.Raw(required=False, description='Ground truth data'),
    'feedback': fields.Raw(required=False, description='User feedback')
})

model_path_input = api.model('ModelPathInput', {
    'path': fields.String(required=False, description='Path to model file', example='models/core_model.npz')
})

qa_input = api.model('QAInput', {
    'question': fields.String(required=True, description='Question to answer', example='Why is the sky blue?'),
    'context': fields.String(required=False, description='Optional context (auto-generated if not provided)', 
                            example='The sky appears blue due to Rayleigh scattering...')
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
        health_data = {
            'status': 'healthy',
            'service': 'core-api',
            'version': '2.0.0',
            'nlp_enabled': nlp_enabled
        }
        if nlp_enabled and nlp_engine:
            stats = nlp_engine.get_stats()
            health_data['nlp_model'] = stats.get('model_name')
            health_data['transformers_available'] = stats.get('transformers_available', False)
        return health_data


@ns_predict.route('')
class Predict(Resource):
    @ns_predict.doc('make_prediction')
    @ns_predict.expect(prediction_input, validate=True)
    @ns_predict.marshal_with(prediction_output, code=200)
    @ns_predict.response(400, 'Invalid input')
    @ns_predict.response(500, 'Server error')
    def post(self):
        """Make a prediction using the neural engine"""
        try:
            data = request.get_json()
            
            # Extract request data
            task_id = data.get('task_id')
            domain = data.get('domain', 'generic')
            task_type = data.get('task_type', 'classification')
            input_data = data.get('input_data')
            
            if not input_data:
                api.abort(400, 'input_data is required')
            
            # Make prediction
            result = neural_engine.predict(input_data)
            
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


@ns_learn.route('')
class Learn(Resource):
    @ns_learn.doc('submit_learning')
    @ns_learn.expect(learning_input, validate=True)
    @ns_learn.response(200, 'Success')
    @ns_learn.response(500, 'Server error')
    def post(self):
        """Submit learning data to improve the model"""
        try:
            data = request.get_json()
            
            task_id = data.get('task_id')
            domain = data.get('domain', 'generic')
            input_data = data.get('input_data')
            prediction = data.get('prediction')
            ground_truth = data.get('ground_truth')
            feedback = data.get('feedback')
            
            # Perform learning
            result = learning_manager.learn_from_task(
                task_id=task_id,
                domain=domain,
                input_data=input_data,
                prediction=prediction,
                ground_truth=ground_truth,
                feedback=feedback
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Learning failed: {e}")
            api.abort(500, str(e))


@ns_stats.route('')
class Stats(Resource):
    @ns_stats.doc('get_statistics')
    @ns_stats.response(200, 'Success')
    @ns_stats.response(500, 'Server error')
    def get(self):
        """Get engine and learning statistics"""
        try:
            engine_stats = neural_engine.get_stats()
            learning_stats = learning_manager.get_stats()
            
            return {
                'engine': engine_stats,
                'learning': learning_stats
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            api.abort(500, str(e))


@ns_model.route('/save')
class SaveModel(Resource):
    @ns_model.doc('save_model')
    @ns_model.expect(model_path_input)
    @ns_model.response(200, 'Success')
    @ns_model.response(500, 'Server error')
    def post(self):
        """Save model weights to disk"""
        try:
            data = request.get_json() or {}
            path = data.get('path', 'models/core_model.npz')
            
            success = neural_engine.save_model(path)
            
            return {'success': success, 'path': path}
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            api.abort(500, str(e))


@ns_model.route('/load')
class LoadModel(Resource):
    @ns_model.doc('load_model')
    @ns_model.expect(model_path_input)
    @ns_model.response(200, 'Success')
    @ns_model.response(500, 'Server error')
    def post(self):
        """Load model weights from disk"""
        try:
            data = request.get_json() or {}
            path = data.get('path', 'models/core_model.npz')
            
            success = neural_engine.load_model(path)
            
            return {'success': success, 'path': path}
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            api.abort(500, str(e))


@ns_qa.route('')
class QuestionAnswer(Resource):
    @ns_qa.doc('answer_question')
    @ns_qa.expect(qa_input, validate=True)
    @ns_qa.response(200, 'Success')
    @ns_qa.response(400, 'Invalid input')
    @ns_qa.response(503, 'NLP not available')
    def post(self):
        """
        Answer a natural language question
        
        Context is OPTIONAL - the system will automatically generate relevant context if not provided!
        
        Examples:
        - Ask directly: {"question": "Why is the sky blue?"} - Context auto-generated
        - With context: {"question": "What causes it?", "context": "..."} - Uses your context
        """
        if not nlp_enabled or not nlp_engine:
            api.abort(503, 'NLP engine not available. Install: pip install transformers torch')
        
        try:
            data = request.get_json()
            question = data.get('question')
            context = data.get('context', '')
            
            if not question:
                api.abort(400, 'question is required')
            
            # Get answer using NLP engine
            result = nlp_engine.answer_question(question, context)
            
            return {
                'question': question,
                'answer': result.get('answer', result.get('prediction', 'No answer available')),
                'confidence': result.get('confidence', 0.0),
                'execution_time': result.get('execution_time', 0.0),
                'context_provided': bool(context),
                'context_generated': result.get('context_generated', False),
                'context_used': result.get('context_used', '')[:100] if result.get('context_used') else None,
                'model_version': result.get('model_version', 'unknown')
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
    @ns_embed.response(503, 'NLP not available')
    def post(self):
        """
        Get text embedding vector
        
        Useful for:
        - Semantic search
        - Text similarity comparison
        - Document clustering
        """
        if not nlp_enabled or not nlp_engine:
            api.abort(503, 'NLP engine not available. Install: pip install transformers torch')
        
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


if __name__ == '__main__':
    port = 8001  # Core service port
    logger.info(f"Starting Core API Service on port {port}")
    if nlp_enabled:
        logger.info("NLP endpoints available: /api/v1/qa and /api/v1/embed")
    else:
        logger.warning("NLP endpoints disabled. Install transformers: pip install transformers torch")
    logger.info("Access Swagger UI at: http://localhost:8001/api/docs")
    app.run(host='0.0.0.0', port=port, debug=False)
