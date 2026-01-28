# Precheck Processor - Quick Reference

## Quick Commands

### Deployment
```bash
# Deploy everything
kubectl apply -f k8s/

# Deploy specific components
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/mongodb.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/hpa.yaml
```

### Monitoring
```bash
# View logs
kubectl logs -f deployment/precheck-processor

# View all pods
kubectl get pods -l app=precheck-processor

# View HPA status
kubectl get hpa

# View resource usage
kubectl top pods -l app=precheck-processor
```

### Scaling
```bash
# Manual scale
kubectl scale deployment precheck-processor --replicas=5

# View autoscaler
kubectl describe hpa precheck-processor-hpa
```

### Configuration
```bash
# Edit config
kubectl edit configmap precheck-processor-config

# Restart after config change
kubectl rollout restart deployment/precheck-processor

# View current config
kubectl get configmap precheck-processor-config -o yaml
```

### Database Access
```bash
# Connect to MongoDB
kubectl exec -it <mongodb-pod> -- mongosh

# In mongosh:
use precheck_ai_db
show collections
db.processed_events.find().limit(5)
db.predictions.find({feedback_submitted: false}).limit(10)
db.statistics.find().sort({period_end: -1}).limit(5)
```

### Debugging
```bash
# Describe pod
kubectl describe pod <pod-name>

# View events
kubectl get events --sort-by='.lastTimestamp'

# View previous logs (if pod crashed)
kubectl logs <pod-name> --previous

# Shell into pod
kubectl exec -it <pod-name> -- /bin/bash
```

## Event Structure

### Input Event (from Kafka)
```json
{
  "message_guid": "c4835a76-1474-42a8-8ae0-4a32ee9fcdc3",
  "precheck_task_guid": "59d8df16-985c-4581-bc3c-6b97d5803075",
  "ingredient": "GFX",
  "version": "prod-hini-releases_25ww46...",
  "precheck_raw_result": [
    {
      "precheck_name": "INFWCOSCHK",
      "result": "failure",
      "severity": "S1",
      "error_codes": [
        {
          "error": "0x00100C0100000001",
          "severity": "0x01",
          "description": "Driver is non-universal",
          "message": "InfVerif found issues",
          "file": "C:\\path\\to\\file.inf"
        }
      ]
    }
  ]
}
```

### AI Prediction Response
```json
{
  "decision": "REQUIRE_MANUAL_REVIEW",
  "confidence": 0.85,
  "explanation": "Based on historical data...",
  "risk_level": "MEDIUM",
  "risk_score": 0.5,
  "metadata": {
    "similar_cases": 15,
    "pattern_match": true
  }
}
```

### Org Decision
```json
{
  "has_org_decision": true,
  "organization": "intel",
  "waiver_allowed": true,
  "escalation_required": true,
  "approver": "DRIVER_TEAM",
  "auto_decision": "manual_review",
  "notes": "Driver team must review"
}
```

## Decision Types

- `AUTO_APPROVE` - Automatically approved
- `AUTO_REJECT` - Automatically rejected
- `REQUIRE_MANUAL_REVIEW` - Needs human review
- `APPROVE_WITH_COMMENT` - Approved with notes

## Statistics Fields

```python
{
  'total_events_processed': int,
  'total_failures_analyzed': int,
  'predictions_requested': int,
  'predictions_succeeded': int,
  'predictions_failed': int,
  'predictions_accepted': int,
  'predictions_rejected': int,
  'predictions_modified': int,
  'training_feedbacks_submitted': int,
  'org_decisions_applied': int,
  'manual_reviews_required': int,
  'avg_confidence': float,
  'success_rate': float,
  'by_ingredient': dict,
  'by_precheck': dict,
  'by_severity': dict,
  'by_decision': dict
}
```

## MongoDB Collections

1. **processed_events** - All processed precheck events
2. **predictions** - AI predictions for failures
3. **statistics** - Aggregated statistics
4. **training_feedback** - Human feedback for training

## Environment Variables

```bash
CONFIG_PATH=/app/config/app_config.yaml
PYTHONUNBUFFERED=1
```

## Health Checks

```bash
# Check Kafka connectivity
kubectl exec -it <pod> -- python -c "from kafka import KafkaConsumer; print('OK')"

# Check MongoDB connectivity
kubectl exec -it <pod> -- python -c "from pymongo import MongoClient; print(MongoClient('mongodb://mongodb-service:27017').server_info())"

# Check AI service
kubectl exec -it <pod> -- curl http://ai-neural-engine-service:8000/health
```

## Common Queries

### Find recent failures
```javascript
db.processed_events.find({
  result: "failure",
  processed_at: {$gte: ISODate("2026-01-27")}
}).sort({processed_at: -1}).limit(10)
```

### Find predictions needing feedback
```javascript
db.predictions.find({
  decision: "REQUIRE_MANUAL_REVIEW",
  human_feedback: null
}).sort({created_at: -1})
```

### Calculate success rate
```javascript
db.predictions.aggregate([
  {$match: {feedback_submitted: true}},
  {$group: {
    _id: null,
    total: {$sum: 1},
    accepted: {$sum: {$cond: ["$human_feedback.accepted", 1, 0]}}
  }},
  {$project: {
    success_rate: {$divide: ["$accepted", "$total"]}
  }}
])
```

## Troubleshooting Quick Fixes

### Issue: Pods not starting
```bash
kubectl describe pod <pod-name>
kubectl logs <pod-name>
# Check resource limits and image availability
```

### Issue: High memory usage
```bash
# Increase memory limits
kubectl edit deployment precheck-processor
# Change limits.memory to higher value
```

### Issue: Kafka connection timeout
```bash
# Check Kafka accessibility
kubectl exec -it <pod> -- ping platci-kafdrop.idoc.intel.com
# Verify bootstrap_servers in config
```

### Issue: MongoDB connection failed
```bash
# Check MongoDB pod
kubectl get pods -l app=mongodb
# Restart MongoDB if needed
kubectl delete pod <mongodb-pod>
```

## Performance Tuning

### Kafka Consumer
```yaml
kafka:
  max_poll_records: 10      # Process 10 events at once
  session_timeout_ms: 30000 # 30 second timeout
```

### Statistics
```yaml
statistics:
  aggregation_interval_seconds: 60  # Aggregate every 60s
```

### Resources
```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "500m"
  limits:
    memory: "2Gi"
    cpu: "2000m"
```

### HPA
```yaml
minReplicas: 2
maxReplicas: 10
metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        averageUtilization: 70
```

## Support Contacts

- **AI Platform Team**: ai-platform@intel.com
- **Documentation**: See README.md and DEPLOYMENT_GUIDE.md
- **Issue Tracking**: [Your issue tracker URL]
