# API Endpoint Updates

## Summary

Updated the Precheck Processor client libraries to use the correct API endpoints from the Core AI Engine and Monitoring services.

## Date
January 27, 2026

---

## AI Engine Client Updates

### File: `clients/ai_engine_client.py`

#### 1. Prediction Endpoint
**Before:** `/api/neural/predict` (404 error)  
**After:** `/api/v1/predict`

**Payload Changes:**
- Wrapped error details in the expected core API format
- Added required fields: `task_id`, `domain`, `task_type`
- Moved error details into `input_data` object

**Response Transformation:**
- Core API returns: `{task_id, prediction, confidence, execution_time, model_version}`
- Transformed to: `{decision, confidence, explanation, risk_level, risk_score, metadata}`

#### 2. Training Feedback Endpoint
**Before:** `/api/neural/train/feedback` (404 error)  
**After:** `/api/v1/learn`

**Payload Changes:**
- Changed from prediction-specific format to generic learning format
- Renamed fields: `actual_decision` → `ground_truth`
- Added required fields: `task_id`, `domain`, `input_data`, `prediction`, `feedback`

#### 3. Stats Endpoint
**Before:** `/api/neural/stats`  
**After:** `/api/v1/stats`

#### New Helper Methods Added

```python
def _map_prediction_to_decision(prediction: List[float]) -> str:
    """Map neural network output to decision string"""
    # Maps prediction array to AUTO_APPROVE, AUTO_REJECT, or REQUIRE_MANUAL_REVIEW
    
def _calculate_risk_level(confidence: float) -> str:
    """Calculate risk level from confidence score"""
    # Returns LOW, MEDIUM, or HIGH
```

---

## Monitoring Client Updates

### File: `clients/monitoring_client.py`

The Monitoring service uses a generic `/api/v1/metrics/record` endpoint for all metrics/events/alerts. Updated all client methods to use this unified endpoint.

#### 1. Send Alert
**Before:** `/api/alerts` (404 error)  
**After:** `/api/v1/metrics/record`

**New Format:**
```python
{
    'service': 'precheck-processor',
    'metric_type': 'error',
    'value': 1,
    'metadata': {
        'alert_type': alert_type,
        'severity': severity,
        'message': message,
        'details': details,
        'timestamp': timestamp
    }
}
```

#### 2. Send Metrics
**Before:** `/api/metrics` (404 error)  
**After:** `/api/v1/metrics/record`

**New Format:**
```python
{
    'service': 'precheck-processor',
    'metric_type': 'request',
    'value': 1,
    'metadata': {
        'metrics': metrics,
        'timestamp': timestamp
    }
}
```

#### 3. Send Event
**Before:** `/api/events` (404 error)  
**After:** `/api/v1/metrics/record`

**New Format:**
```python
{
    'service': 'precheck-processor',
    'metric_type': 'prediction',
    'value': confidence_value,
    'metadata': {
        'event_type': event_type,
        'event_data': event_data,
        'timestamp': timestamp
    }
}
```

---

## Core API Structure (Reference)

### From `core/api.py`:

```python
# API prefix: /api/v1

Endpoints:
- POST /api/v1/predict       # Make predictions
- POST /api/v1/learn         # Submit learning/feedback
- GET  /api/v1/stats         # Get model statistics
- GET  /api/v1/health        # Health check
- POST /api/v1/model/save    # Save model
- POST /api/v1/model/load    # Load model
```

### Prediction Request Format:
```python
{
    "task_id": "string",           # Required
    "domain": "string",            # Optional, default: "generic"
    "task_type": "string",         # Optional, default: "classification"
    "input_data": {}               # Required - any JSON object
}
```

### Prediction Response Format:
```python
{
    "task_id": "string",
    "prediction": [float],         # Array of prediction values
    "confidence": float,           # Confidence score (0-1)
    "execution_time": float,       # Execution time in seconds
    "model_version": "string"      # Model version identifier
}
```

### Learning Request Format:
```python
{
    "task_id": "string",           # Required
    "domain": "string",            # Optional
    "input_data": {},              # Required
    "prediction": [],              # Optional - previous prediction
    "ground_truth": any,           # Optional - correct answer
    "feedback": {}                 # Optional - user feedback
}
```

---

## Monitoring API Structure (Reference)

### From `monitoring/api.py`:

```python
# API prefix: /api/v1

Endpoints:
- POST /api/v1/metrics/record    # Record any metric/event/alert
- GET  /api/v1/metrics/summary   # Get metrics summary
- GET  /api/v1/health            # Health check
- GET  /api/v1/alerts            # Get active alerts
```

### Metrics Record Format:
```python
{
    "service": "string",           # Service name (e.g., "precheck-processor")
    "metric_type": "string",       # Type: "request", "error", "latency", "prediction"
    "value": number,               # Metric value
    "metadata": {}                 # Additional metadata
}
```

---

## Testing

### Test AI Engine Connection:
```bash
# Test prediction endpoint
curl -X POST http://ai-service:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-001",
    "domain": "precheck_validation",
    "task_type": "classification",
    "input_data": {"error_code": "ERR-001", "severity": "HIGH"}
  }'
```

### Test Monitoring Connection:
```bash
# Test metrics recording
curl -X POST http://monitoring-service:8003/api/v1/metrics/record \
  -H "Content-Type: application/json" \
  -d '{
    "service": "precheck-processor",
    "metric_type": "request",
    "value": 1,
    "metadata": {"test": true}
  }'
```

---

## Impact

### Fixed Issues:
1. ✅ 404 errors on AI Engine prediction endpoint
2. ✅ 404 errors on AI Engine feedback endpoint
3. ✅ 404 errors on Monitoring service alerts endpoint
4. ✅ 404 errors on Monitoring service metrics endpoint
5. ✅ 404 errors on Monitoring service events endpoint

### Behavioral Changes:
1. AI predictions now return transformed format matching expected schema
2. Monitoring calls use unified metrics recording endpoint
3. All API calls include proper service identification

### No Breaking Changes:
- External API interface remains the same
- Return types remain compatible
- Only internal HTTP calls changed

---

## Deployment Notes

1. **No configuration changes needed** - endpoints updated in code only
2. **Backward compatible** - response transformations maintain expected format
3. **Service dependencies** - ensure Core AI Engine is running at correct URL
4. **Monitoring dependencies** - ensure Monitoring service is running at correct URL

---

## Related Files

- `clients/ai_engine_client.py` - AI Engine API client
- `clients/monitoring_client.py` - Monitoring service API client
- `core/api.py` - Core AI Engine API implementation (reference)
- `monitoring/api.py` - Monitoring service API implementation (reference)
