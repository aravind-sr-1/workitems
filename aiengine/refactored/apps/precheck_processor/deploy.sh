#!/bin/bash

# Deploy script for Precheck Processor

set -e

echo "Deploying Precheck Processor to Kubernetes..."

# Build Docker image
echo "Building Docker image..."
docker build -t your-registry/precheck-processor:latest .

# Push to registry
echo "Pushing to registry..."
docker push your-registry/precheck-processor:latest

# Apply Kubernetes configurations
echo "Applying Kubernetes configurations..."
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/mongodb.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/hpa.yaml

# Wait for deployment
echo "Waiting for deployment to be ready..."
kubectl rollout status deployment/precheck-processor

# Show status
echo "Deployment complete!"
echo ""
echo "Status:"
kubectl get pods -l app=precheck-processor
echo ""
echo "Logs:"
echo "kubectl logs -f deployment/precheck-processor"
