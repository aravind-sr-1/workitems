# Deploy script for Precheck Processor (PowerShell)

Write-Host "Deploying Precheck Processor to Kubernetes..." -ForegroundColor Green

# Build Docker image
Write-Host "Building Docker image..." -ForegroundColor Yellow
docker build -t your-registry/precheck-processor:latest .

# Push to registry
Write-Host "Pushing to registry..." -ForegroundColor Yellow
docker push your-registry/precheck-processor:latest

# Apply Kubernetes configurations
Write-Host "Applying Kubernetes configurations..." -ForegroundColor Yellow
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/mongodb.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/hpa.yaml

# Wait for deployment
Write-Host "Waiting for deployment to be ready..." -ForegroundColor Yellow
kubectl rollout status deployment/precheck-processor

# Show status
Write-Host "Deployment complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Status:" -ForegroundColor Cyan
kubectl get pods -l app=precheck-processor
Write-Host ""
Write-Host "To view logs, run:" -ForegroundColor Cyan
Write-Host "kubectl logs -f deployment/precheck-processor"
