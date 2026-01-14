# Microservices Architecture Diagram

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Client Applications                          │
│                    (Web, Mobile, API Consumers)                      │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                                   │ HTTP/REST
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          API Gateway (Optional)                      │
│                     Load Balancer / Reverse Proxy                    │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                  ┌────────────────┼────────────────┐
                  │                │                │
                  ▼                ▼                ▼
         ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
         │   Precheck   │  │   Wiki QA    │  │  Monitoring  │
         │   Service    │  │   Service    │  │   Service    │
         │  Port 8002   │  │  Port 8003   │  │  Port 8004   │
         └──────────────┘  └──────────────┘  └──────────────┘
                  │                │                │
                  │                │                │ Health checks
                  └────────┬───────┘                │ & metrics
                           │                        │
                           ▼                        │
                  ┌──────────────┐                  │
                  │ Core Engine  │◄─────────────────┘
                  │   Service    │
                  │  Port 8001   │
                  └──────────────┘
                           │
                           ▼
                  ┌──────────────┐
                  │  Database    │
                  │ (PostgreSQL/ │
                  │  SQLite/JSON)│
                  └──────────────┘
```

## Service Layer Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     LAYER 1: CORE                             │
│  ┌────────────────────────────────────────────────────┐      │
│  │         Core Neural Engine Service (8001)          │      │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────┐  │      │
│  │  │   Neural     │  │   Database   │  │Learning │  │      │
│  │  │   Engine     │  │   Manager    │  │Manager  │  │      │
│  │  └──────────────┘  └──────────────┘  └─────────┘  │      │
│  │            ▲                ▲              ▲        │      │
│  │            │                │              │        │      │
│  │            └────────────────┴──────────────┘        │      │
│  │                      REST API                       │      │
│  └────────────────────────────────────────────────────┘      │
└──────────────────────────────────────────────────────────────┘
                           ▲
                           │
┌──────────────────────────────────────────────────────────────┐
│                  LAYER 2: ADAPTERS/UTILITIES                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Domain     │  │     Auth     │  │    Azure     │       │
│  │   Adapter    │  │   Manager    │  │ Integration  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│              Shared across all services                      │
└──────────────────────────────────────────────────────────────┘
                           ▲
                           │
┌──────────────────────────────────────────────────────────────┐
│                    LAYER 3: SERVICES                          │
│  ┌────────────────────┐         ┌────────────────────┐       │
│  │ Precheck Service   │         │  Wiki QA Service   │       │
│  │    (Port 8002)     │         │    (Port 8003)     │       │
│  │                    │         │                    │       │
│  │ ┌────────────────┐ │         │ ┌────────────────┐ │       │
│  │ │Business Logic  │ │         │ │Business Logic  │ │       │
│  │ └────────────────┘ │         │ └────────────────┘ │       │
│  │        │           │         │        │           │       │
│  │        ▼           │         │        ▼           │       │
│  │ ┌────────────────┐ │         │ ┌────────────────┐ │       │
│  │ │  REST API      │ │         │ │  REST API      │ │       │
│  │ └────────────────┘ │         │ └────────────────┘ │       │
│  └────────────────────┘         └────────────────────┘       │
└──────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                   LAYER 4: MONITORING                         │
│  ┌────────────────────────────────────────────────────┐      │
│  │       Monitoring Service (Port 8004)               │      │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐     │      │
│  │  │ Health   │  │ Metrics  │  │   Alerts     │     │      │
│  │  │ Checks   │  │Collection│  │  Dashboard   │     │      │
│  │  └──────────┘  └──────────┘  └──────────────┘     │      │
│  └────────────────────────────────────────────────────┘      │
└──────────────────────────────────────────────────────────────┘
```

## Data Flow Diagram

### Precheck Validation Flow

```
┌──────────┐
│  Client  │
└─────┬────┘
      │ 1. POST /api/v1/precheck/validate
      │    {test_coverage, failed_tests, ...}
      ▼
┌──────────────────┐
│ Precheck Service │
│   (Port 8002)    │
└─────┬────────────┘
      │ 2. Preprocess using DomainAdapter
      │    - Normalize metrics
      │    - Apply feature weights
      ▼
┌──────────────────┐
│  Domain Adapter  │
└─────┬────────────┘
      │ 3. POST /api/v1/predict
      │    {domain: "precheck_validation", ...}
      ▼
┌──────────────────┐
│  Core Service    │
│   (Port 8001)    │
└─────┬────────────┘
      │ 4. Neural network inference
      │    - Forward pass
      │    - Calculate confidence
      ▼
┌──────────────────┐
│  Neural Engine   │
└─────┬────────────┘
      │ 5. Return prediction
      │    {prediction: [...], confidence: 0.85}
      ▼
┌──────────────────┐
│ Precheck Service │
└─────┬────────────┘
      │ 6. Postprocess using DomainAdapter
      │    - Map to decision (APPROVE/REJECT/...)
      │    - Generate recommendations
      ▼
┌──────────────────┐
│  Domain Adapter  │
└─────┬────────────┘
      │ 7. Return formatted result
      │    {decision: "APPROVE", recommendations: [...]}
      ▼
┌──────────┐
│  Client  │
└──────────┘
```

## Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Network                            │
│                                                              │
│  ┌────────────┐                                             │
│  │   Core     │←─────────┐                                  │
│  │  Service   │          │                                  │
│  │  (8001)    │          │ Predict/Learn                    │
│  └─────┬──────┘          │                                  │
│        │                 │                                  │
│        │ Store data      │                                  │
│        ▼                 │                                  │
│  ┌────────────┐          │                                  │
│  │  Database  │    ┌─────┴─────┐      ┌──────────────┐     │
│  │(PostgreSQL)│    │ Precheck  │      │   Wiki QA    │     │
│  └────────────┘    │  Service  │      │   Service    │     │
│                    │  (8002)   │      │   (8003)     │     │
│                    └─────┬─────┘      └──────┬───────┘     │
│                          │                   │              │
│                          │ Report metrics    │              │
│                          │                   │              │
│                          └───────┬───────────┘              │
│                                  │                          │
│                                  ▼                          │
│                          ┌──────────────┐                   │
│                          │ Monitoring   │                   │
│                          │   Service    │                   │
│                          │   (8004)     │                   │
│                          └──────┬───────┘                   │
│                                 │                           │
│                                 │ Health checks             │
│                                 │                           │
│                                 ▼                           │
│                          ┌──────────────┐                   │
│                          │   All        │                   │
│                          │  Services    │                   │
│                          └──────────────┘                   │
└─────────────────────────────────────────────────────────────┘
```

## Deployment Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    Docker Compose Orchestration              │
│                                                              │
│  ┌─────────────────┐  ┌─────────────────┐                   │
│  │ ai-core-service │  │ai-precheck-svc │                   │
│  │                 │  │                 │                   │
│  │ Image: core     │  │ Image: precheck │                   │
│  │ Port: 8001      │  │ Port: 8002      │                   │
│  │ Volume: core-   │  │ Depends: core   │                   │
│  │         data    │  │                 │                   │
│  └─────────────────┘  └─────────────────┘                   │
│                                                              │
│  ┌─────────────────┐  ┌─────────────────┐                   │
│  │ai-wiki-qa-svc   │  │ai-monitoring-svc│                   │
│  │                 │  │                 │                   │
│  │ Image: wiki_qa  │  │Image: monitoring│                   │
│  │ Port: 8003      │  │ Port: 8004      │                   │
│  │ Depends: core   │  │ Depends: all    │                   │
│  └─────────────────┘  └─────────────────┘                   │
│                                                              │
│  Network: ai-services-network (bridge)                       │
│  Restart Policy: unless-stopped                              │
│  Health Checks: Enabled (30s interval)                       │
└──────────────────────────────────────────────────────────────┘
```

## Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                      Layer Stack                             │
│                                                              │
│  Application Layer:  Flask (REST API Framework)              │
│                                                              │
│  ML Framework:       NumPy (Neural Network Implementation)   │
│                                                              │
│  Data Storage:       PostgreSQL / SQLite / JSON              │
│                                                              │
│  Containerization:   Docker + Docker Compose                 │
│                                                              │
│  Communication:      HTTP/REST (JSON)                        │
│                                                              │
│  Monitoring:         Custom metrics + Health checks          │
│                                                              │
│  Authentication:     API Keys + Session tokens               │
│                                                              │
│  Cloud Integration:  Azure (Storage, Cosmos DB, DevOps)      │
└─────────────────────────────────────────────────────────────┘
```

## Port Allocation

| Port | Service              | Purpose                    |
|------|---------------------|----------------------------|
| 8001 | Core Service        | Neural network engine      |
| 8002 | Precheck Service    | Validation & compliance    |
| 8003 | Wiki QA Service     | Question answering         |
| 8004 | Monitoring Service  | System health & metrics    |

## Domain-Specific Mappings

```
┌──────────────────────────────────────────────────────────────┐
│                    Domain Adapter                            │
│                                                              │
│  ┌────────────────────────────────────────────────┐         │
│  │  precheck_validation                            │         │
│  │  - Features: test_coverage, failed_tests, ...   │         │
│  │  - Outputs: APPROVE, APPROVE_WITH_CONDITIONS,   │         │
│  │            REQUIRE_MANUAL_REVIEW, REJECT,       │         │
│  │            ESCALATE                             │         │
│  └────────────────────────────────────────────────┘         │
│                                                              │
│  ┌────────────────────────────────────────────────┐         │
│  │  infrastructure                                 │         │
│  │  - Features: cpu, memory, network, disk         │         │
│  │  - Outputs: scale_up, scale_down, optimize,     │         │
│  │            maintain, alert                      │         │
│  └────────────────────────────────────────────────┘         │
│                                                              │
│  ┌────────────────────────────────────────────────┐         │
│  │  finance                                        │         │
│  │  - Features: price, risk, volume, volatility    │         │
│  │  - Outputs: Numerical predictions               │         │
│  └────────────────────────────────────────────────┘         │
│                                                              │
│  ┌────────────────────────────────────────────────┐         │
│  │  healthcare                                     │         │
│  │  - Features: temperature, heart_rate, BP        │         │
│  │  - Outputs: normal, mild_concern, moderate_     │         │
│  │            concern, severe_concern, critical    │         │
│  └────────────────────────────────────────────────┘         │
│                                                              │
│  ┌────────────────────────────────────────────────┐         │
│  │  natural_language                               │         │
│  │  - Features: word_frequency, sentiment, context │         │
│  │  - Outputs: Text analysis results               │         │
│  └────────────────────────────────────────────────┘         │
└──────────────────────────────────────────────────────────────┘
```

## Scalability Strategy

```
                    ┌─────────────────┐
                    │  Load Balancer  │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Precheck    │    │  Precheck    │    │  Precheck    │
│  Instance 1  │    │  Instance 2  │    │  Instance 3  │
└──────┬───────┘    └──────┬───────┘    └──────┬───────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                           ▼
                  ┌────────────────┐
                  │  Core Service  │
                  │  (Stateless)   │
                  └────────┬───────┘
                           │
                           ▼
                  ┌────────────────┐
                  │   Database     │
                  │ (Replicated)   │
                  └────────────────┘
```

**Horizontal Scaling:**
- Services are stateless (except database)
- Can run multiple instances behind load balancer
- Core service can be replicated
- Database can use read replicas

**Vertical Scaling:**
- Increase container resources (CPU, memory)
- Optimize neural network size
- Use GPU acceleration for core service (future)

---

**End of Architecture Diagrams**
