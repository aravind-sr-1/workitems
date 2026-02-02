# Quick Reference: Dynamic Org Rules

## Setup (One-Time)

```bash
# 1. Deploy Redis
kubectl apply -f k8s/redis.yaml

# 2. Verify Redis is running
kubectl get pods | grep redis
kubectl logs redis-0

# 3. Update .env with Redis configuration
REDIS_URL=redis://redis-service:6379/0
REDIS_CACHE_TTL=1800
MONGODB_COLLECTION_ORG_RULES=org_decision_rules
ADMIN_API_KEY=your-secure-key

# 4. Migrate existing YAML rules to MongoDB
python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml \
  --version v1_initial

# 5. Restart precheck processor pods
kubectl rollout restart deployment precheck-processor
```

## Common Operations

### View Current Rules

```bash
# Via API
curl http://your-api-host:8080/api/org-rules

# Via Script
python scripts/migrate_org_rules_to_mongodb.py view

# Via MongoDB
kubectl exec -it mongodb-pod -- mongosh precheck_ai_db \
  --eval "db.org_decision_rules.findOne({active: true})"
```

### Update Organization Thresholds

```bash
# Quick update for OrgA
curl -X POST http://your-api-host:8080/api/org-rules/OrgA \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{
    "auto_approve_threshold": 0.95,
    "auto_reject_threshold": 0.15
  }'
```

### Update Complete Rules

```bash
# Full rules update
curl -X PUT http://your-api-host:8080/api/org-rules \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d @updated_rules.json
```

### Force Cache Refresh (Urgent Updates)

```bash
# Clear cache and reload from MongoDB
curl -X POST http://your-api-host:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-key"
```

### Check Cache Status

```bash
# Via API (see 'cached' field)
curl http://your-api-host:8080/api/org-rules | jq '.cached'

# Via Redis CLI
kubectl exec -it redis-0 -- redis-cli
> EXISTS org_decision_rules
> TTL org_decision_rules
> GET org_decision_rules
```

### List Version History

```bash
# Via API
curl http://your-api-host:8080/api/org-rules/versions \
  -H "X-API-Key: your-key"

# Via Script
python scripts/migrate_org_rules_to_mongodb.py list

# Via MongoDB
kubectl exec -it mongodb-pod -- mongosh precheck_ai_db \
  --eval "db.org_decision_rules.find({}, {version:1, active:1, created_at:1}).sort({created_at:-1})"
```

## Python Quick Examples

### Update Organization

```python
import requests

api_url = "http://your-api-host:8080"
api_key = "your-secure-key"

# Update OrgA thresholds
response = requests.post(
    f"{api_url}/api/org-rules/OrgA",
    json={
        "auto_approve_threshold": 0.92,
        "auto_reject_threshold": 0.18,
        "require_manual_review": ["CRITICAL", "HIGH"]
    },
    headers={"X-API-Key": api_key}
)

print(response.json())
# {'success': True, 'version': 'v20260128_..._org_OrgA'}
```

### Get Current Rules

```python
response = requests.get(f"{api_url}/api/org-rules")
data = response.json()

print(f"Version: {data['version']}")
print(f"Cached: {data['cached']}")
print(f"Organizations: {list(data['rules']['organizations'].keys())}")
```

### Direct MongoDB Update (Advanced)

```python
from pymongo import MongoClient

client = MongoClient("mongodb://mongodb-service:27017")
db = client.precheck_ai_db
collection = db.org_decision_rules

# Get current active rules
current = collection.find_one({"active": True})

# Deactivate current
collection.update_one(
    {"_id": current["_id"]},
    {"$set": {"active": False}}
)

# Insert new version
new_rules = {
    **current,  # Copy existing rules
    "_id": None,  # Remove old ID
    "organizations": {
        **current["organizations"],
        "OrgA": {
            "auto_approve_threshold": 0.95,
            "auto_reject_threshold": 0.15
        }
    },
    "version": "v20260128_manual_update",
    "active": True,
    "updated_at": datetime.utcnow().isoformat()
}

collection.insert_one(new_rules)

# Don't forget to clear Redis cache!
# Use: curl -X POST .../api/org-rules/cache/refresh
```

## Troubleshooting Quick Fixes

### Rules Not Updating

```bash
# 1. Check Redis cache TTL
kubectl exec -it redis-0 -- redis-cli TTL org_decision_rules

# 2. Force cache refresh
curl -X POST http://your-api-host:8080/api/org-rules/cache/refresh \
  -H "X-API-Key: your-key"

# 3. Verify MongoDB has new rules
kubectl exec -it mongodb-pod -- mongosh precheck_ai_db \
  --eval "db.org_decision_rules.find({active: true}).sort({updated_at: -1}).limit(1)"
```

### Redis Connection Issues

```bash
# Check Redis pod
kubectl get pods | grep redis
kubectl logs redis-0

# Test Redis connection from app pod
kubectl exec -it precheck-processor-xxx -- sh
> apk add redis
> redis-cli -h redis-service -p 6379 ping
```

### MongoDB Rules Missing

```bash
# Re-migrate from YAML
python scripts/migrate_org_rules_to_mongodb.py migrate \
  --file config/org_decision_rules.yaml

# Verify
python scripts/migrate_org_rules_to_mongodb.py view
```

## Performance Checks

```bash
# Check Redis memory usage
kubectl exec -it redis-0 -- redis-cli INFO memory

# Check cache hit rate (app logs)
kubectl logs precheck-processor-xxx | grep "org_rules"

# Monitor API response times
curl -w "@curl-format.txt" http://your-api-host:8080/api/org-rules
```

## Security Checklist

- [ ] `ADMIN_API_KEY` stored in Kubernetes secret
- [ ] Network policies restrict Redis access
- [ ] MongoDB has authentication enabled
- [ ] API key rotated regularly
- [ ] Access logs monitored for rule changes
- [ ] Version history reviewed monthly

## Deployment Workflow

### Development
```bash
# 1. Update rules via API
# 2. Test with sample events
# 3. Verify decisions
# 4. Document changes
```

### Staging
```bash
# 1. Apply dev changes
# 2. Run full test suite
# 3. Load test with production-like data
# 4. Validate metrics
```

### Production
```bash
# 1. Schedule maintenance window (optional, no restart needed)
# 2. Backup current rules (version history)
# 3. Apply changes via API
# 4. Force cache refresh if urgent
# 5. Monitor metrics for 1 hour
# 6. Rollback if issues detected
```

## Backup and Recovery

### Backup Current Rules

```bash
# Export from MongoDB
kubectl exec -it mongodb-pod -- mongosh precheck_ai_db \
  --eval "printjson(db.org_decision_rules.findOne({active: true}))" \
  > backup_rules_$(date +%Y%m%d).json

# Or via API
curl http://your-api-host:8080/api/org-rules \
  | jq '.rules' > backup_rules_$(date +%Y%m%d).json
```

### Restore Rules

```bash
# Via API
curl -X PUT http://your-api-host:8080/api/org-rules \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d @backup_rules_20260128.json
```

## Monitoring Dashboards

Create alerts for:
- Cache hit rate < 90%
- Redis unavailable
- MongoDB connection errors
- Rule version changes (audit)
- Unusual threshold changes

## Resources

- Full Documentation: [DYNAMIC_ORG_RULES.md](DYNAMIC_ORG_RULES.md)
- API Reference: [API_REFERENCE.md](API_REFERENCE.md)
- Migration Script: [scripts/migrate_org_rules_to_mongodb.py](scripts/migrate_org_rules_to_mongodb.py)
- Manager Class: [services/org_rules_manager.py](services/org_rules_manager.py)
