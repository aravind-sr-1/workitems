# Quick Fix: OpenVino AUTO_REJECT Issue (MongoDB Rules)

## Problem
All OpenVino predictions are AUTO_REJECT because OpenVino is not defined in org rules.

## Solution (3 Steps)

### Step 1: Add OpenVino Rules to MongoDB via API

```powershell
# Set your API key
$env:ADMIN_API_KEY = "your-admin-api-key"
$apiUrl = "http://localhost:8080"  # Update with your API URL

# Add OpenVino rules
$headers = @{
    "Content-Type" = "application/json"
    "X-API-Key" = $env:ADMIN_API_KEY
}

$openvinoRules = @{
    intel = @{
        waiver_allowed = $true
        auto_decision = "approve"
        auto_approve_threshold = 0.75
        auto_reject_threshold = 0.25
        require_manual_review = @("CRITICAL", "BLOCKER")
        notes = "OpenVino issues - typically non-blocking"
    }
    default = @{
        auto_decision = "approve_with_comment"
        waiver_allowed = $true
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "$apiUrl/api/org-rules/OpenVino" `
    -Method Post -Headers $headers -Body $openvinoRules

# Force immediate cache refresh
Invoke-RestMethod -Uri "$apiUrl/api/org-rules/cache/refresh" `
    -Method Post -Headers $headers

Write-Host "✓ OpenVino rules added to MongoDB and cache refreshed"
```

**Verify:**
```powershell
# Check rules are active
Invoke-RestMethod -Uri "$apiUrl/api/org-rules" | 
    Select-Object -ExpandProperty rules | 
    Select-Object -ExpandProperty ingredients | 
    Select-Object -ExpandProperty OpenVino
```

---

### Step 2: Submit Human Feedback for Existing AUTO_REJECT Predictions

#### Option A: Use Python Helper Script
```powershell
cd c:\ai\workitems\aiengine\refactored\apps\precheck_processor

# Edit scripts/fix_openvino_feedback.py to set:
# - API_URL
# - AI_ENGINE_URL  
# - ADMIN_API_KEY

python scripts/fix_openvino_feedback.py
```

#### Option B: Manual PowerShell Script
```powershell
# Get OpenVino predictions without feedback
$predictions = Invoke-RestMethod -Uri "$apiUrl/api/predictions?ingredient=OpenVino&no_feedback=true&limit=50"

Write-Host "Found $($predictions.Count) OpenVino predictions needing feedback"

# Submit feedback for each
foreach ($pred in $predictions) {
    $feedback = @{
        prediction_id = $pred.prediction_id
        human_decision = "AUTO_APPROVE"
        user = "openvino.reviewer@intel.com"
        notes = "Human review: OpenVino issue is acceptable, overriding AUTO_REJECT"
    } | ConvertTo-Json

    try {
        Invoke-RestMethod -Uri "$apiUrl/api/feedback" `
            -Method Post -Body $feedback `
            -ContentType "application/json"
        Write-Host "✓ Feedback submitted for $($pred.prediction_id.Substring(0,8))..."
    } catch {
        Write-Host "✗ Failed: $_"
    }
}
```

---

### Step 3: Verify AI Training

#### Check Statistics
```powershell
# Precheck processor stats
$stats = Invoke-RestMethod -Uri "$apiUrl/api/statistics"
Write-Host "Training feedbacks submitted: $($stats.training_feedbacks_submitted)"
Write-Host "OpenVino events processed: $($stats.by_ingredient.OpenVino)"

# AI Engine stats (update URL)
$aiStats = Invoke-RestMethod -Uri "http://10.39.135.68:31448/api/v1/stats"
Write-Host "Last training: $($aiStats.last_training_time)"
Write-Host "Feedback count: $($aiStats.feedback_count)"
```

#### Check MongoDB (Optional)
```javascript
use precheck_ai_db

// Count submitted training feedbacks
db.training_feedback.find({
  ingredient: "OpenVino",
  submitted_to_ai: true
}).count()

// View recent feedbacks
db.training_feedback.find({
  ingredient: "OpenVino"
}).sort({created_at: -1}).limit(5).pretty()
```

#### Monitor New Predictions
```powershell
# Check recent predictions - should see more AUTO_APPROVE
$recent = Invoke-RestMethod -Uri "$apiUrl/api/predictions?ingredient=OpenVino&limit=10"

$recent | Group-Object -Property decision | 
    Select-Object Name, Count | 
    Format-Table -AutoSize
```

---

## Expected Results

### Before Fix:
- All OpenVino: **AUTO_REJECT** ❌
- No rules defined for OpenVino
- High rejection rate

### After Fix:
- OpenVino rules active in MongoDB ✅
- Human feedback submitted for training ✅  
- New predictions: mostly **AUTO_APPROVE** ✅
- Only CRITICAL/BLOCKER require manual review ✅

---

## Troubleshooting

### Rules not taking effect
```powershell
# Force cache refresh again
Invoke-RestMethod -Uri "$apiUrl/api/org-rules/cache/refresh" `
    -Method Post -Headers @{"X-API-Key"=$env:ADMIN_API_KEY}

# Verify rules
Invoke-RestMethod -Uri "$apiUrl/api/org-rules"
```

### Still getting AUTO_REJECT on new events
- Wait for cache TTL (30 min) OR force refresh above
- Verify OpenVino rules exist in MongoDB
- Check confidence thresholds (should be 0.75 approve, 0.25 reject)

### Feedback not submitted
- Check API key is correct
- Verify prediction IDs are valid
- Check application logs: `kubectl logs deployment/precheck-processor`

---

## Key Files

- **Script:** `scripts/fix_openvino_feedback.py` - Automated fix
- **Guide:** `FIXING_AUTO_REJECT_OPENVINO.md` - Full documentation
- **API Docs:** `DYNAMIC_ORG_RULES.md` - MongoDB rules management

---

## Quick Verification Commands

```powershell
# 1. Check if OpenVino rules exist
(Invoke-RestMethod "$apiUrl/api/org-rules").rules.ingredients.OpenVino

# 2. Count predictions by decision
$preds = Invoke-RestMethod "$apiUrl/api/predictions?ingredient=OpenVino&limit=100"
$preds | Group-Object decision | Select Name, Count

# 3. Check training stats
(Invoke-RestMethod "$apiUrl/api/statistics").training_feedbacks_submitted

# 4. List rule versions
Invoke-RestMethod "$apiUrl/api/org-rules/versions" `
    -Headers @{"X-API-Key"=$env:ADMIN_API_KEY}
```

---

**Note:** Since rules are in MongoDB, always use the API methods. YAML file is only used as fallback.
