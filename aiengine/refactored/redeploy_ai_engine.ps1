# Redeploy AI Engine with Updated Neural Engine
# Run this script to apply neural engine improvements to Kubernetes

Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  AI ENGINE RETRAINING & REDEPLOYMENT SCRIPT" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Changes Applied:" -ForegroundColor Green
Write-Host "  1. Xavier/He weight initialization (better gradients)" -ForegroundColor White
Write-Host "  2. Temperature-scaled confidence (0.5 instead of 1.0)" -ForegroundColor White
Write-Host "  3. Confidence floor set to 5% (prevents 0.39% issue)" -ForegroundColor White
Write-Host "  4. Improved learning with adaptive learning rate" -ForegroundColor White
Write-Host "  5. Support for decision-based ground truth (AUTO_APPROVE/REJECT)" -ForegroundColor White
Write-Host ""

Write-Host "Kubernetes Deployment Steps:" -ForegroundColor Yellow
Write-Host ""
Write-Host "Step 1: Build new Docker image" -ForegroundColor White
Write-Host "  cd C:\ai\workitems\aiengine\refactored" -ForegroundColor Gray
Write-Host "  docker build -f docker/Dockerfile.core -t ai-neural-engine:latest ." -ForegroundColor Gray
Write-Host ""

Write-Host "Step 2: Tag for registry (if using remote registry)" -ForegroundColor White
Write-Host "  docker tag ai-neural-engine:latest <your-registry>/ai-neural-engine:latest" -ForegroundColor Gray
Write-Host "  docker push <your-registry>/ai-neural-engine:latest" -ForegroundColor Gray
Write-Host ""

Write-Host "Step 3: Restart Kubernetes deployment" -ForegroundColor White
Write-Host "  kubectl rollout restart deployment/ai-neural-engine" -ForegroundColor Gray
Write-Host "  kubectl rollout status deployment/ai-neural-engine" -ForegroundColor Gray
Write-Host ""

Write-Host "Step 4: Verify new version" -ForegroundColor White
Write-Host "  Invoke-WebRequest -Uri 'http://10.39.135.68:31448/api/v1/stats' | Select-Object -ExpandProperty Content" -ForegroundColor Gray
Write-Host ""

Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  EXPECTED IMPROVEMENTS" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Before: All predictions 0.39% confidence -> AUTO_REJECT" -ForegroundColor Red
Write-Host "After:  Minimum 5% confidence floor" -ForegroundColor Green
Write-Host "        - Unknown patterns: 5-10% -> REQUIRE_MANUAL_REVIEW" -ForegroundColor Yellow
Write-Host "        - Partially known: 10-70% -> REQUIRE_MANUAL_REVIEW" -ForegroundColor Yellow
Write-Host "        - High confidence: >70% -> AUTO_APPROVE" -ForegroundColor Green
Write-Host ""

Write-Host "Alternative: Test locally first" -ForegroundColor Cyan
Write-Host "  cd C:\ai\workitems\aiengine\refactored\core" -ForegroundColor Gray
Write-Host "  python api.py" -ForegroundColor Gray
Write-Host "  # Test on http://localhost:8000" -ForegroundColor Gray
Write-Host ""

$response = Read-Host "Do you want to execute the build command now? (y/n)"
if ($response -eq 'y') {
    Write-Host ""
    Write-Host "Building Docker image..." -ForegroundColor Yellow
    Set-Location "C:\ai\workitems\aiengine\refactored"
    docker build -f docker/Dockerfile.core -t ai-neural-engine:latest .
    
    Write-Host ""
    Write-Host "Build complete!" -ForegroundColor Green
    Write-Host "Next: Push to registry and restart k8s deployment" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "Skipped build. Run commands manually when ready." -ForegroundColor Yellow
}
