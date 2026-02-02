# Redeploy Precheck Processor with Fixed Decision Mapping
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  PRECHECK PROCESSOR REDEPLOYMENT SCRIPT" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Critical Fix Applied:" -ForegroundColor Green
Write-Host "  Decision mapping now uses CONFIDENCE SCORE instead of raw prediction array" -ForegroundColor White
Write-Host ""
Write-Host "Before:" -ForegroundColor Red
Write-Host "  - Used: max(prediction_array) = 0.004 (raw untrained output)" -ForegroundColor Gray
Write-Host "  - Result: 0.004 < 0.05 -> AUTO_REJECT" -ForegroundColor Red
Write-Host ""
Write-Host "After:" -ForegroundColor Green
Write-Host "  - Uses: confidence = 0.12 (temperature-scaled, calibrated)" -ForegroundColor Gray
Write-Host "  - Result: 0.12 in [0.05, 0.70] -> REQUIRE_MANUAL_REVIEW" -ForegroundColor Green
Write-Host ""

Write-Host "Code Changes:" -ForegroundColor Yellow
Write-Host "  File: clients/ai_engine_client.py" -ForegroundColor Gray
Write-Host "  Line 85: Changed from _map_prediction_to_decision() -> _map_confidence_to_decision()" -ForegroundColor Gray
Write-Host "  Line 238-260: Added new method using confidence score for thresholds" -ForegroundColor Gray
Write-Host ""

Write-Host "Kubernetes Deployment:" -ForegroundColor Yellow
Write-Host ""
Write-Host "Step 1: Build Docker image" -ForegroundColor White
Write-Host "  cd C:\ai\workitems\aiengine\refactored\apps\precheck_processor" -ForegroundColor Gray
Write-Host "  docker build -t precheck-processor:latest ." -ForegroundColor Gray
Write-Host ""

Write-Host "Step 2: Tag & Push (if using remote registry)" -ForegroundColor White
Write-Host "  docker tag precheck-processor:latest <registry>/precheck-processor:latest" -ForegroundColor Gray
Write-Host "  docker push <registry>/precheck-processor:latest" -ForegroundColor Gray
Write-Host ""

Write-Host "Step 3: Restart deployment" -ForegroundColor White
Write-Host "  kubectl rollout restart deployment/precheck-processor" -ForegroundColor Gray
Write-Host "  kubectl rollout status deployment/precheck-processor" -ForegroundColor Gray
Write-Host ""

Write-Host "Step 4: Test with demo script" -ForegroundColor White
Write-Host "  python scripts\demo_full_workflow.py" -ForegroundColor Gray
Write-Host ""

Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  EXPECTED RESULTS" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "By Decision Type:" -ForegroundColor White
Write-Host "  REQUIRE_MANUAL_REVIEW: 95  (12% confidence, undertrained)" -ForegroundColor Yellow
Write-Host "  AUTO_REJECT: 0             (would need <5% confidence)" -ForegroundColor Red
Write-Host "  AUTO_APPROVE: 5            (would need >70% confidence, after training)" -ForegroundColor Green
Write-Host ""

$response = Read-Host "Do you want to execute the build now? (y/n)"
if ($response -eq 'y') {
    Write-Host ""
    Write-Host "Building Docker image..." -ForegroundColor Yellow
    Set-Location "C:\ai\workitems\aiengine\refactored\apps\precheck_processor"
    docker build -t precheck-processor:latest .
    
    Write-Host ""
    Write-Host "Build complete!" -ForegroundColor Green
    Write-Host "Next: Push to registry and restart k8s deployment" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "Skipped build. Run commands manually when ready." -ForegroundColor Yellow
}
