# Fixing AUTO_REJECT for OpenVino and Submitting Human Feedback

## Problem Summary

All predictions for **OpenVino** ingredient are resulting in **AUTO_REJECT** decision.

**Root Cause:** OpenVino was not defined in `org_decision_rules.yaml`, causing the system to use restrictive defaults.

## Solution Overview

1. **Add OpenVino rules** to org_decision_rules.yaml
2. **Submit human feedback** to override incorrect AUTO_REJECT decisions
3. **Verify AI training** has incorporated the feedback
4. **Monitor improvements** in future predictions

---

## Step 1: Update Org Decision Rules for OpenVino

**IMPORTANT:** Since your rules are in MongoDB (not YAML), you MUST use the API method below.

### Via REST API (MongoDB Rules - No Restart Required)

```bash
# Update .env first with your admin API key
$env:ADMIN_API_KEY="your-admin-api-key"

# PowerShell: Submit the update via API
$headers = @{
    "Content-Type" = "application/json"
    "X-API-Key" = $env:ADMIN_API_KEY
}

$body = @{
    intel = @{
        waiver_allowed = $true
        escalation_required = $false
        approver = "OPENVINO_TEAM"
        notes = "OpenVino issues - typically non-blocking for development"
        auto_decision = "approve"
        confidence_threshold = 0.70
        auto_approve_threshold = 0.75
        auto_reject_threshold = 0.25
        require_manual_review = @("CRITICAL", "BLOCKER")
    }
    default = @{
        waiver_allowed = $true
        escalation_required = $false
        auto_decision = "approve_with_comment"
        confidence_threshold = 0.60
        notes = "Default OpenVino handling - allow with notification"
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8080/api/org-rules/OpenVino" `
    -Method Post -Headers $headers -Body $body

# Force cache refresh for immediate effect
Invoke-RestMethod -Uri "http://localhost:8080/api/org-rules/cache/refresh" `
    -Method Post -Headers $headers
```

**Or use curl (if you have it):**
```bash
curl -X POST http://localhost:8080/api/org-rules/OpenVino \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-admin-api-key" \
  -d '{
    "intel": {
      "waiver_allowed": true,
      "escalation_required": false,
      "approver": "OPENVINO_TEAM",
      "notes": "OpenVino issues - typically non-blocking for development",
      "auto_decision": "approve",
      "confidence_threshold": 0.70,
      "auto_approve_threshold": 0.75,
      "auto_reject_threshold": 0.25,
      "require_manual_review": ["CRITICAL", "BLOCKER"]
    },
    "default": {
      "waiver_allowed": true,
      "escalation_required": false,
      "auto_decision": "approve_with_comment",
      "confidence_threshold": 0.60,
      "notes": "Default OpenVino handling - allow with notification"
    }
  }'

curl -X POST http://localhost:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-admin-api-key"
```

### OpenVino Rules Explained

```yaml
OpenVino:
  intel:
    auto_decision: "approve"              # Default to approve
    auto_approve_threshold: 0.75          # Auto-approve if confidence > 75%
    auto_reject_threshold: 0.25           # Only reject if confidence < 25%
    require_manual_review:                # Always review these severities
      - "CRITICAL"
      - "BLOCKER"
```

**Key Changes:**
- Changed from implicit **reject** to explicit **approve**
- Higher tolerance (75% for approve vs 25% for reject)
- Only critical/blocker issues require manual review

### Verify Rules Were Updated in MongoDB

```bash
# Check current rules
curl http://localhost:8080/api/org-rules | jq '.rules.ingredients.OpenVino'

# Should return the OpenVino rules, not empty/null
```

**Expected Output:**
```json
{
  "intel": {
    "waiver_allowed": true,
    "auto_decision": "approve",
    "auto_approve_threshold": 0.75,
    ...
  }
}
```

---

## Step 2: Submit Human Feedback for Existing Predictions

### Option A: Using the Helper Script (Recommended)

```bash
cd c:\ai\workitems\aiengine\refactored\apps\precheck_processor

# Edit the script to set your API URLs
# scripts/fix_openvino_feedback.py
# - API_URL = "http://localhost:8080"  # or your actual URL
# - AI_ENGINE_URL = "http://10.39.135.68:31448"
# - ADMIN_API_KEY = "your-admin-api-key"

# Run the complete workflow
python scripts/fix_openvino_feedback.py
```

**What it does:**
1. Fetches all OpenVino predictions
2. Submits human feedback to override AUTO_REJECT → AUTO_APPROVE
3. Updates org rules via API
4. Verifies AI training status

### Option B: Manual API Calls

#### 2.1. Get OpenVino Predictions

```bash
# Get all OpenVino predictions without feedback
curl "http://localhost:8080/api/predictions?ingredient=OpenVino&no_feedback=true&limit=100"
```

**Example Response:**
```json
[
  {
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "event_guid": "event-123",
    "ingredient": "OpenVino",
    "decision": "AUTO_REJECT",
    "confidence": 0.85,
    "human_feedback": null
  },
  ...
]
```

#### 2.2. Submit Feedback for Each Prediction

```bash
# For each prediction_id from above, submit feedback
curl -X POST http://localhost:8080/api/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
    "human_decision": "AUTO_APPROVE",
    "user": "reviewer@intel.com",
    "notes": "Human review: OpenVino issue is non-blocking and acceptable for development"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Feedback submitted successfully",
  "feedback_id": "feedback-uuid-here"
}
```

#### 2.3. Bulk Feedback Script

Create a simple PowerShell script for bulk submission:

```powershell
# bulk_openvino_feedback.ps1
$apiUrl = "http://localhost:8080"
$user = "openvino.reviewer@intel.com"

# Get predictions
$predictions = Invoke-RestMethod -Uri "$apiUrl/api/predictions?ingredient=OpenVino&no_feedback=true&limit=50" -Method Get

Write-Host "Found $($predictions.Count) predictions without feedback"

foreach ($pred in $predictions) {
    $feedback = @{
        prediction_id = $pred.prediction_id
        human_decision = "AUTO_APPROVE"
        user = $user
        notes = "Human review: Overriding AUTO_REJECT. OpenVino issue is acceptable."
    }
    
    try {
        $result = Invoke-RestMethod -Uri "$apiUrl/api/feedback" -Method Post -Body ($feedback | ConvertTo-Json) -ContentType "application/json"
        Write-Host "✓ Submitted feedback for $($pred.prediction_id.Substring(0,8))..."
    } catch {
        Write-Host "✗ Failed for $($pred.prediction_id.Substring(0,8))...: $_"
    }
}

Write-Host "`nDone! Submitted feedback for $($predictions.Count) predictions"
```

Run it:
```powershell
.\bulk_openvino_feedback.ps1
```

---

## Step 3: Verify AI Training from Human Feedback

### 3.1. Check Training Statistics

```bash
# Via Precheck Processor API
curl http://localhost:8080/api/statistics

# Look for these fields:
# - training_feedbacks_submitted: Number of feedbacks sent to AI for training
# - predictions_accepted: How many predictions had positive feedback
# - predictions_rejected: How many had negative feedback
# - by_ingredient.OpenVino: OpenVino-specific count
```

**Example Response:**
```json
{
  "training_feedbacks_submitted": 45,
  "predictions_accepted": 30,
  "predictions_rejected": 5,
  "predictions_modified": 10,
  "by_ingredient": {
    "OpenVino": 25,
    "GFX": 10,
    ...
  }
}
```

### 3.2. Check AI Neural Engine Stats

```bash
# Direct to AI Neural Engine
curl http://10.39.135.68:31448/api/v1/stats
```

**Key Indicators of Training:**
```json
{
  "total_training_sessions": 15,           // Increased after feedback
  "last_training_time": "2026-01-28T15:30:22Z",  // Recent timestamp
  "model_accuracy": 0.87,                  // Should improve over time
  "feedback_count": 45,                    // Matches feedbacks submitted
  "by_ingredient": {
    "OpenVino": {
      "predictions": 50,
      "training_samples": 25,              // Your feedback contributed here
      "accuracy": 0.82
    }
  }
}
```

### 3.3. Check MongoDB for Pending Training

```javascript
// Connect to MongoDB
use precheck_ai_db

// Count pending feedbacks
db.training_feedback.find({submitted_to_ai: false}).count()

// View OpenVino feedbacks
db.training_feedback.find({
  ingredient: "OpenVino",
  submitted_to_ai: false
}).pretty()

// Check submitted feedbacks
db.training_feedback.find({
  ingredient: "OpenVino",
  submitted_to_ai: true
}).sort({submitted_at: -1}).limit(10).pretty()
```

### 3.4. Monitor Application Logs

```bash
# Watch for training-related log messages
kubectl logs -f deployment/precheck-processor | grep -i "training\|feedback"

# Look for messages like:
# "Submitting training feedback to AI Engine"
# "Training feedback accepted by AI"
# "Successfully submitted X training feedbacks"
```

---

## Step 4: Verify the Fix Works

### 4.1. Test with New Events

After submitting feedback and updating rules, test with a new OpenVino event:

```bash
# Wait for new OpenVino events to be processed
# Or trigger a test event if you have that capability

# Check recent predictions
curl "http://localhost:8080/api/predictions?ingredient=OpenVino&limit=10" | jq '.[] | {decision, confidence, created_at}'
```

**Expected Results:**
- More **AUTO_APPROVE** decisions
- Fewer **AUTO_REJECT** decisions
- Higher confidence scores for approve decisions

### 4.2. Compare Before/After Statistics

```bash
# Get statistics history
curl "http://localhost:8080/api/statistics/history?limit=20"

# Compare metrics over time:
# - predictions_accepted should increase
# - predictions_rejected should decrease
# - avg_confidence should stabilize or improve
```

### 4.3. Monitor Decision Distribution

Create a simple monitoring script:

```powershell
# monitor_openvino.ps1
while ($true) {
    $predictions = Invoke-RestMethod -Uri "http://localhost:8080/api/predictions?ingredient=OpenVino&limit=50"
    
    $decisions = $predictions | Group-Object -Property decision | Select-Object Name, Count
    
    Write-Host "`n[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] OpenVino Decision Distribution:"
    $decisions | Format-Table -AutoSize
    
    Start-Sleep -Seconds 300  # Check every 5 minutes
}
```

---

## Decision Flow After Changes

### Before Fix (Everything AUTO_REJECT):
```
OpenVino Event → No rules found → Use restrictive default → AUTO_REJECT
```

### After Fix (Intelligent Decisions):
```
OpenVino Event 
  → Check org rules (found!)
  → Confidence > 0.75? → AUTO_APPROVE
  → Confidence < 0.25? → AUTO_REJECT
  → Severity CRITICAL/BLOCKER? → REQUIRE_MANUAL_REVIEW
  → Otherwise → APPROVE_WITH_COMMENT
```

---

## Troubleshooting

### Issue: Feedback submitted but AI stats not updating

**Causes:**
1. Training cycle hasn't run yet (may be scheduled)
2. Feedback not marked as `submitted_to_ai: true` in database
3. AI Engine connection issues

**Solutions:**
```bash
# Check database for pending feedbacks
mongosh precheck_ai_db --eval "db.training_feedback.find({submitted_to_ai: false}).count()"

# Check AI Engine connectivity
curl http://10.39.135.68:31448/health

# Check processor logs for errors
kubectl logs deployment/precheck-processor | grep -i "error.*training"
```

### Issue: Rules updated but still getting AUTO_REJECT

**Causes:**
1. Cache not refreshed (if using Redis)
2. Rules not properly migrated to MongoDB
3. Pod using old config

**Solutions:**
```bash
# If using dynamic rules - refresh cache
curl -X POST http://localhost:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-admin-api-key"

# Verify current rules
curl http://localhost:8080/api/org-rules | jq '.rules.ingredients.OpenVino'

# If not using dynamic rules - restart pod
kubectl rollout restart deployment/precheck-processor
```

### Issue: Can't tell if training occurred

**Check these indicators:**

1. **Statistics increase:**
   ```bash
   curl http://localhost:8080/api/statistics | jq '.training_feedbacks_submitted'
   ```

2. **AI Engine shows new training session:**
   ```bash
   curl http://10.39.135.68:31448/api/v1/stats | jq '.last_training_time'
   ```

3. **MongoDB shows submitted=true:**
   ```javascript
   db.training_feedback.find({
     submitted_to_ai: true,
     ingredient: "OpenVino"
   }).count()
   ```

4. **Future predictions improve:**
   - Monitor confidence scores trending higher
   - More AUTO_APPROVE decisions
   - Better alignment with human decisions

---

## Expected Timeline

| Action | Timeline | Indicator |
|--------|----------|-----------|
| Submit feedback | Immediate | `feedback_id` returned |
| Feedback stored | < 1 second | Appears in MongoDB |
| Queue for training | < 5 minutes | `submitted_to_ai: false` |
| Training cycle | Varies* | `last_training_time` updates |
| Model improvement | Next predictions | Higher accuracy, better decisions |

*Training cycle depends on AI Engine configuration (could be batch scheduled)

---

## Verification Checklist

- [ ] OpenVino rules added to `org_decision_rules.yaml`
- [ ] Rules migrated to MongoDB (if using dynamic rules)
- [ ] Cache refreshed or pod restarted
- [ ] Current rules verified via API (`GET /api/org-rules`)
- [ ] Human feedback submitted for past AUTO_REJECT predictions
- [ ] `training_feedbacks_submitted` count increased
- [ ] AI Engine `feedback_count` matches submitted feedbacks
- [ ] New OpenVino predictions show improved decisions
- [ ] MongoDB shows feedbacks with `submitted_to_ai: true`
- [ ] Application logs show training submissions

---

## Quick Commands Summary

```bash
# 1. Update rules (API method)
curl -X POST http://localhost:8080/api/org-rules/OpenVino \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d @openvino_rules.json

# 2. Get predictions needing feedback
curl "http://localhost:8080/api/predictions?ingredient=OpenVino&no_feedback=true"

# 3. Submit feedback (run helper script)
python scripts/fix_openvino_feedback.py

# 4. Check training stats
curl http://localhost:8080/api/statistics
curl http://10.39.135.68:31448/api/v1/stats

# 5. Verify rules active
curl http://localhost:8080/api/org-rules | jq '.rules.ingredients.OpenVino'

# 6. Monitor new predictions
curl "http://localhost:8080/api/predictions?ingredient=OpenVino&limit=10"
```

---

## Additional Resources

- [DYNAMIC_ORG_RULES.md](DYNAMIC_ORG_RULES.md) - Managing rules dynamically
- [API_REFERENCE.md](API_REFERENCE.md) - Complete API documentation
- [API_EXAMPLES.md](API_EXAMPLES.md) - More API usage examples
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Deployment and operations

---

## Questions?

**Q: How many feedback samples needed for good training?**  
A: Typically 20-50 samples per ingredient for initial training, 100+ for good accuracy.

**Q: How often does AI retrain?**  
A: Depends on configuration. Check with AI Engine team or logs for training schedule.

**Q: Will old predictions be re-evaluated?**  
A: No, but you can query them and see what the current model would predict.

**Q: Can I undo feedback?**  
A: Feedback is immutable, but you can submit new feedback to override. The AI learns from all feedback.

**Q: How to verify specific prediction was used for training?**  
A: Check MongoDB: `db.training_feedback.findOne({prediction_id: "your-id"})`
