# OpenVino Manual Review Workflow

## Goal
Get OpenVino predictions listed in `/api/predictions?needs_review=true` endpoint, then submit human decisions to Neural Core AI for training.

## Current Flow Analysis

```
Event → AI Prediction → Org Rules → Decision
                                    ↓
                            REQUIRE_MANUAL_REVIEW
                                    ↓
                        Show in needs_review=true
                                    ↓
                        Human submits feedback
                                    ↓
                        Save to training_feedback
                                    ↓
                        Submit to Neural AI Core
```

## What You Need to Do

### Option 1: Force All OpenVino to Require Manual Review (Recommended for Training)

Update OpenVino rules to require manual review by default:

**PowerShell:**
```powershell
$env:ADMIN_API_KEY = "your-admin-api-key"
$apiUrl = "http://localhost:8080"

$headers = @{
    "Content-Type" = "application/json"
    "X-API-Key" = $env:ADMIN_API_KEY
}

# OpenVino rules that require manual review
$openvinoRules = @{
    intel = @{
        waiver_allowed = $true
        escalation_required = $false
        approver = "OPENVINO_TEAM"
        notes = "OpenVino requires manual review for training purposes"
        auto_decision = "manual_review"  # Force manual review
        confidence_threshold = 0.60
        # All predictions go to manual review
    }
    default = @{
        waiver_allowed = $true
        auto_decision = "manual_review"  # Force manual review
        notes = "Default OpenVino - requires manual review"
    }
} | ConvertTo-Json -Depth 10

# Update rules
Invoke-RestMethod -Uri "$apiUrl/api/org-rules/OpenVino" `
    -Method Post -Headers $headers -Body $openvinoRules

# Force cache refresh
Invoke-RestMethod -Uri "$apiUrl/api/org-rules/cache/refresh" `
    -Method Post -Headers $headers

Write-Host "✓ OpenVino rules updated - all predictions will require manual review"
```

### Option 2: Conditional Manual Review (Based on Confidence)

Require manual review only for uncertain predictions:

**PowerShell:**
```powershell
$openvinoRules = @{
    intel = @{
        waiver_allowed = $true
        auto_decision = "approve"
        auto_approve_threshold = 0.85  # High confidence → auto approve
        auto_reject_threshold = 0.30   # Low confidence → auto reject
        manual_review_confidence_min = 0.30  # Between 0.30-0.85 → manual review
        manual_review_confidence_max = 0.85
        require_manual_review = @("CRITICAL", "BLOCKER", "HIGH")  # Always review these
        notes = "OpenVino - manual review for uncertain predictions"
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "$apiUrl/api/org-rules/OpenVino" `
    -Method Post -Headers $headers -Body $openvinoRules
```

---

## Step-by-Step Workflow

### Step 1: Update OpenVino Rules to Require Manual Review

Choose Option 1 or 2 above and run the PowerShell commands.

**Verify:**
```powershell
# Check rules
(Invoke-RestMethod "$apiUrl/api/org-rules").rules.ingredients.OpenVino

# Should show auto_decision = "manual_review"
```

### Step 2: Wait for New OpenVino Events (or Process Existing)

Once rules are updated, new OpenVino events will automatically get `REQUIRE_MANUAL_REVIEW` decision.

**Check for predictions needing review:**
```powershell
$needsReview = Invoke-RestMethod "$apiUrl/api/predictions?ingredient=OpenVino&needs_review=true&limit=50"

Write-Host "Found $($needsReview.Count) OpenVino predictions needing review"
$needsReview | Select-Object prediction_id, confidence, created_at | Format-Table
```

### Step 3: Submit Human Feedback via API

For each prediction, submit your human decision:

**Single Prediction:**
```powershell
$feedback = @{
    prediction_id = "prediction-id-here"
    human_decision = "AUTO_APPROVE"  # or AUTO_REJECT, REQUIRE_MANUAL_REVIEW
    user = "reviewer@intel.com"
    notes = "Reviewed OpenVino issue - acceptable for development"
} | ConvertTo-Json

Invoke-RestMethod -Uri "$apiUrl/api/feedback" `
    -Method Post -Body $feedback `
    -ContentType "application/json"
```

**Bulk Review (All OpenVino needing review):**
```powershell
# Get all OpenVino predictions needing review
$predictions = Invoke-RestMethod "$apiUrl/api/predictions?ingredient=OpenVino&needs_review=true&limit=100"

Write-Host "Processing $($predictions.Count) OpenVino predictions..."

foreach ($pred in $predictions) {
    Write-Host "`nPrediction: $($pred.prediction_id.Substring(0,8))..."
    Write-Host "  Error: $($pred.error_code)"
    Write-Host "  Severity: $($pred.severity)"
    Write-Host "  Confidence: $($pred.confidence)"
    
    # You can add logic here to determine decision
    # For now, let's approve all
    $humanDecision = "AUTO_APPROVE"
    
    $feedback = @{
        prediction_id = $pred.prediction_id
        human_decision = $humanDecision
        user = "openvino.reviewer@intel.com"
        notes = "Manual review completed - OpenVino issue is acceptable"
    } | ConvertTo-Json
    
    try {
        $result = Invoke-RestMethod -Uri "$apiUrl/api/feedback" `
            -Method Post -Body $feedback `
            -ContentType "application/json"
        Write-Host "  ✓ Feedback submitted: $humanDecision"
    } catch {
        Write-Host "  ✗ Failed: $_"
    }
    
    Start-Sleep -Milliseconds 100  # Rate limiting
}

Write-Host "`n✓ Bulk review complete!"
```

### Step 4: Verify Feedback Submitted to Neural AI

**Check that feedback reached the AI:**

```powershell
# Check processor stats
$stats = Invoke-RestMethod "$apiUrl/api/statistics"
Write-Host "Training feedbacks submitted: $($stats.training_feedbacks_submitted)"

# Check AI Engine stats
$aiStats = Invoke-RestMethod "http://10.39.135.68:31448/api/v1/stats"
Write-Host "AI Engine feedback count: $($aiStats.feedback_count)"
Write-Host "Last training time: $($aiStats.last_training_time)"
```

**Check MongoDB:**
```javascript
use precheck_ai_db

// Check feedback was created
db.training_feedback.find({
  ingredient: "OpenVino"
}).sort({created_at: -1}).limit(5).pretty()

// Check feedback submitted to AI
db.training_feedback.find({
  ingredient: "OpenVino",
  submitted_to_ai: true
}).count()
```

---

## Automated Workflow Script

Create `review_openvino.ps1`:

```powershell
# review_openvino.ps1
param(
    [string]$ApiUrl = "http://localhost:8080",
    [string]$AdminApiKey = $env:ADMIN_API_KEY,
    [string]$Reviewer = "openvino.reviewer@intel.com"
)

Write-Host "OpenVino Manual Review Workflow" -ForegroundColor Cyan
Write-Host "================================`n"

# Step 1: Get predictions needing review
Write-Host "[1/3] Fetching OpenVino predictions needing review..."
$predictions = Invoke-RestMethod "$ApiUrl/api/predictions?ingredient=OpenVino&needs_review=true&limit=100"

if ($predictions.Count -eq 0) {
    Write-Host "No OpenVino predictions need review." -ForegroundColor Green
    
    # Check if we need to update rules
    $rules = Invoke-RestMethod "$ApiUrl/api/org-rules"
    $openvinoRules = $rules.rules.ingredients.OpenVino
    
    if ($openvinoRules.intel.auto_decision -ne "manual_review") {
        Write-Host "`nOpenVino is not set to require manual review."
        $update = Read-Host "Update rules to require manual review? (y/n)"
        
        if ($update -eq 'y') {
            $headers = @{
                "Content-Type" = "application/json"
                "X-API-Key" = $AdminApiKey
            }
            
            $newRules = @{
                intel = @{
                    auto_decision = "manual_review"
                    waiver_allowed = $true
                    notes = "OpenVino requires manual review for training"
                }
            } | ConvertTo-Json
            
            Invoke-RestMethod -Uri "$ApiUrl/api/org-rules/OpenVino" `
                -Method Post -Headers $headers -Body $newRules
            
            Invoke-RestMethod -Uri "$ApiUrl/api/org-rules/cache/refresh" `
                -Method Post -Headers $headers
            
            Write-Host "✓ Rules updated. Wait for new events to be processed." -ForegroundColor Green
        }
    }
    exit
}

Write-Host "Found: $($predictions.Count) predictions" -ForegroundColor Yellow

# Step 2: Review each prediction
Write-Host "`n[2/3] Reviewing predictions..."

$approved = 0
$rejected = 0
$skipped = 0

foreach ($pred in $predictions) {
    Write-Host "`n----------------------------------------"
    Write-Host "Prediction ID: $($pred.prediction_id.Substring(0,12))..."
    Write-Host "Error Code:    $($pred.error_code)"
    Write-Host "Severity:      $($pred.severity)"
    Write-Host "Confidence:    $($pred.confidence)"
    Write-Host "Explanation:   $($pred.explanation)"
    
    # Auto-decide based on severity (you can customize this logic)
    $humanDecision = switch ($pred.severity) {
        "CRITICAL" { "AUTO_REJECT" }
        "BLOCKER"  { "AUTO_REJECT" }
        "HIGH"     { "REQUIRE_MANUAL_REVIEW" }
        default    { "AUTO_APPROVE" }
    }
    
    # Prompt for confirmation
    $confirm = Read-Host "Decision [$humanDecision]? (a=approve, r=reject, m=manual, s=skip, Enter=use suggested)"
    
    $finalDecision = switch ($confirm) {
        'a' { "AUTO_APPROVE" }
        'r' { "AUTO_REJECT" }
        'm' { "REQUIRE_MANUAL_REVIEW" }
        's' { $null }
        default { $humanDecision }
    }
    
    if ($null -eq $finalDecision) {
        Write-Host "Skipped" -ForegroundColor Gray
        $skipped++
        continue
    }
    
    # Submit feedback
    $feedback = @{
        prediction_id = $pred.prediction_id
        human_decision = $finalDecision
        user = $Reviewer
        notes = "Manual review: $finalDecision based on severity $($pred.severity)"
    } | ConvertTo-Json
    
    try {
        Invoke-RestMethod -Uri "$ApiUrl/api/feedback" `
            -Method Post -Body $feedback `
            -ContentType "application/json" | Out-Null
        
        Write-Host "✓ Submitted: $finalDecision" -ForegroundColor Green
        
        if ($finalDecision -eq "AUTO_APPROVE") { $approved++ }
        elseif ($finalDecision -eq "AUTO_REJECT") { $rejected++ }
    } catch {
        Write-Host "✗ Failed: $_" -ForegroundColor Red
    }
}

# Step 3: Summary
Write-Host "`n[3/3] Review Summary" -ForegroundColor Cyan
Write-Host "===================="
Write-Host "Total:    $($predictions.Count)"
Write-Host "Approved: $approved" -ForegroundColor Green
Write-Host "Rejected: $rejected" -ForegroundColor Red
Write-Host "Skipped:  $skipped" -ForegroundColor Gray

# Check if feedback reached AI
Write-Host "`nVerifying AI training submission..."
$stats = Invoke-RestMethod "$ApiUrl/api/statistics"
Write-Host "Training feedbacks submitted to AI: $($stats.training_feedbacks_submitted)"

Write-Host "`n✓ Workflow complete!" -ForegroundColor Cyan
```

**Run it:**
```powershell
.\review_openvino.ps1 -ApiUrl "http://localhost:8080" -Reviewer "your@email.com"
```

---

## What Happens Behind the Scenes

When you submit feedback via `/api/feedback`:

1. **API receives feedback** → `POST /api/feedback`
2. **Saved to training_feedback collection** in MongoDB
3. **Submitted to AI Engine** → `POST http://ai-engine/api/v1/learn`
4. **Marked as submitted** → `submitted_to_ai: true` in MongoDB
5. **Stats updated** → `training_feedbacks_submitted` increments
6. **AI retrains** → Model learns from your feedback

**Key Code Path:**
```
api.py::submit_feedback()
  → app.py::submit_human_feedback()
    → database.py::save_training_feedback()
    → ai_engine_client.py::submit_training_feedback()
      → HTTP POST to Neural Core AI /api/v1/learn
    → database.py::mark_feedback_submitted()
    → stats_tracker.record_training_feedback_submitted()
```

---

## Verification Checklist

- [ ] OpenVino rules updated with `auto_decision: "manual_review"`
- [ ] Cache refreshed
- [ ] Rules verified: `(IRM "$apiUrl/api/org-rules").rules.ingredients.OpenVino`
- [ ] Predictions show in needs_review: `IRM "$apiUrl/api/predictions?needs_review=true&ingredient=OpenVino"`
- [ ] Feedback submitted for predictions
- [ ] Training feedback count increased in stats
- [ ] MongoDB shows `submitted_to_ai: true` for feedback
- [ ] AI Engine stats show increased feedback_count
- [ ] Future predictions improve based on feedback

---

## Troubleshooting

### No predictions in needs_review=true

**Cause:** Rules not requiring manual review or cache not refreshed

**Fix:**
```powershell
# Force manual review in rules
$headers = @{"X-API-Key"=$env:ADMIN_API_KEY; "Content-Type"="application/json"}
$body = '{"intel":{"auto_decision":"manual_review"}}'
Invoke-RestMethod "$apiUrl/api/org-rules/OpenVino" -Method Post -Headers $headers -Body $body

# Refresh cache
Invoke-RestMethod "$apiUrl/api/org-rules/cache/refresh" -Method Post -Headers $headers
```

### Feedback not reaching AI

**Cause:** AI Engine connection issue or wrong endpoint

**Check:**
```powershell
# Test AI Engine connectivity
Invoke-RestMethod "http://10.39.135.68:31448/health"

# Check logs
kubectl logs deployment/precheck-processor | Select-String "training"
```

### Already submitted AUTO_REJECT predictions

Update existing predictions to require review:

```javascript
// In MongoDB
db.predictions.updateMany(
  {
    ingredient: "OpenVino",
    decision: "AUTO_REJECT",
    feedback_submitted: false
  },
  {
    $set: { decision: "REQUIRE_MANUAL_REVIEW" }
  }
)
```

---

## Quick Commands

```powershell
# Get needs_review count
(Invoke-RestMethod "$apiUrl/api/predictions?ingredient=OpenVino&needs_review=true").Count

# Submit feedback for specific prediction
@{prediction_id="xxx";human_decision="AUTO_APPROVE";user="me@intel.com"} | 
  ConvertTo-Json | 
  Invoke-RestMethod "$apiUrl/api/feedback" -Method Post -ContentType "application/json"

# Check training stats
(Invoke-RestMethod "$apiUrl/api/statistics").training_feedbacks_submitted
```
