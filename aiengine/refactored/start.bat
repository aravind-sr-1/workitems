@echo off
REM Quick Start Script for AI Microservices (Windows)

echo ==================================
echo AI Microservices - Quick Start
echo ==================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo X Docker is not installed. Please install Docker Desktop first.
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo X Docker Compose is not installed. Please install Docker Compose first.
    pause
    exit /b 1
)

echo [OK] Docker and Docker Compose found
echo.

REM Navigate to script directory
cd /d "%~dp0"

echo Building and starting services...
echo.

REM Build and start services
docker-compose -f docker\docker-compose.yml up -d --build

echo.
echo Waiting for services to start...
timeout /t 10 /nobreak >nul

echo.
echo Checking service health...
echo.

REM Check each service
curl -s http://localhost:8001/health >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Core service is healthy ^(port 8001^)
) else (
    echo [X] Core service is not responding ^(port 8001^)
)

curl -s http://localhost:8002/health >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Precheck service is healthy ^(port 8002^)
) else (
    echo [X] Precheck service is not responding ^(port 8002^)
)

curl -s http://localhost:8003/health >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Wiki QA service is healthy ^(port 8003^)
) else (
    echo [X] Wiki QA service is not responding ^(port 8003^)
)

curl -s http://localhost:8004/health >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Monitoring service is healthy ^(port 8004^)
) else (
    echo [X] Monitoring service is not responding ^(port 8004^)
)

echo.
echo ==================================
echo Services Status
echo ==================================
docker-compose -f docker\docker-compose.yml ps

echo.
echo ==================================
echo Service Endpoints
echo ==================================
echo Core Service:       http://localhost:8001
echo Precheck Service:   http://localhost:8002
echo Wiki QA Service:    http://localhost:8003
echo Monitoring Service: http://localhost:8004
echo.
echo ==================================
echo Quick Tests
echo ==================================
echo.
echo Test Core Service:
echo   curl http://localhost:8001/health
echo.
echo Test Precheck Validation:
echo   curl -X POST http://localhost:8002/api/v1/precheck/validate -H "Content-Type: application/json" -d "{\"test_coverage\": 0.85, \"failed_tests\": 2}"
echo.
echo Test Monitoring:
echo   curl http://localhost:8004/api/v1/health/all
echo.
echo ==================================
echo View Logs
echo ==================================
echo All services:     docker-compose -f docker\docker-compose.yml logs -f
echo Specific service: docker-compose -f docker\docker-compose.yml logs -f core
echo.
echo ==================================
echo Stop Services
echo ==================================
echo docker-compose -f docker\docker-compose.yml down
echo.
echo For more information, see USAGE_GUIDE.md
echo.
pause
