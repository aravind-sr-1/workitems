# Precheck Processor Application

An intelligent precheck event processor that integrates with AI Neural Engine, Kafka, MongoDB, and monitoring services to provide automated decision-making for precheck failures.

## Features

- **Kafka Integration**: Consumes precheck events from Kafka topics in real-time
- **AI-Powered Decisions**: Uses AI Neural Engine to predict decisions for precheck failures
- **Organizational Rules**: Applies organization-specific decision rules and policies
- **Statistics Tracking**: Tracks predictions, success rates, and performance metrics
- **Human Feedback Loop**: Accepts human feedback to train and improve AI predictions via REST API
- **REST API**: FastAPI endpoints for querying predictions and submitting feedback
- **MongoDB Persistence**: Stores all processed events, predictions, and feedback
- **Monitoring Integration**: Sends alerts and metrics to monitoring service
- **Kubernetes Ready**: Fully deployable to Kubernetes with auto-scaling

## Architecture

```
┌─────────────────┐
│  Kafka Topic    │
│  (Events)       │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│      Precheck Processor                 │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │  Kafka Consumer                  │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │  Event Processing Logic          │  │
│  │  - Parse failed prechecks        │  │
│  │  - Extract error codes           │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │  AI Neural Engine Client         │  │
│  │  - Request predictions           │  │
│  │  - Submit training feedback      │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │  Org Decision Engine             │  │
│  │  - Apply organizational rules    │  │
│  │  - Consider milestones           │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │  MongoDB Handler                 │  │
│  │  - Save processed events         │  │
│  │  - Store predictions             │  │
│  │  - Track statistics              │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │  Monitoring Client               │  │
│  │  - Send alerts                   │  │
│  │  - Report metrics                │  │
│  └──────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

## Directory Structure

```
precheck_processor/
├── app.py                      # Main application orchestrator
├── Dockerfile                  # Docker container definition
├── requirements.txt            # Python dependencies
├── config/
│   ├── __init__.py
│   ├── config_loader.py       # Configuration loader
│   ├── app_config.yaml        # Application configuration
│   └── org_decision_rules.yaml # Organizational rules
├── consumers/
│   ├── __init__.py
│   └── kafka_consumer.py      # Kafka consumer implementation
├── clients/
│   ├── __init__.py
│   ├── ai_engine_client.py    # AI Neural Engine API client
│   └── monitoring_client.py   # Monitoring service API client
├── models/
│   ├── __init__.py
│   ├── data_models.py         # Data models for MongoDB
│   └── database.py            # MongoDB handler
├── services/
│   ├── __init__.py
│   ├── org_decision_engine.py # Organizational decision logic
│   └── statistics_tracker.py  # Statistics tracking
└── k8s/
    ├── configmap.yaml         # Kubernetes ConfigMap
    ├── deployment.yaml        # Kubernetes Deployment
    ├── mongodb.yaml           # MongoDB StatefulSet
    └── hpa.yaml              # Horizontal Pod Autoscaler
```

## Configuration

### Environment Variables (.env)

The application uses environment variables for configuration. Create a `.env` file from the template:

```bash
cp .env.example .env
# Edit .env with your values
```

Key environment variables:

```bash
# Service URLs
AI_ENGINE_URL=http://ai-neural-engine-service:8000
MONITORING_SERVICE_URL=http://monitoring-service:8003

# Kafka
KAFKA_BOOTSTRAP_SERVERS=platci-kafdrop.idoc.intel.com:9092
KAFKA_TOPIC=platformci_precheck_raw_results

# MongoDB
MONGODB_URL=mongodb://mongodb-service:27017
MONGODB_DATABASE=precheck_ai_db

# Application
APP_LOG_LEVEL=INFO
```

For a complete list, see [.env.example](.env.example)

### Organizational Rules (org_decision_rules.yaml)

Define organization-specific rules for different prechecks and ingredients:

```yaml
rules:
  BATChk:
    intel:
      waiver_allowed: true
      escalation_required: false
      approver: "BA_TEAM"
      auto_decision: "approve"
```

## Deployment

### Prerequisites

1. Kubernetes cluster
2. Kafka service accessible
3. MongoDB (or use included mongodb.yaml)
4. AI Neural Engine service deployed
5. Monitoring service deployed

### Deploy to Kubernetes

```bash
# Apply configurations
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/mongodb.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/hpa.yaml

# Check deployment status
kubectl get pods -l app=precheck-processor
kubectl logs -f deployment/precheck-processor
```

### Build Docker Image

```bash
docker build -t your-registry/precheck-processor:latest .
docker push your-registry/precheck-processor:latest
```

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your settings

# Run application
python app.py
```

## API Endpoints

The application exposes a REST API for querying results and submitting human feedback:

### Query Predictions

```bash
# Get predictions requiring manual review
curl http://localhost:8080/api/predictions?needs_review=true

# Get predictions without feedback
curl http://localhost:8080/api/predictions?no_feedback=true&limit=50

# Get predictions by ingredient
curl http://localhost:8080/api/predictions?ingredient=GFX

Submit feedback via the REST API:

```bash
# Via curl
curl -X POST http://localhost:8080/api/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "abc-123",
    "human_decision": "AUTO_APPROVE",
    "user": "john.doe@intel.com",
    "notes": "Known issue, safe to approve"
  }'
```

Or programmatically:

```python
import requests

response = requests.post(
    "http://localhost:8080/api/feedback",
    json={
        "prediction_id": "abc-123",
        "human_decision": "AUTO_APPROVE",
        "user": "john.doe@intel.com",
        "notes": "Known issue, safe to approve"
    }
)
print(response.json()  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "john.doe@intel.com",
    "notes": "Reviewed and approved"
  }'
```

### Query Events

```bash
# Get processed events
curl http://localhost:8080/api/events?ingredient=GFX&limit=50

# Get event with all predictions
curl http://localhost:8080/api/events/{event_guid}
```

### Get Statistics

```bash
# Current statistics
curl http://localhost:8080/api/statistics

# Historical statistics
curl http://localhost:8080/api/statistics/history?limit=10
```

### API Documentation

Once deployed, visit:
- Swagger UI: `http://localhost:8080/docs`
- ReDoc: `http://localhost:8080/redoc`

For complete API documentation, see [API_REFERENCE.md](API_REFERENCE.md).

See [API_EXAMPLES.md](API_EXAMPLES.md) for more examples.

## Usage

### Processing Events

The application automatically consumes events from Kafka and processes them:

1. **Event Reception**: Receives precheck events from Kafka topic
2. **Failure Detection**: Identifies failed prechecks and extracts error codes
3. **AI Prediction**: Requests predictions from AI Neural Engine
4. **Org Rules**: Applies organizational decision rules
5. **Decision Making**: Determines final decision (AI + Org rules)
6. **Persistence**: Saves all data to MongoDB
7. **Monitoring**: Sends alerts and metrics to monitoring service

### Human Feedback

When human decisions are made, submit feedback to train the AI:

```python
processor.submit_human_feedback(
    prediction_id="abc-123",
    human_decision="AUTO_APPROVE",
    user="john.doe@example.com",
    notes="Known issue, safe to approve"
)
```

### Statistics

The application tracks comprehensive statistics:

- Total events processed
- Predictions succeeded/failed
- Predictions accepted/rejected/modified
- Training feedbacks submitted
- Org decisions applied
- Manual reviews required
- Average confidence scores
- Success rates
- Breakdown by ingredient, precheck, severity, decision

## Data Models

### ProcessedEvent
- Event GUID and task GUID
- Ingredient and version
- Precheck name and result
- Error codes and messages
- AI and org decisions
- Final decision and confidence

### Prediction
- Prediction ID and event GUID
- Precheck details
- AI decision and confidence
- Risk level and score
- Org decision (if applicable)
- Human feedback

### Statistics
- Period (start/end timestamps)
- All counters and metrics
- Breakdowns by various dimensions

### TrainingFeedback
- Feedback ID and prediction ID
- Predicted vs actual decision
- Feedback type (accepted/rejected/modified)
- User and notes
- Submission status

## API Endpoints

The application consumes from Kafka and interacts with these services:

- **AI Neural Engine**: `http://ai-neural-engine-service:8000`
  - POST `/api/neural/predict` - Get prediction
  - POST `/api/neural/train/feedback` - Submit training feedback
  - GET `/api/neural/stats` - Get model statistics

- **Monitoring Service**: `http://monitoring-service:8003`
  - POST `/api/alerts` - Send alerts
  - POST `/api/metrics` - Send metrics
  - POST `/api/events` - Send events

## Monitoring

The application sends various alerts and metrics:

- **Alerts**:
  - AI prediction failures
  - Kafka connection issues
  - Database errors
  
- **Metrics**:
  - Processing throughput
  - Prediction success rates
  - Average confidence scores
  - Resource utilization

- **Events**:
  - Prediction results
  - Human decisions
  - Org decision overrides

## Scaling

The application is designed to scale horizontally:

- **HPA**: Automatic scaling based on CPU/memory usage
- **Kafka Consumer Groups**: Multiple instances share the load
- **MongoDB**: Supports high read/write throughput
- **Stateless**: No shared state between instances

Configured to scale from 2 to 10 replicas based on load.

## Error Handling

- **AI Unavailable**: Falls back to manual review with appropriate alerting
- **Kafka Connection**: Automatic reconnection with exponential backoff
- **MongoDB Issues**: Retries with error logging
- **Monitoring Failures**: Non-blocking, logged but doesn't stop processing

## Logging

Comprehensive logging at all levels:

- INFO: Normal operations, major events
- DEBUG: Detailed processing information
- WARNING: Recoverable issues
- ERROR: Failures requiring attention

Configure log level in `app_config.yaml`:

```yaml
application:
  log_level: "INFO"  # DEBUG, INFO, WARNING, ERROR
```

## Contributing

When adding new features:

1. Update data models if needed
2. Add corresponding database indexes
3. Update statistics tracking
4. Add monitoring/alerts
5. Update documentation
6. Test with sample events

## License

Internal use only - Intel Corporation
