"""
Monitoring Service
Centralized monitoring for all services
"""

from flask import Flask, request, jsonify
from flasgger import Swagger
import logging
import sys
import time
import requests
import os
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(Path(__file__).parent / '.env')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize Swagger from swagger.json file
swagger_file = Path(__file__).parent / 'swagger.json'
swagger = Swagger(app, template_file=str(swagger_file))

# In-memory storage for metrics (use Redis/Prometheus in production)
metrics_store = {
    'requests': defaultdict(int),
    'errors': defaultdict(int),
    'latencies': defaultdict(list),
    'health_checks': {},
    'predictions': []
}

# Service endpoints - loaded from environment variables
SERVICES = {
    'core': os.getenv('CORE_SERVICE_URL', 'http://localhost:8001'),
    'precheck': os.getenv('PRECHECK_SERVICE_URL', 'http://localhost:8002'),
    'wiki_qa': os.getenv('WIKI_QA_SERVICE_URL', 'http://localhost:8003')
}

logger.info("Monitoring Service initialized")


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'monitoring-service',
        'version': '1.0.0'
    })


@app.route('/api/v1/metrics/record', methods=['POST'])
def record_metric():
    """Record a metric from a service"""
    try:
        data = request.get_json()
        service = data.get('service')
        metric_type = data.get('metric_type')
        value = data.get('value')
        metadata = data.get('metadata', {})
        
        if metric_type == 'request':
            metrics_store['requests'][service] += 1
        elif metric_type == 'error':
            metrics_store['errors'][service] += 1
        elif metric_type == 'latency':
            metrics_store['latencies'][service].append(value)
        elif metric_type == 'prediction':
            metrics_store['predictions'].append({
                'service': service,
                'timestamp': datetime.now().isoformat(),
                'confidence': value,
                'metadata': metadata
            })
        
        return jsonify({'success': True})
        
    except Exception as e:
        logger.error(f"Failed to record metric: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/v1/metrics/summary', methods=['GET'])
def get_metrics_summary():
    """Get summary of all metrics"""
    try:
        # Calculate average latencies
        avg_latencies = {}
        for service, latencies in metrics_store['latencies'].items():
            if latencies:
                avg_latencies[service] = sum(latencies) / len(latencies)
            else:
                avg_latencies[service] = 0
        
        # Calculate error rates
        error_rates = {}
        for service in metrics_store['requests'].keys():
            total_requests = metrics_store['requests'][service]
            total_errors = metrics_store['errors'][service]
            if total_requests > 0:
                error_rates[service] = total_errors / total_requests
            else:
                error_rates[service] = 0
        
        return jsonify({
            'total_requests': dict(metrics_store['requests']),
            'total_errors': dict(metrics_store['errors']),
            'average_latencies': avg_latencies,
            'error_rates': error_rates,
            'prediction_count': len(metrics_store['predictions'])
        })
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/v1/health/all', methods=['GET'])
def check_all_services():
    """Check health of all services"""
    results = {}
    
    for service_name, service_url in SERVICES.items():
        try:
            start = time.time()
            response = requests.get(f"{service_url}/health", timeout=5)
            latency = time.time() - start
            
            if response.status_code == 200:
                results[service_name] = {
                    'status': 'healthy',
                    'latency': latency,
                    'details': response.json()
                }
            else:
                results[service_name] = {
                    'status': 'unhealthy',
                    'latency': latency,
                    'error': f"HTTP {response.status_code}"
                }
        except Exception as e:
            results[service_name] = {
                'status': 'unreachable',
                'error': str(e)
            }
        
        # Store health check result
        metrics_store['health_checks'][service_name] = results[service_name]
    
    # Determine overall status
    all_healthy = all(r['status'] == 'healthy' for r in results.values())
    overall_status = 'healthy' if all_healthy else 'degraded'
    
    return jsonify({
        'overall_status': overall_status,
        'services': results,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/v1/predictions/recent', methods=['GET'])
def get_recent_predictions():
    """Get recent predictions"""
    limit = int(request.args.get('limit', 10))
    return jsonify({
        'predictions': metrics_store['predictions'][-limit:],
        'total': len(metrics_store['predictions'])
    })


@app.route('/api/v1/alerts', methods=['GET'])
def get_alerts():
    """Get active alerts"""
    alerts = []
    
    # Check error rates
    for service, total_requests in metrics_store['requests'].items():
        if total_requests > 0:
            error_rate = metrics_store['errors'][service] / total_requests
            if error_rate > 0.1:  # 10% threshold
                alerts.append({
                    'severity': 'high',
                    'service': service,
                    'message': f'High error rate: {error_rate:.2%}',
                    'timestamp': datetime.now().isoformat()
                })
    
    # Check service health
    for service_name, health_data in metrics_store['health_checks'].items():
        if health_data.get('status') != 'healthy':
            alerts.append({
                'severity': 'critical',
                'service': service_name,
                'message': f"Service {health_data.get('status')}",
                'timestamp': datetime.now().isoformat()
            })
    
    return jsonify({
        'alerts': alerts,
        'count': len(alerts)
    })


@app.route('/api/v1/dashboard', methods=['GET'])
def dashboard():
    """Get dashboard data"""
    metrics_summary = get_metrics_summary().get_json()
    health_data = check_all_services().get_json()
    alerts = get_alerts().get_json()
    
    return jsonify({
        'metrics': metrics_summary,
        'health': health_data,
        'alerts': alerts,
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    port = 8004  # Monitoring service port
    logger.info(f"Starting Monitoring Service on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)
