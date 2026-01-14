# Universal Neural Network System - Microservices Usage Guide

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Service Components](#service-components)
3. [Deployment Guide](#deployment-guide)
4. [API Documentation](#api-documentation)
5. [Development Guide](#development-guide)
6. [Monitoring and Operations](#monitoring-and-operations)
7. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

The system has been refactored into a microservices architecture with four main layers:

### 1. **Core Layer** (Port 8001)
- **Purpose**: Neural network engine, learning mechanisms, database operations
- **Independent Deployment**: Yes, runs as standalone container
- **Dependencies**: None (self-contained)
- **Key Components**:
  - `neural_engine.py` - Neural network inference
  - `database.py` - Multi-backend database management
  - `learning.py` - Pattern extraction and meta-knowledge
  - `api.py` - REST API wrapper

### 2. **Adapters/Utilities Layer**
- **Purpose**: Shared utilities across all services
- **Components**:
  - `domain_adapter.py` - Domain-specific preprocessing/postprocessing
  - `authentication.py` - Auth and session management
  - `azure_integration.py` - Azure cloud integration

### 3. **Services Layer**
- **Precheck Service** (Port 8002): Validation and compliance checking
- **Wiki QA Service** (Port 8003): Question answering system
- **Independent Deployment**: Each service runs in its own container

### 4. **Monitoring Layer** (Port 8004)
- **Purpose**: Centralized monitoring for all services
- **Independent Service**: Yes (recommended approach)
- **Features**:
  - Health checks for all services
  - Metrics aggregation
  - Alert generation
  - Dashboard data

---

## Service Components

### Core Service (ai-core-service)

**Endpoints:**
```
GET  /health                - Health check
POST /api/v1/predict        - Make prediction
POST /api/v1/learn          - Submit learning data
GET  /api/v1/stats          - Get engine statistics
POST /api/v1/model/save     - Save model weights
POST /api/v1/model/load     - Load model weights
```

**Example - Make Prediction:**
```bash
curl -X POST http://localhost:8001/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "task_123",
    "domain": "precheck_validation",
    "task_type": "classification",
    "input_data": {
      "test_coverage": 0.85,
      "failed_tests": 2
    }
  }'
```

**Response:**
```json
{
  "task_id": "task_123",
  "prediction": [0.1, 0.7, 0.15, 0.05, 0.0],
  "confidence": 0.85,
  "execution_time": 0.023,
  "model_version": "1.0"
}
```

---

### Precheck Service (ai-precheck-service)

**Endpoints:**
```
GET  /health                        - Health check
POST /api/v1/precheck/validate      - Validate precheck data
POST /api/v1/precheck/learn         - Submit learning feedback
GET  /api/v1/precheck/rules         - Get validation rules
```

**Example - Validate Precheck:**
```bash
curl -X POST http://localhost:8002/api/v1/precheck/validate \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "pr_456",
    "test_coverage": 0.85,
    "failed_tests": 2,
    "security_issues": 0,
    "build_quality": 0.9
  }'
```

**Response:**
```json
{
  "task_id": "pr_456",
  "decision": "APPROVE_WITH_CONDITIONS",
  "confidence": 0.85,
  "details": {
    "decision": "APPROVE_WITH_CONDITIONS",
    "predicted_class": 1,
    "probabilities": [0.1, 0.7, 0.15, 0.05, 0.0]
  },
  "recommendations": [
    "Increase test coverage to at least 80%"
  ]
}
```

**Decision Types:**
- `APPROVE` - All checks passed
- `APPROVE_WITH_CONDITIONS` - Minor issues to address
- `REQUIRE_MANUAL_REVIEW` - Borderline metrics
- `REJECT` - Multiple critical issues
- `ESCALATE` - Critical issues requiring immediate attention

---

### Wiki QA Service (ai-wiki-qa-service)

**Endpoints:**
```
GET  /health                - Health check
POST /api/v1/qa/ask         - Ask a question
POST /api/v1/qa/search      - Search wiki content
```

**Example - Ask Question:**
```bash
curl -X POST http://localhost:8003/api/v1/qa/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the deployment process?",
    "context": "...",
    "task_id": "qa_789"
  }'
```

**Response:**
```json
{
  "task_id": "qa_789",
  "question": "What is the deployment process?",
  "answer": "Based on analysis...",
  "confidence": 0.82,
  "sources": []
}
```

---

### Monitoring Service (ai-monitoring-service)

**Endpoints:**
```
GET  /health                        - Health check
POST /api/v1/metrics/record         - Record metric
GET  /api/v1/metrics/summary        - Get metrics summary
GET  /api/v1/health/all             - Check all services
GET  /api/v1/predictions/recent     - Get recent predictions
GET  /api/v1/alerts                 - Get active alerts
GET  /api/v1/dashboard              - Get dashboard data
```

**Example - Check All Services:**
```bash
curl http://localhost:8004/api/v1/health/all
```

**Response:**
```json
{
  "overall_status": "healthy",
  "services": {
    "core": {
      "status": "healthy",
      "latency": 0.012,
      "details": {"service": "core-api", "version": "1.0.0"}
    },
    "precheck": {
      "status": "healthy",
      "latency": 0.015
    },
    "wiki_qa": {
      "status": "healthy",
      "latency": 0.010
    }
  },
  "timestamp": "2024-01-15T10:30:00"
}
```

---

## Deployment Guide

### Option 1: Docker Compose (Recommended)

**1. Navigate to refactored directory:**
```bash
cd c:\ai\workitems\aiengine\refactored
```

**2. Build and start all services:**
```bash
docker-compose -f docker/docker-compose.yml up -d
```

**3. Verify services are running:**
```bash
docker-compose -f docker/docker-compose.yml ps
```

**4. View logs:**
```bash
# All services
docker-compose -f docker/docker-compose.yml logs -f

# Specific service
docker-compose -f docker/docker-compose.yml logs -f core
```

**5. Stop services:**
```bash
docker-compose -f docker/docker-compose.yml down
```

---

### Option 2: Individual Containers

**Build images:**
```bash
# Core service
docker build -f docker/Dockerfile.core -t ai-core:latest .

# Precheck service
docker build -f docker/Dockerfile.precheck -t ai-precheck:latest .

# Wiki QA service
docker build -f docker/Dockerfile.wiki_qa -t ai-wiki-qa:latest .

# Monitoring service
docker build -f docker/Dockerfile.monitoring -t ai-monitoring:latest .
```

**Run containers:**
```bash
# Core service
docker run -d -p 8001:8001 --name ai-core ai-core:latest

# Precheck service (depends on core)
docker run -d -p 8002:8002 --name ai-precheck \
  -e CORE_API_URL=http://ai-core:8001 \
  --link ai-core \
  ai-precheck:latest

# Wiki QA service
docker run -d -p 8003:8003 --name ai-wiki-qa \
  -e CORE_API_URL=http://ai-core:8001 \
  --link ai-core \
  ai-wiki-qa:latest

# Monitoring service
docker run -d -p 8004:8004 --name ai-monitoring ai-monitoring:latest
```

---

### Option 3: Local Development (Without Docker)

**1. Install Python dependencies:**
```bash
pip install flask numpy requests
```

**2. Start Core service:**
```bash
cd refactored
python core/api.py
# Runs on http://localhost:8001
```

**3. Start Precheck service (in new terminal):**
```bash
cd refactored
python services/precheck/api.py
# Runs on http://localhost:8002
```

**4. Start Wiki QA service (in new terminal):**
```bash
cd refactored
python services/wiki_qa/api.py
# Runs on http://localhost:8003
```

**5. Start Monitoring service (in new terminal):**
```bash
cd refactored
python monitoring/api.py
# Runs on http://localhost:8004
```

---

## API Documentation

### Domain Adapter Features

The `DomainAdapter` provides domain-specific preprocessing and postprocessing:

**Supported Domains:**
1. **precheck_validation** - Code validation and compliance
2. **infrastructure** - Infrastructure monitoring
3. **finance** - Financial analysis
4. **healthcare** - Healthcare decision support
5. **natural_language** - NLP tasks

**Example Usage:**
```python
from adapters.domain_adapter import DomainAdapter

adapter = DomainAdapter()

# Get domain configuration
config = adapter.get_domain_config('precheck_validation')
print(config['feature_weights'])
# {'test_coverage': 1.0, 'failed_tests': 0.9, ...}

# Preprocess data
preprocessed = adapter.preprocess('precheck_validation', {
    'test_coverage': 0.85,
    'failed_tests': 2
})

# Postprocess prediction
result = adapter.postprocess('precheck_validation', [0.1, 0.7, 0.15, 0.05, 0.0])
print(result['decision'])
# 'APPROVE_WITH_CONDITIONS'
```

---

## Development Guide

### Adding a New Service

**1. Create service directory:**
```bash
mkdir refactored/services/my_service
```

**2. Create service API:**
```python
# services/my_service/api.py
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)
CORE_API_URL = "http://localhost:8001"

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'})

@app.route('/api/v1/my_service/action', methods=['POST'])
def action():
    data = request.get_json()
    
    # Call core API
    response = requests.post(
        f"{CORE_API_URL}/api/v1/predict",
        json={
            'task_id': data.get('task_id'),
            'domain': 'my_domain',
            'input_data': data.get('input_data')
        }
    )
    
    return jsonify(response.json())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8005)
```

**3. Create Dockerfile:**
```dockerfile
# docker/Dockerfile.my_service
FROM python:3.11-slim

WORKDIR /app
RUN pip install flask requests

COPY shared/ /app/shared/
COPY adapters/ /app/adapters/
COPY services/my_service/ /app/services/my_service/

EXPOSE 8005
CMD ["python", "services/my_service/api.py"]
```

**4. Add to docker-compose.yml:**
```yaml
  my_service:
    build:
      context: ..
      dockerfile: docker/Dockerfile.my_service
    ports:
      - "8005:8005"
    depends_on:
      - core
```

---

### Adding a New Domain

**1. Update DomainAdapter:**
```python
# adapters/domain_adapter.py

DOMAIN_CONFIGS = {
    'my_domain': {
        'description': 'My custom domain',
        'feature_weights': {
            'feature1': 1.0,
            'feature2': 0.9
        },
        'confidence_threshold': 0.7,
        'output_mapping': {
            0: 'action1',
            1: 'action2'
        }
    }
}
```

**2. Add preprocessing logic:**
```python
def _preprocess_my_domain(self, input_data):
    return {
        'feature1': float(input_data.get('feature1', 0)),
        'feature2': float(input_data.get('feature2', 0))
    }
```

---

## Monitoring and Operations

### Monitoring Recommendation

**✅ Run as Independent Service (Current Implementation)**

**Advantages:**
- Centralized monitoring across all services
- Single dashboard for system health
- Easy to scale monitoring independently
- No impact on service performance
- Can monitor external dependencies

**Architecture:**
```
┌─────────────┐
│  Services   │──┐
│  (Precheck, │  │
│  Wiki QA)   │  │ Push metrics
└─────────────┘  │
                 ▼
            ┌─────────────┐
            │ Monitoring  │──► Dashboard
            │  Service    │──► Alerts
            └─────────────┘
                 ▲
                 │ Health checks
            ┌─────────────┐
            │ Core Engine │
            └─────────────┘
```

### Metrics Collection

**Services should push metrics to monitoring:**
```python
import requests

def record_metric(service_name, metric_type, value, metadata=None):
    requests.post(
        'http://localhost:8004/api/v1/metrics/record',
        json={
            'service': service_name,
            'metric_type': metric_type,
            'value': value,
            'metadata': metadata or {}
        }
    )

# Example usage
record_metric('precheck', 'request', 1)
record_metric('precheck', 'latency', 0.125)
record_metric('precheck', 'prediction', 0.85, {'task_id': 'task_123'})
```

### Health Checks

**Check individual service:**
```bash
curl http://localhost:8001/health  # Core
curl http://localhost:8002/health  # Precheck
curl http://localhost:8003/health  # Wiki QA
curl http://localhost:8004/health  # Monitoring
```

**Check all services:**
```bash
curl http://localhost:8004/api/v1/health/all
```

### Alerts

**Get active alerts:**
```bash
curl http://localhost:8004/api/v1/alerts
```

**Alert triggers:**
- Error rate > 10%
- Service unreachable
- High latency (future implementation)

---

## Troubleshooting

### Service Won't Start

**Check logs:**
```bash
docker-compose -f docker/docker-compose.yml logs <service_name>
```

**Common issues:**
- Port already in use: Change port in docker-compose.yml
- Core service not available: Ensure core starts first
- Missing dependencies: Rebuild Docker images

### Prediction Fails

**Debug checklist:**
1. Check core service health: `curl http://localhost:8001/health`
2. Verify input data format matches expected schema
3. Check domain configuration in domain_adapter.py
4. Review service logs for errors

### High Latency

**Optimization steps:**
1. Check system resources (CPU, memory)
2. Review metrics: `curl http://localhost:8004/api/v1/metrics/summary`
3. Scale core service if bottleneck
4. Enable caching for repeated predictions

### Database Connection Issues

**Core service supports multiple backends:**
1. PostgreSQL (production)
2. SQLite (development)
3. JSON files (fallback)

**To use PostgreSQL:**
```python
# Update config in core/api.py
config = {
    'db_type': 'postgresql',
    'host': 'localhost',
    'port': 5432,
    'database': 'aiengine',
    'user': 'postgres',
    'password': 'your_password'
}
```

---

## Port Reference

| Service    | Port | Purpose                    |
|------------|------|----------------------------|
| Core       | 8001 | Neural engine API          |
| Precheck   | 8002 | Validation service         |
| Wiki QA    | 8003 | Question answering         |
| Monitoring | 8004 | System monitoring          |

---

## Production Deployment Checklist

- [ ] Set up PostgreSQL database for core service
- [ ] Configure environment variables for all services
- [ ] Enable authentication on all endpoints
- [ ] Set up HTTPS/TLS certificates
- [ ] Configure log aggregation (ELK, Splunk)
- [ ] Set up backup for model weights
- [ ] Configure auto-scaling policies
- [ ] Enable Azure integration (if needed)
- [ ] Set up monitoring alerts (email, Slack)
- [ ] Configure rate limiting
- [ ] Set up CI/CD pipeline
- [ ] Document API for consumers

---

## Migration from Monolithic System

**The original monolithic system (src/aiengine/) remains unchanged.**

**To migrate:**
1. Deploy new microservices alongside existing system
2. Route new requests to microservices
3. Gradually migrate existing functionality
4. Monitor both systems during transition
5. Decommission monolithic system once stable

**Key Differences:**
- **Old**: Single process, main.py (4,579 lines)
- **New**: 4 independent services, ~200 lines each
- **Deployment**: Docker containers vs single Python process
- **Scaling**: Scale services independently
- **Monitoring**: Centralized vs embedded

---

## Support

For issues or questions:
1. Check service logs
2. Review API documentation
3. Verify configuration
4. Check monitoring dashboard

---

## Version History

- **v1.0.0** - Initial microservices refactoring
  - Core neural engine service
  - Precheck validation service
  - Wiki QA service
  - Centralized monitoring service
  - Docker deployment support

---

**End of Usage Guide**
