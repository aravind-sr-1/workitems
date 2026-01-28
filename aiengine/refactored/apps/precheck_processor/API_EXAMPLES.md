# API Examples

## Base URL
```
http://localhost:8080              # Local development
http://precheck-processor-service:8080  # Kubernetes internal
```

## Authentication
Currently no authentication required. Consider adding in production.

---

## Health Check

```bash
# Check if service is running
curl http://localhost:8080/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-01-27T10:30:00"
}
```

---

## Query Predictions

### Get predictions requiring manual review
```bash
curl "http://localhost:8080/api/predictions?needs_review=true&limit=100"
```

### Get predictions without human feedback
```bash
curl "http://localhost:8080/api/predictions?no_feedback=true&limit=50"
```

### Get predictions for specific ingredient
```bash
curl "http://localhost:8080/api/predictions?ingredient=GFX&limit=50"
```

### Get predictions for specific precheck
```bash
curl "http://localhost:8080/api/predictions?precheck_name=ClangCheck&limit=50"
```

### Get predictions by decision type
```bash
# Get all auto-approved predictions
curl "http://localhost:8080/api/predictions?decision=AUTO_APPROVE"

# Get all auto-rejected predictions
curl "http://localhost:8080/api/predictions?decision=AUTO_REJECT"

# Get all requiring manual review
curl "http://localhost:8080/api/predictions?decision=REQUIRE_MANUAL_REVIEW"
```

### Combine multiple filters
```bash
curl "http://localhost:8080/api/predictions?ingredient=GFX&needs_review=true&limit=20"
```

---

## Get Specific Prediction

```bash
curl "http://localhost:8080/api/predictions/550e8400-e29b-41d4-a716-446655440000"
```

**Response:**
```json
{
  "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_guid": "event-123",
  "precheck_name": "ClangCheck",
  "ingredient": "GFX",
  "error_code": "ERR-001",
  "severity": "CRITICAL",
  "decision": "REQUIRE_MANUAL_REVIEW",
  "confidence": 0.65,
  "explanation": "AI prediction based on model v1.0.0",
  "risk_level": "MEDIUM",
  "risk_score": 0.35,
  "created_at": "2026-01-27T10:00:00",
  "org_decision": null,
  "human_feedback": null
}
```

---

## Submit Human Feedback

### Example 1: Approve a prediction
```bash
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "john.doe@intel.com",
    "notes": "Reviewed - known non-blocking issue for this milestone"
  }'
```

### Example 2: Reject a prediction
```bash
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "abc-123-def",
    "human_decision": "AUTO_REJECT",
    "user": "jane.smith@intel.com",
    "notes": "Critical security vulnerability detected"
  }'
```

### Example 3: Still requires manual review
```bash
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "xyz-789",
    "human_decision": "REQUIRE_MANUAL_REVIEW",
    "user": "reviewer@intel.com",
    "notes": "Need more information before making final decision"
  }'
```

**Success Response:**
```json
{
  "success": true,
  "message": "Feedback submitted successfully",
  "feedback_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## Query Events

### Get recent processed events
```bash
curl "http://localhost:8080/api/events?limit=50"
```

### Filter events by ingredient
```bash
curl "http://localhost:8080/api/events?ingredient=GFX&limit=50"
```

### Filter events by precheck
```bash
curl "http://localhost:8080/api/events?precheck_name=ClangCheck&limit=50"
```

---

## Get Event with Predictions

```bash
curl "http://localhost:8080/api/events/event-guid-123"
```

**Response:**
```json
{
  "event": {
    "event_guid": "event-123",
    "task_guid": "task-456",
    "ingredient": "GFX",
    "version": "1.2.3",
    "precheck_name": "ClangCheck",
    "result": "FAILED",
    "severity": "CRITICAL",
    "message": "Compilation failed with 3 errors",
    "processed_at": "2026-01-27T10:00:00",
    "ai_decision": "REQUIRE_MANUAL_REVIEW",
    "final_decision": "REQUIRE_MANUAL_REVIEW",
    "confidence": 0.65
  },
  "predictions": [
    {
      "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
      "error_code": "ERR-001",
      "decision": "REQUIRE_MANUAL_REVIEW",
      "confidence": 0.65
    }
  ],
  "prediction_count": 1
}
```

---

## Get Statistics

### Current statistics
```bash
curl "http://localhost:8080/api/statistics"
```

**Response:**
```json
{
  "total_events_processed": 1250,
  "total_failures_analyzed": 450,
  "predictions_requested": 450,
  "predictions_succeeded": 445,
  "predictions_failed": 5,
  "predictions_accepted": 320,
  "predictions_rejected": 80,
  "predictions_modified": 45,
  "training_feedbacks_submitted": 180,
  "org_decisions_applied": 125,
  "manual_reviews_required": 50,
  "avg_confidence": 0.78,
  "success_rate": 0.98,
  "by_ingredient": {
    "GFX": 150,
    "CPU": 120,
    "Platform": 180
  },
  "by_precheck": {
    "ClangCheck": 200,
    "UnitTests": 150,
    "SecurityScan": 100
  },
  "by_severity": {
    "CRITICAL": 50,
    "HIGH": 150,
    "MEDIUM": 200,
    "LOW": 50
  },
  "by_decision": {
    "AUTO_APPROVE": 320,
    "AUTO_REJECT": 80,
    "REQUIRE_MANUAL_REVIEW": 50
  }
}
```

### Historical statistics
```bash
curl "http://localhost:8080/api/statistics/history?limit=10"
```

---

## Python Examples

### Complete Workflow Example
```python
import requests

api_base = "http://localhost:8080"

# Step 1: Get predictions needing review
response = requests.get(f"{api_base}/api/predictions?no_feedback=true&limit=10")
predictions = response.json()

print(f"Found {len(predictions)} predictions needing review")

# Step 2: Review first prediction
if predictions:
    pred = predictions[0]
    print(f"Reviewing: {pred['precheck_name']} - {pred['error_code']}")
    print(f"AI Decision: {pred['decision']} ({pred['confidence']:.2%} confidence)")
    
    # Step 3: Get full context
    event_response = requests.get(f"{api_base}/api/events/{pred['event_guid']}")
    event_data = event_response.json()
    print(f"Event has {event_data['prediction_count']} predictions")
    
    # Step 4: Submit feedback
    feedback = {
        "prediction_id": pred['prediction_id'],
        "human_decision": "AUTO_APPROVE",
        "user": "reviewer@intel.com",
        "notes": "Reviewed and approved"
    }
    
    feedback_response = requests.post(f"{api_base}/api/feedback", json=feedback)
    print(f"Feedback result: {feedback_response.json()}")
```

### Batch Review Script
```python
import requests

api_base = "http://localhost:8080"

def review_pending_predictions():
    """Review all pending predictions."""
    response = requests.get(f"{api_base}/api/predictions?no_feedback=true&limit=100")
    predictions = response.json()
    
    for pred in predictions:
        # Apply your review logic here
        decision = "AUTO_APPROVE"  # or your logic
        
        feedback = {
            "prediction_id": pred['prediction_id'],
            "human_decision": decision,
            "user": "batch-reviewer@intel.com",
            "notes": f"Auto-reviewed: {pred['precheck_name']}"
        }
        
        requests.post(f"{api_base}/api/feedback", json=feedback)
    
    print(f"Reviewed {len(predictions)} predictions")

review_pending_predictions()
```

### Statistics Dashboard
```python
import requests
import time

api_base = "http://localhost:8080"

def print_dashboard():
    """Print real-time statistics dashboard."""
    while True:
        response = requests.get(f"{api_base}/api/statistics")
        stats = response.json()
        
        print("\n" + "="*60)
        print("PRECHECK PROCESSOR DASHBOARD")
        print("="*60)
        print(f"Events Processed: {stats['total_events_processed']}")
        print(f"Success Rate: {stats['success_rate']:.2%}")
        print(f"Avg Confidence: {stats['avg_confidence']:.2%}")
        print(f"Pending Reviews: {stats['manual_reviews_required']}")
        print("\nBy Ingredient:")
        for ing, count in stats['by_ingredient'].items():
            print(f"  {ing}: {count}")
        print("="*60)
        
        time.sleep(30)  # Update every 30 seconds

print_dashboard()
```

---

## Interactive Documentation

Visit these URLs when the server is running:

- **Swagger UI**: http://localhost:8080/docs
- **ReDoc**: http://localhost:8080/redoc

These provide interactive API testing and complete documentation.

---

## Kubernetes Examples

### Port Forward
```bash
# Forward service port to localhost
kubectl port-forward svc/precheck-processor-service 8080:8080

# Then use localhost examples above
curl http://localhost:8080/health
```

### Direct Service Call (from within cluster)
```bash
# From another pod in the same cluster
curl http://precheck-processor-service:8080/api/statistics
```

### External Access (if LoadBalancer configured)
```bash
# Get external IP
kubectl get svc precheck-processor-service

# Use external IP
curl http://<EXTERNAL-IP>:8080/api/predictions?limit=10
```

---

## Testing with curl

### Save to file
```bash
# Save predictions to JSON file
curl "http://localhost:8080/api/predictions?limit=100" > predictions.json
```

### Pretty print
```bash
# Use jq for formatted output
curl -s "http://localhost:8080/api/statistics" | jq .
```

### Verbose output
```bash
# See headers and request details
curl -v "http://localhost:8080/health"
```

---

## Error Handling

### 404 - Not Found
```bash
curl "http://localhost:8080/api/predictions/invalid-id"
```
```json
{
  "detail": "Prediction invalid-id not found"
}
```

### 400 - Bad Request
```bash
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{"prediction_id": "abc"}'
```
```json
{
  "detail": [
    {
      "loc": ["body", "human_decision"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### 500 - Server Error
```json
{
  "detail": "Internal server error message"
}
