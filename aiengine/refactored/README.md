# Refactored Architecture - README

## Overview

This directory contains the refactored microservices implementation of the Universal Neural Network System.

## Structure

```
refactored/
├── core/                    # Core neural engine service
│   ├── __init__.py
│   ├── api.py              # REST API wrapper
│   ├── neural_engine.py    # Neural network implementation
│   ├── database.py         # Database management
│   └── learning.py         # Learning mechanisms
│
├── adapters/               # Shared utilities
│   ├── __init__.py
│   ├── domain_adapter.py   # Domain-specific logic
│   ├── authentication.py   # Auth management
│   └── azure_integration.py # Azure cloud integration
│
├── services/               # Business logic services
│   ├── precheck/
│   │   └── api.py         # Precheck validation service
│   └── wiki_qa/
│       └── api.py         # Wiki QA service
│
├── monitoring/             # Monitoring service
│   └── api.py             # Centralized monitoring
│
├── shared/                 # Shared types and models
│   └── types.py           # Common data structures
│
├── docker/                 # Docker configurations
│   ├── Dockerfile.core
│   ├── Dockerfile.precheck
│   ├── Dockerfile.wiki_qa
│   ├── Dockerfile.monitoring
│   └── docker-compose.yml
│
└── USAGE_GUIDE.md         # Comprehensive usage guide
```

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose -f docker/docker-compose.yml up -d

# Check status
docker-compose -f docker/docker-compose.yml ps

# View logs
docker-compose -f docker/docker-compose.yml logs -f

# Stop services
docker-compose -f docker/docker-compose.yml down
```

### Local Development

```bash
# Terminal 1 - Core service
python core/api.py

# Terminal 2 - Precheck service
python services/precheck/api.py

# Terminal 3 - Wiki QA service
python services/wiki_qa/api.py

# Terminal 4 - Monitoring service
python monitoring/api.py
```

## Services

| Service    | Port | Purpose                           |
|------------|------|-----------------------------------|
| Core       | 8001 | Neural network engine             |
| Precheck   | 8002 | Validation and compliance         |
| Wiki QA    | 8003 | Question answering                |
| Monitoring | 8004 | System monitoring and health      |

## API Examples

### Core Service
```bash
curl -X POST http://localhost:8001/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{"domain": "precheck_validation", "input_data": {"test_coverage": 0.85}}'
```

### Precheck Service
```bash
curl -X POST http://localhost:8002/api/v1/precheck/validate \
  -H "Content-Type: application/json" \
  -d '{"test_coverage": 0.85, "failed_tests": 2}'
```

### Monitoring Service
```bash
curl http://localhost:8004/api/v1/health/all
```

## Documentation

See [USAGE_GUIDE.md](USAGE_GUIDE.md) for comprehensive documentation including:
- Architecture overview
- API documentation
- Deployment guide
- Development guide
- Monitoring and operations
- Troubleshooting

## Key Features

### Independent Deployment
- Each service runs as a standalone container
- Scale services independently based on load
- Deploy updates without affecting other services

### Centralized Monitoring
- Single monitoring service tracks all components
- Real-time health checks
- Metrics aggregation and alerting

### Domain Flexibility
- Easy to add new domains via DomainAdapter
- Domain-specific preprocessing and postprocessing
- Configurable feature weights and thresholds

### Database Support
- PostgreSQL (production)
- SQLite (development)
- JSON files (fallback)

## Original System

The original monolithic implementation remains unchanged in:
```
src/aiengine/main.py
```

This refactored version provides:
- Better separation of concerns
- Independent scalability
- Easier maintenance
- Docker deployment support

## Next Steps

1. Review USAGE_GUIDE.md
2. Deploy services using docker-compose
3. Test API endpoints
4. Monitor system health via monitoring service
5. Customize domains as needed

## Notes

- No changes made to original codebase (src/aiengine/)
- All new code in refactored/ directory
- Services communicate via REST APIs
- Monitoring runs as independent service (recommended)
