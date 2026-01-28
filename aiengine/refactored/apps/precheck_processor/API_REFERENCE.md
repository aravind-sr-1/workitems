# API Reference

The Precheck Processor exposes a REST API for querying AI predictions and submitting human feedback.

## Base URL

- Local: `http://localhost:8080`
- Kubernetes: `http://<service-external-ip>:8080`
- Internal: `http://precheck-processor-service:8080`

## Interactive Documentation

- **Swagger UI**: `/docs` - Interactive API documentation
- **ReDoc**: `/redoc` - Alternative API documentation

## Authentication

Currently, the API does not require authentication. Consider adding authentication in production environments.

---

## Endpoints

### Health & Status

#### `GET /`
Root endpoint with basic info.

**Response:**
```json
{
  "status": "running",
  "version": "1.0.0",
  "timestamp": "2026-01-27T10:30:00.000000"
}
```

#### `GET /health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-01-27T10:30:00.000000"
}
```

---

### Predictions

#### `GET /api/predictions`
Get list of predictions with optional filters.

**Query Parameters:**
- `limit` (integer, optional): Maximum number of predictions (1-500, default: 50)
- `ingredient` (string, optional): Filter by ingredient name
- `precheck_name` (string, optional): Filter by precheck name
- `decision` (string, optional): Filter by decision (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)
- `needs_review` (boolean, optional): Filter predictions requiring manual review
- `no_feedback` (boolean, optional): Filter predictions without human feedback

**Example Requests:**
```bash
# Get predictions needing review
curl "http://localhost:8080/api/predictions?needs_review=true&limit=100"

# Get predictions without feedback
curl "http://localhost:8080/api/predictions?no_feedback=true"

# Get predictions for GFX ingredient
curl "http://localhost:8080/api/predictions?ingredient=GFX"

# Get all AUTO_REJECT decisions
curl "http://localhost:8080/api/predictions?decision=AUTO_REJECT"
```

**Response:**
```json
[
  {
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "event_guid": "event-123",
    "precheck_name": "ClangCheck",
    "ingredient": "GFX",
    "error_code": "ERR-001",
    "severity": "CRITICAL",
    "decision": "REQUIRE_MANUAL_REVIEW",
    "confidence": 0.65,
    "explanation": "Similar errors seen in 12 past builds...",
    "risk_level": "MEDIUM",
    "risk_score": 0.65,
    "created_at": "2026-01-27T10:00:00",
    "org_decision": null,
    "human_feedback": null
  }
]
```

#### `GET /api/predictions/{prediction_id}`
Get specific prediction by ID.

**Path Parameters:**
- `prediction_id` (string, required): The prediction ID

**Example Request:**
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
  "explanation": "Similar errors seen in 12 past builds...",
  "risk_level": "MEDIUM",
  "risk_score": 0.65,
  "created_at": "2026-01-27T10:00:00",
  "org_decision": {
    "decision": "REQUIRE_MANUAL_REVIEW",
    "reason": "Critical severity requires manual review"
  },
  "human_feedback": null
}
```

**Error Responses:**
- `404 Not Found`: Prediction not found
- `500 Internal Server Error`: Server error

---

### Events

#### `GET /api/events`
Get list of processed events.

**Query Parameters:**
- `limit` (integer, optional): Maximum number of events (1-500, default: 50)
- `ingredient` (string, optional): Filter by ingredient name
- `precheck_name` (string, optional): Filter by precheck name

**Example Requests:**
```bash
# Get recent events
curl "http://localhost:8080/api/events?limit=20"

# Get events for GFX
curl "http://localhost:8080/api/events?ingredient=GFX"

# Get ClangCheck events
curl "http://localhost:8080/api/events?precheck_name=ClangCheck"
```

**Response:**
```json
[
  {
    "event_guid": "event-123",
    "task_guid": "task-456",
    "ingredient": "GFX",
    "version": "1.2.3",
    "precheck_name": "ClangCheck",
    "result": "FAILED",
    "severity": "CRITICAL",
    "message": "Compilation failed with 3 errors",
    "processed_at": "2026-01-27T10:00:00",
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "ai_decision": "REQUIRE_MANUAL_REVIEW",
    "final_decision": "REQUIRE_MANUAL_REVIEW",
    "confidence": 0.65
  }
]
```

#### `GET /api/events/{event_guid}`
Get specific event with all its predictions.

**Path Parameters:**
- `event_guid` (string, required): The event GUID

**Example Request:**
```bash
curl "http://localhost:8080/api/events/event-123"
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
      "confidence": 0.65,
      ...
    }
  ],
  "prediction_count": 1
}
```

---

### Human Feedback

#### `POST /api/feedback`
Submit human feedback for a prediction.

This is the primary endpoint for the human-in-the-loop learning system. When humans review AI predictions and make decisions, they submit feedback through this endpoint. The feedback is then used to train and improve the AI model.

**Request Body:**
```json
{
  "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
  "human_decision": "AUTO_APPROVE",
  "user": "john.doe@intel.com",
  "notes": "Reviewed - known non-blocking issue for this milestone"
}
```

**Fields:**
- `prediction_id` (string, required): ID of the prediction to provide feedback for
- `human_decision` (string, required): Human's decision - must be one of:
  - `AUTO_APPROVE`: Approve the change/build
  - `AUTO_REJECT`: Reject the change/build
  - `REQUIRE_MANUAL_REVIEW`: Still requires manual review
- `user` (string, optional): Email or ID of the user making the decision
- `notes` (string, optional): Additional comments or reasoning

**Example Requests:**

```bash
# Approve a prediction
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "john.doe@intel.com",
    "notes": "Reviewed - known non-blocking issue"
  }'

# Reject a prediction
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "abc-123-def",
    "human_decision": "AUTO_REJECT",
    "user": "jane.smith@intel.com",
    "notes": "Critical security vulnerability detected"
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

**Error Responses:**
- `400 Bad Request`: Invalid request data
- `404 Not Found`: Prediction not found
- `500 Internal Server Error`: Server error

---

### Statistics

#### `GET /api/statistics`
Get current statistics.

**Example Request:**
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

#### `GET /api/statistics/history`
Get historical statistics.

**Query Parameters:**
- `limit` (integer, optional): Number of historical records (1-100, default: 10)

**Example Request:**
```bash
curl "http://localhost:8080/api/statistics/history?limit=5"
```

**Response:**
```json
[
  {
    "total_events_processed": 1250,
    "total_failures_analyzed": 450,
    ...
  },
  {
    "total_events_processed": 1100,
    "total_failures_analyzed": 400,
    ...
  }
]
```

---

## Common Workflows

### 1. Review Predictions Needing Feedback

```bash
# Step 1: Get predictions without feedback
curl "http://localhost:8080/api/predictions?no_feedback=true&limit=50"

# Step 2: Get details of a specific prediction
curl "http://localhost:8080/api/predictions/550e8400-e29b-41d4-a716-446655440000"

# Step 3: Submit feedback
curl -X POST "http://localhost:8080/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "reviewer@intel.com",
    "notes": "Approved after review"
  }'
```

### 2. Monitor Predictions Requiring Manual Review

```bash
# Get all predictions requiring manual review
curl "http://localhost:8080/api/predictions?needs_review=true"

# Filter by ingredient
curl "http://localhost:8080/api/predictions?needs_review=true&ingredient=GFX"
```

### 3. Track Event Processing

```bash
# Get recent events
curl "http://localhost:8080/api/events?limit=20"

# Get event with all predictions
curl "http://localhost:8080/api/events/event-123"

# Get statistics
curl "http://localhost:8080/api/statistics"
```

---

## Python Client Example

```python
import requests

class PrecheckProcessorClient:
    def __init__(self, base_url="http://localhost:8080"):
        self.base_url = base_url
    
    def get_predictions_needing_feedback(self, limit=50):
        """Get predictions without human feedback."""
        response = requests.get(
            f"{self.base_url}/api/predictions",
            params={"no_feedback": True, "limit": limit}
        )
        response.raise_for_status()
        return response.json()
    
    def get_prediction(self, prediction_id):
        """Get specific prediction details."""
        response = requests.get(
            f"{self.base_url}/api/predictions/{prediction_id}"
        )
        response.raise_for_status()
        return response.json()
    
    def submit_feedback(self, prediction_id, decision, user=None, notes=None):
        """Submit human feedback for a prediction."""
        data = {
            "prediction_id": prediction_id,
            "human_decision": decision
        }
        if user:
            data["user"] = user
        if notes:
            data["notes"] = notes
        
        response = requests.post(
            f"{self.base_url}/api/feedback",
            json=data
        )
        response.raise_for_status()
        return response.json()
    
    def get_statistics(self):
        """Get current statistics."""
        response = requests.get(f"{self.base_url}/api/statistics")
        response.raise_for_status()
        return response.json()

# Usage
client = PrecheckProcessorClient()

# Get predictions needing review
predictions = client.get_predictions_needing_feedback()

# Review and submit feedback
for pred in predictions:
    # ... review logic ...
    client.submit_feedback(
        prediction_id=pred["prediction_id"],
        decision="AUTO_APPROVE",
        user="reviewer@intel.com",
        notes="Reviewed and approved"
    )

# Check statistics
stats = client.get_statistics()
print(f"Success rate: {stats['success_rate']:.2%}")
```

---

## Error Handling

All endpoints return standard HTTP status codes:

- `200 OK`: Request successful
- `400 Bad Request`: Invalid request parameters or body
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

Error responses include a detail message:

```json
{
  "detail": "Prediction 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

---

## Rate Limiting

Currently, no rate limiting is enforced. Consider implementing rate limiting in production environments.

---

## CORS

CORS is not configured by default. If you need to access the API from web browsers, configure CORS in the FastAPI application.

---

## Best Practices

1. **Pagination**: Use the `limit` parameter to control response sizes
2. **Filtering**: Use query parameters to filter results and reduce network traffic
3. **Error Handling**: Always check HTTP status codes and handle errors appropriately
4. **Feedback Loop**: Submit feedback regularly to improve AI accuracy
5. **Monitoring**: Track statistics to understand system performance
6. **Authentication**: Implement authentication in production environments
7. **User Tracking**: Always include the `user` field when submitting feedback for audit trails
