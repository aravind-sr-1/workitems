# Precheck Processor - Deployment & Operations Guide

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Configuration](#configuration)
5. [Local Development](#local-development)
6. [Kubernetes Deployment](#kubernetes-deployment)
7. [Operations](#operations)
8. [Monitoring](#monitoring)
9. [Troubleshooting](#troubleshooting)
10. [Human Feedback Workflow](#human-feedback-workflow)

---

## Overview

The Precheck Processor is an intelligent application that:

- **Consumes** precheck events from Kafka topic `platformci_precheck_raw_results`
- **Analyzes** failed prechecks and error codes
- **Predicts** decisions using AI Neural Engine
- **Applies** organization-specific rules and policies
- **Tracks** comprehensive statistics and metrics
- **Learns** from human feedback to improve predictions
- **Persists** all data in MongoDB
- **Alerts** monitoring service on critical events

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     Kafka Topic                              │
│            platformci_precheck_raw_results                   │
└───────────────────────┬──────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────┐
│                 Precheck Processor                           │
│                                                              │
│  ┌────────────────┐    ┌─────────────────────────────┐     │
│  │ Kafka Consumer │───▶│ Event Processing Engine     │     │
│  └────────────────┘    └──────────┬──────────────────┘     │
│                                    │                         │
│                        ┌───────────┴─────────────┐           │
│                        │                         │           │
│            ┌───────────▼────────────┐  ┌────────▼──────────┐│
│            │ AI Engine Client       │  │ Org Rules Engine  ││
│            │ - Predictions          │  │ - Apply policies  ││
│            │ - Training feedback    │  │ - Milestones      ││
│            └───────────┬────────────┘  └────────┬──────────┘│
│                        │                         │           │
│                        └───────────┬─────────────┘           │
│                                    │                         │
│                        ┌───────────▼──────────────┐          │
│                        │ Statistics Tracker       │          │
│                        │ - Metrics aggregation    │          │
│                        └───────────┬──────────────┘          │
│                                    │                         │
│            ┌───────────────────────┴──────────────┐          │
│            │                                       │          │
│  ┌─────────▼──────────┐              ┌───────────▼────────┐ │
│  │ MongoDB Handler    │              │ Monitoring Client  │ │
│  │ - Events           │              │ - Alerts           │ │
│  │ - Predictions      │              │ - Metrics          │ │
│  │ - Statistics       │              │ - Events           │ │
│  │ - Feedback         │              └────────────────────┘ │
│  └────────────────────┘                                     │
└──────────────────────────────────────────────────────────────┘
```

## Prerequisites

### Required Services

1. **Kubernetes Cluster** (v1.20+)
   - With kubectl configured
   - Namespace created (or use `default`)

2. **Kafka Service**
   - Accessible at: `platci-kafdrop.idoc.intel.com:9092`
   - Topic: `platformci_precheck_raw_results`

3. **AI Neural Engine Service**
   - Deployed and accessible
   - Default: `http://ai-neural-engine-service:8000`

4. **Monitoring Service**
   - Deployed and accessible
   - Default: `http://monitoring-service:8003`

5. **MongoDB** (optional - can deploy with app)
   - Version 6.0+
   - Or use included mongodb.yaml

### Local Development Prerequisites

- Python 3.11+
- pip or conda
- Access to Kafka and other services
- MongoDB (can use Docker)

## Configuration

### Main Configuration File: `config/app_config.yaml`

```yaml
services:
  ai_neural_engine:
    url: "http://ai-neural-engine-service:8000"
    timeout: 30
  monitoring_service:
    url: "http://monitoring-service:8003"
    timeout: 10

kafka:
  bootstrap_servers: "platci-kafdrop.idoc.intel.com:9092"
  topic: "platformci_precheck_raw_results"
  group_id: "precheck_processor_group"
  
mongodb:
  url: "mongodb://mongodb-service:27017"
  database: "precheck_ai_db"
  
application:
  log_level: "INFO"  # DEBUG, INFO, WARNING, ERROR
```

### Organizational Rules: `config/org_decision_rules.yaml`

Configure organization-specific policies:

```yaml
rules:
  BATChk:
    intel:
      waiver_allowed: true
      escalation_required: false
      approver: "BA_TEAM"
      auto_decision: "approve"
      
  INFWCOSCHK:
    intel:
      waiver_allowed: true
      escalation_required: true
      auto_decision: "manual_review"
      severity_override:
        S1: "manual_review"
        S2: "approve_with_comment"
```

## Local Development

### Setup

```bash
# Clone repository
cd apps/precheck_processor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure services (edit config/app_config.yaml)
# Update URLs to point to your local/dev services
```

### Run Locally

```bash
# Set configuration path
export CONFIG_PATH=config/app_config.yaml

# Run the application
python app.py
```

### Run with Docker Locally

```bash
# Build image
docker build -t precheck-processor:dev .

# Run container
docker run -d \
  --name precheck-processor \
  -v $(pwd)/config:/app/config \
  -e CONFIG_PATH=/app/config/app_config.yaml \
  precheck-processor:dev

# View logs
docker logs -f precheck-processor
```

## Kubernetes Deployment

### Step 1: Prepare Configuration

Edit [k8s/configmap.yaml](k8s/configmap.yaml) with your service URLs:

```yaml
services:
  ai_neural_engine:
    url: "http://your-ai-service:8000"
  monitoring_service:
    url: "http://your-monitoring-service:8003"
```

### Step 2: Build and Push Docker Image

```bash
# Build
docker build -t your-registry/precheck-processor:v1.0 .

# Push to registry
docker push your-registry/precheck-processor:v1.0
```

### Step 3: Update Deployment

Edit [k8s/deployment.yaml](k8s/deployment.yaml):

```yaml
containers:
- name: precheck-processor
  image: your-registry/precheck-processor:v1.0
```

### Step 4: Deploy

#### Option A: Use deployment script

```bash
# Linux/Mac
chmod +x deploy.sh
./deploy.sh

# Windows PowerShell
.\deploy.ps1
```

#### Option B: Manual deployment

```bash
# Create namespace (if needed)
kubectl create namespace precheck

# Deploy MongoDB (if not already available)
kubectl apply -f k8s/mongodb.yaml

# Deploy Redis (for dynamic org rules caching)
kubectl apply -f k8s/redis.yaml

# Verify Redis is running
kubectl get pods -l app=redis
kubectl logs redis-0

# Deploy ConfigMap
kubectl apply -f k8s/configmap.yaml

# Deploy application
kubectl apply -f k8s/deployment.yaml

# Deploy service (exposes API)
kubectl apply -f k8s/service.yaml

# Deploy autoscaler
kubectl apply -f k8s/hpa.yaml

# Verify deployment
kubectl get pods -l app=precheck-processor
kubectl get svc precheck-processor-service
kubectl logs -f deployment/precheck-processor
```

### Step 5: Migrate Org Rules to MongoDB (First Time Only)

After deploying Redis and MongoDB, migrate the organizational rules:

```bash
# Port-forward to access the application pod
kubectl port-forward deployment/precheck-processor 8080:8080

# In another terminal, run the migration
python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml \
  --version v1_initial_migration

# Verify migration
python scripts/migrate_org_rules_to_mongodb.py view
```

Alternatively, if you have kubectl exec access:

```bash
# Get pod name
POD=$(kubectl get pod -l app=precheck-processor -o jsonpath="{.items[0].metadata.name}")

# Run migration inside pod
kubectl exec -it $POD -- python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml \
  --version v1_initial_migration
```

**Note**: After migration, org rules will be loaded from MongoDB with Redis caching. The YAML file serves as a fallback. See [DYNAMIC_ORG_RULES.md](DYNAMIC_ORG_RULES.md) for managing rules dynamically.

### Step 6: Access the API

```bash
# Get the service external IP/port
kubectl get svc precheck-processor-service

# Or use port-forward for local access
kubectl port-forward svc/precheck-processor-service 8080:8080

# Test API
curl http://localhost:8080/health
curl http://localhost:8080/docs  # Swagger UI
```

### Step 6: Verify Deployment

```bash
# Check pods
kubectl get pods -l app=precheck-processor

# Check logs
kubectl logs -f deployment/precheck-processor

# Check HPA
kubectl get hpa precheck-processor-hpa

# Check MongoDB
kubectl get pods -l app=mongodb
```

## Operations

### Viewing Logs

```bash
# Follow logs from all pods
kubectl logs -f deployment/precheck-processor

# View logs from specific pod
kubectl logs -f <pod-name>

# View last 100 lines
kubectl logs --tail=100 deployment/precheck-processor

# View logs with timestamps
kubectl logs --timestamps deployment/precheck-processor
```

### Using the API

#### Query Predictions

```bash
# Get predictions requiring manual review
curl http://localhost:8080/api/predictions?needs_review=true

# Get predictions without feedback (need human input)
curl http://localhost:8080/api/predictions?no_feedback=true&limit=100

# Get predictions by ingredient
curl http://localhost:8080/api/predictions?ingredient=GFX&limit=50

# Get specific prediction details
curl http://localhost:8080/api/predictions/550e8400-e29b-41d4-a716-446655440000
```

#### Submit Human Feedback

```bash
curl -X POST http://localhost:8080/api/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "john.doe@intel.com",
    "notes": "Reviewed - known non-blocking issue"
  }'
```

#### Query Events and Statistics

```bash
# Get processed events
curl http://localhost:8080/api/events?ingredient=GFX&limit=50

# Get event with all predictions
curl http://localhost:8080/api/events/event-guid-123

# Get current statistics
curl http://localhost:8080/api/statistics

# Get statistics history
curl http://localhost:8080/api/statistics/history?limit=10
```

See [API_EXAMPLES.md](API_EXAMPLES.md) for more examples.

### Managing Organizational Rules Dynamically

The system supports dynamic rule updates without pod restarts using MongoDB + Redis caching. See [DYNAMIC_ORG_RULES.md](DYNAMIC_ORG_RULES.md) for complete documentation.

#### Quick Operations

```bash
# View current rules
curl http://localhost:8080/api/org-rules

# Update organization thresholds (requires API key)
curl -X POST http://localhost:8080/api/org-rules/OrgA \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-admin-api-key" \
  -d '{
    "auto_approve_threshold": 0.95,
    "auto_reject_threshold": 0.15
  }'

# Force cache refresh for immediate effect
curl -X POST http://localhost:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-admin-api-key"

# View rule version history
curl http://localhost:8080/api/org-rules/versions \
  -H "X-API-Key: your-admin-api-key"
```

#### Migration and Management

```bash
# Migrate YAML rules to MongoDB (first time)
python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml

# View current active rules
python scripts/migrate_org_rules_to_mongodb.py view

# List all rule versions
python scripts/migrate_org_rules_to_mongodb.py list
```

**Benefits:**
- ✅ Update rules without pod restart
- ✅ 30-minute cache (configurable)
- ✅ Version history for rollback
- ✅ API-driven for automation
- ✅ Fallback to YAML for resilience

See [ORG_RULES_QUICK_REFERENCE.md](ORG_RULES_QUICK_REFERENCE.md) for quick commands.

### Scaling

```bash
# Manual scaling
kubectl scale deployment precheck-processor --replicas=5

# Check HPA status
kubectl get hpa precheck-processor-hpa

# Describe HPA
kubectl describe hpa precheck-processor-hpa
```

### Updating Configuration

```bash
# Edit ConfigMap
kubectl edit configmap precheck-processor-config

# Or update from file
kubectl apply -f k8s/configmap.yaml

# Restart pods to pick up new config
kubectl rollout restart deployment/precheck-processor
```

### Database Operations

```bash
# Connect to MongoDB
kubectl exec -it <mongodb-pod> -- mongosh

# Use database
use precheck_ai_db

# View collections
show collections

# Query processed events
db.processed_events.find().limit(10)

# Query predictions
db.predictions.find({feedback_submitted: false}).limit(10)

# View statistics
db.statistics.find().sort({period_end: -1}).limit(5)
```

## Monitoring

### Key Metrics

The application tracks:

- **Events Processed**: Total events consumed from Kafka
- **Failures Analyzed**: Number of failed prechecks analyzed
- **Predictions Requested**: AI predictions requested
- **Predictions Succeeded**: Successful AI predictions
- **Predictions Failed**: Failed AI predictions (fallback to manual)
- **Predictions Accepted**: Human accepted AI decision
- **Predictions Rejected**: Human rejected AI decision
- **Training Feedbacks**: Feedbacks submitted to AI
- **Org Decisions Applied**: Organization rules applied
- **Manual Reviews Required**: Cases requiring human review
- **Average Confidence**: Average AI confidence score
- **Success Rate**: Prediction acceptance rate

### Statistics Aggregation

Statistics are aggregated every 60 seconds (configurable) and:
- Saved to MongoDB
- Sent to monitoring service
- Logged to console

### Alerts

The application sends alerts for:
- AI service unavailable
- Kafka connection issues
- Database errors
- Critical prediction failures
- Org decision overrides

## Troubleshooting

### Common Issues

#### 1. Kafka Connection Failed

```bash
# Check Kafka connectivity
kubectl exec -it <pod-name> -- ping platci-kafdrop.idoc.intel.com

# Check Kafka configuration
kubectl get configmap precheck-processor-config -o yaml

# View logs for Kafka errors
kubectl logs <pod-name> | grep -i kafka
```

#### 2. MongoDB Connection Issues

```bash
# Check MongoDB pod
kubectl get pods -l app=mongodb

# Check MongoDB logs
kubectl logs <mongodb-pod>

# Test connection
kubectl exec -it <processor-pod> -- python -c "from pymongo import MongoClient; print(MongoClient('mongodb://mongodb-service:27017').server_info())"
```

#### 3. AI Service Not Responding

```bash
# Check AI service
kubectl get pods -l app=ai-neural-engine

# Test AI service endpoint
kubectl exec -it <processor-pod> -- curl http://ai-neural-engine-service:8000/health

# View AI-related errors in logs
kubectl logs <pod-name> | grep -i "ai prediction"
```

#### 4. High Memory Usage

```bash
# Check resource usage
kubectl top pods -l app=precheck-processor

# Adjust resource limits in deployment.yaml
resources:
  limits:
    memory: "4Gi"  # Increase if needed

# Apply changes
kubectl apply -f k8s/deployment.yaml
```

#### 5. Pods Crashing

```bash
# View pod events
kubectl describe pod <pod-name>

# Check previous logs
kubectl logs <pod-name> --previous

# Check resource constraints
kubectl get hpa precheck-processor-hpa
```

### Debug Mode

Enable debug logging:

```bash
# Edit ConfigMap
kubectl edit configmap precheck-processor-config

# Change log_level to DEBUG
application:
  log_level: "DEBUG"

# Restart pods
kubectl rollout restart deployment/precheck-processor
```

## Human Feedback Workflow

### When AI Cannot Predict

When AI responds with:
```json
{
  "decision": "REQUIRE_MANUAL_REVIEW",
  "confidence": 0.0,
  "explanation": "Insufficient data to make prediction"
}
```

A human review is required.

### Submitting Feedback

#### Option 1: Via API (future enhancement)

```python
POST /api/feedback
{
  "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
  "human_decision": "AUTO_APPROVE",
  "user": "john.doe@intel.com",
  "notes": "Known issue, safe to approve"
}
```

#### Option 2: Direct to database

```javascript
db.training_feedback.insert({
  feedback_id: UUID(),
  prediction_id: "550e8400-e29b-41d4-a716-446655440000",
  actual_decision: "AUTO_APPROVE",
  feedback_type: "accepted",
  user: "john.doe@intel.com",
  notes: "Reviewed and approved",
  created_at: new Date()
})
```

#### Option 3: Python script

```python
from app import PrecheckProcessor

processor = PrecheckProcessor()
processor.submit_human_feedback(
    prediction_id="550e8400-e29b-41d4-a716-446655440000",
    human_decision="AUTO_APPROVE",
    user="john.doe@intel.com",
    notes="Known issue for this milestone"
)
```

### Feedback Types

- **Accepted**: AI prediction matches human decision
- **Rejected**: Human decision is opposite of AI
- **Modified**: Human makes different decision

### Training Loop

1. Human reviews case requiring manual review
2. Human makes decision (approve/reject)
3. Feedback submitted to system
4. System saves feedback to database
5. System submits feedback to AI Neural Engine
6. AI learns from feedback
7. Future similar cases benefit from learning

---

## Best Practices

1. **Monitoring**: Regularly review statistics and metrics
2. **Feedback**: Provide timely human feedback for learning
3. **Configuration**: Keep org rules up to date
4. **Scaling**: Monitor load and adjust HPA settings
5. **Database**: Regular backups of MongoDB
6. **Logs**: Set appropriate log levels (INFO in prod, DEBUG for troubleshooting)
7. **Updates**: Use rolling updates for zero downtime

## Support

For issues or questions:
- Check logs first
- Review troubleshooting section
- Check MongoDB for data consistency
- Contact AI Platform Team

---

**Version**: 1.0.0  
**Last Updated**: 2026-01-27
