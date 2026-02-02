# Dynamic Organizational Rules Management

## Overview

The organizational decision rules have been enhanced to support dynamic updates without requiring pod redeployment. Rules are now stored in MongoDB with Redis caching for optimal performance.

## Architecture

```
Request → Redis Cache (30min TTL) → MongoDB → YAML Fallback
```

### Components

1. **Redis Cache**: First-level cache with 30-minute TTL for fast access
2. **MongoDB**: Primary storage with versioning and history
3. **YAML File**: Fallback for system resilience if MongoDB is unavailable

## Configuration

### Environment Variables

Add to your `.env` file:

```bash
# MongoDB Configuration
MONGODB_COLLECTION_ORG_RULES=org_decision_rules

# Redis Configuration
REDIS_URL=redis://redis-service:6379/0
REDIS_CACHE_TTL=1800  # 30 minutes in seconds

# API Security
ADMIN_API_KEY=your-secure-api-key-here
```

### Kubernetes Deployment

#### Redis Deployment

Create `k8s/redis.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: redis-service
  namespace: default
spec:
  selector:
    app: redis
  ports:
    - port: 6379
      targetPort: 6379
  type: ClusterIP
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis
  namespace: default
spec:
  serviceName: redis-service
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
        volumeMounts:
        - name: redis-data
          mountPath: /data
        command: ["redis-server", "--appendonly", "yes"]
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
  volumeClaimTemplates:
  - metadata:
      name: redis-data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 1Gi
```

Deploy Redis:

```bash
kubectl apply -f k8s/redis.yaml
```

## Migration from YAML to MongoDB

### Step 1: Initial Migration

Use the provided migration script to load your existing YAML rules into MongoDB:

```bash
# From the precheck_processor directory
python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml \
  --version v1_initial_migration
```

**Output:**
```
Migration Summary:
  Version: v1_initial_migration
  Organizations: 3
  Ingredients: 5
  Prechecks: 8
  Total sections migrated: 16
  
✓ Rules successfully migrated to MongoDB
✓ Redis cache cleared
```

### Step 2: Verify Migration

View the currently active rules:

```bash
python scripts/migrate_org_rules_to_mongodb.py view
```

List all versions:

```bash
python scripts/migrate_org_rules_to_mongodb.py list
```

## Using the REST API

### Authentication

All org rules management endpoints require API key authentication. Include the header:

```
X-API-Key: your-secure-api-key-here
```

### Get Current Rules

Retrieve the currently active org rules:

```bash
curl -X GET http://your-api-host:8080/api/org-rules
```

**Response:**
```json
{
  "rules": {
    "organizations": { ... },
    "ingredients": { ... },
    "prechecks": { ... }
  },
  "version": "v20260128_143022",
  "cached": true
}
```

### Update Complete Rules

Update the entire rules structure:

```bash
curl -X PUT http://your-api-host:8080/api/org-rules \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secure-api-key-here" \
  -d '{
    "rules_data": {
      "organizations": {
        "OrgA": {
          "auto_approve_threshold": 0.95,
          "auto_reject_threshold": 0.15,
          "require_manual_review": ["CRITICAL", "HIGH"]
        }
      }
    },
    "version": "v2026_q1_update"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Org rules updated successfully to version v2026_q1_update",
  "version": "v2026_q1_update"
}
```

### Update Organization Rules

Update rules for a specific organization:

```bash
curl -X POST http://your-api-host:8080/api/org-rules/OrgA \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secure-api-key-here" \
  -d '{
    "auto_approve_threshold": 0.90,
    "auto_reject_threshold": 0.20,
    "require_manual_review": ["CRITICAL"],
    "notifications_enabled": true
  }'
```

### Force Cache Refresh

Immediately update the Redis cache after manual MongoDB changes:

```bash
curl -X POST http://your-api-host:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-secure-api-key-here"
```

### List Rule Versions

View recent rule versions:

```bash
curl -X GET http://your-api-host:8080/api/org-rules/versions?limit=10 \
  -H "X-API-Key: your-secure-api-key-here"
```

**Response:**
```json
{
  "versions": [
    {
      "version": "v20260128_143022",
      "active": true,
      "created_at": "2026-01-28T14:30:22.123Z",
      "updated_at": "2026-01-28T14:30:22.123Z"
    },
    {
      "version": "v20260128_100000",
      "active": false,
      "created_at": "2026-01-28T10:00:00.000Z",
      "updated_at": "2026-01-28T10:00:00.000Z"
    }
  ]
}
```

## Python Client Example

```python
import requests
from typing import Dict, Any

class OrgRulesClient:
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url
        self.headers = {
            "Content-Type": "application/json",
            "X-API-Key": api_key
        }
    
    def get_rules(self) -> Dict[str, Any]:
        """Get current org rules."""
        response = requests.get(
            f"{self.api_url}/api/org-rules"
        )
        response.raise_for_status()
        return response.json()
    
    def update_rules(self, rules_data: Dict[str, Any], version: str = None):
        """Update complete rules."""
        payload = {"rules_data": rules_data}
        if version:
            payload["version"] = version
        
        response = requests.put(
            f"{self.api_url}/api/org-rules",
            json=payload,
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def update_org(self, org_name: str, org_rules: Dict[str, Any]):
        """Update rules for specific organization."""
        response = requests.post(
            f"{self.api_url}/api/org-rules/{org_name}",
            json=org_rules,
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def refresh_cache(self):
        """Force cache refresh."""
        response = requests.post(
            f"{self.api_url}/api/org-rules/cache/refresh",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()

# Usage
client = OrgRulesClient(
    api_url="http://your-api-host:8080",
    api_key="your-secure-api-key-here"
)

# Get current rules
rules = client.get_rules()
print(f"Current version: {rules['version']}")
print(f"Cached: {rules['cached']}")

# Update organization
result = client.update_org("OrgA", {
    "auto_approve_threshold": 0.92,
    "auto_reject_threshold": 0.18
})
print(f"Updated to version: {result['version']}")
```

## Using OrgRulesManager Directly

For programmatic access within the application:

```python
from services.org_rules_manager import OrgRulesManager
from config.config_loader import load

config = load()
manager = OrgRulesManager(
    mongodb_url=config.mongodb.url,
    mongodb_database=config.mongodb.database,
    redis_url=config.redis.url,
    org_rules_collection=config.mongodb.collections.get('org_rules', 'org_decision_rules'),
    cache_ttl=config.redis.cache_ttl
)

# Get active rules
rules = manager.get_active_rules()

# Update complete rules
version = manager.update_rules(new_rules_data, version="v2026_update")

# Update specific organization
version = manager.update_organization_rules("OrgA", org_rules_data)

# Update specific ingredient
version = manager.update_ingredient_rules("IngredientX", ingredient_rules)

# Update specific precheck
version = manager.update_precheck_rules("PrecheckY", precheck_rules)

# List versions
versions = manager.list_versions(limit=10)
```

## Best Practices

### 1. Version Naming Convention

Use descriptive version names:
- `v2026_q1_update`: Quarterly updates
- `v20260128_orgA_threshold_change`: Specific change description
- `v_hotfix_20260128`: Emergency fixes

### 2. Change Management

1. **Test in Development**: Always test rule changes in dev environment first
2. **Version Control**: Keep a backup of rules in git (even though they're in MongoDB)
3. **Gradual Rollout**: Update one organization at a time for major changes
4. **Monitor Impact**: Watch metrics after rule changes

### 3. Cache Strategy

- **Normal Updates**: Wait for 30-minute cache expiry (automatic)
- **Urgent Updates**: Use cache refresh endpoint for immediate effect
- **After Direct MongoDB Changes**: Always refresh cache

### 4. Rollback Procedure

To rollback to a previous version:

```python
# Get previous version
versions = manager.list_versions(limit=10)
previous_version = versions[1]  # Get second version (first is current)

# Fetch and reactivate previous rules
# (This requires additional implementation in OrgRulesManager)
```

## Monitoring

### Check Rules Status

```bash
# View current rules and cache status
curl http://your-api-host:8080/api/org-rules

# Check if Redis is caching
kubectl exec -it redis-0 -- redis-cli
> EXISTS org_decision_rules
> TTL org_decision_rules
```

### MongoDB Queries

```javascript
// Connect to MongoDB
use precheck_ai_db

// View active rules
db.org_decision_rules.findOne({active: true})

// List all versions
db.org_decision_rules.find(
  {},
  {version: 1, active: 1, created_at: 1, updated_at: 1}
).sort({created_at: -1})

// Count versions
db.org_decision_rules.countDocuments()
```

## Troubleshooting

### Rules Not Updating

1. **Check Redis Cache**: Cache may still have old rules (wait 30 min or refresh)
2. **Verify MongoDB Connection**: Ensure pods can connect to MongoDB
3. **Check API Key**: Ensure correct API key in requests
4. **Review Logs**: Check application logs for errors

### Cache Not Working

1. **Verify Redis Connection**: `kubectl get pods | grep redis`
2. **Check Redis Logs**: `kubectl logs redis-0`
3. **Test Redis**: `kubectl exec -it redis-0 -- redis-cli ping`

### Fallback to YAML

If system falls back to YAML:
- MongoDB connection failed
- No active rules in MongoDB
- Check MongoDB service status: `kubectl get pods | grep mongodb`

## Security Considerations

1. **Protect API Key**: Store `ADMIN_API_KEY` securely (Kubernetes secrets)
2. **Network Security**: Restrict API endpoint access via network policies
3. **Audit Trail**: Monitor rule changes via MongoDB version history
4. **Access Control**: Limit who can update rules in production

## Performance

- **Redis Cache Hit**: < 5ms response time
- **MongoDB Query**: 20-50ms response time
- **Cache Miss Penalty**: Initial request slower, subsequent requests fast
- **Memory Usage**: ~50-100KB per cached rules set

## API Documentation

Once deployed, view interactive API documentation:
- **Swagger UI**: http://your-api-host:8080/docs
- **ReDoc**: http://your-api-host:8080/redoc

The org rules endpoints are grouped under the "Configuration" tag.
