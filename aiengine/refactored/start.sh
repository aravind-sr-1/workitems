#!/bin/bash
# Quick Start Script for AI Microservices

echo "=================================="
echo "AI Microservices - Quick Start"
echo "=================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose found"
echo ""

# Navigate to refactored directory
cd "$(dirname "$0")"

echo "📦 Building and starting services..."
echo ""

# Build and start services
docker-compose -f docker/docker-compose.yml up -d --build

echo ""
echo "⏳ Waiting for services to start..."
sleep 10

echo ""
echo "🔍 Checking service health..."
echo ""

# Check each service
services=("core:8001" "precheck:8002" "wiki_qa:8003" "monitoring:8004")

for service in "${services[@]}"; do
    IFS=':' read -r name port <<< "$service"
    if curl -s "http://localhost:$port/health" > /dev/null; then
        echo "✅ $name service is healthy (port $port)"
    else
        echo "❌ $name service is not responding (port $port)"
    fi
done

echo ""
echo "=================================="
echo "Services Status"
echo "=================================="
docker-compose -f docker/docker-compose.yml ps

echo ""
echo "=================================="
echo "Service Endpoints"
echo "=================================="
echo "🔹 Core Service:       http://localhost:8001"
echo "🔹 Precheck Service:   http://localhost:8002"
echo "🔹 Wiki QA Service:    http://localhost:8003"
echo "🔹 Monitoring Service: http://localhost:8004"
echo ""
echo "=================================="
echo "Quick Tests"
echo "=================================="
echo ""
echo "Test Core Service:"
echo "  curl http://localhost:8001/health"
echo ""
echo "Test Precheck Validation:"
echo '  curl -X POST http://localhost:8002/api/v1/precheck/validate \'
echo '    -H "Content-Type: application/json" \'
echo '    -d '"'"'{"test_coverage": 0.85, "failed_tests": 2}'"'"''
echo ""
echo "Test Monitoring:"
echo "  curl http://localhost:8004/api/v1/health/all"
echo ""
echo "=================================="
echo "View Logs"
echo "=================================="
echo "All services:     docker-compose -f docker/docker-compose.yml logs -f"
echo "Specific service: docker-compose -f docker/docker-compose.yml logs -f core"
echo ""
echo "=================================="
echo "Stop Services"
echo "=================================="
echo "docker-compose -f docker/docker-compose.yml down"
echo ""
echo "📖 For more information, see USAGE_GUIDE.md"
echo ""
