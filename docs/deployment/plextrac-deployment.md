# Plextrac Connector Deployment Guide

## Overview

This guide covers deploying the Plextrac connector in various environments, from development to production. It includes configuration, monitoring, and maintenance procedures.

## Deployment Environments

### Development Environment

**Purpose:** Local development and testing
**Components:** All services running locally

**Setup:**
```bash
# 1. Start all services
cd "Project Hermes" && python3 manage.py runserver 8011 &
cd "Project Astra" && npm run dev &
cd "Project Aegis" && python3 manage.py runserver 8000 &
cd "Project Magellan" && python3 manage.py runserver 8020 &
cd "Project Pioneer" && python3 manage.py runserver 8030 &

# 2. Start Celery worker
cd "Project Hermes" && celery -A hermes_service worker --loglevel=info &

# 3. Start Redis (if not running)
redis-server
```

**Configuration:**
```python
# settings.py
DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Celery
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'

# Plextrac
PLEXTRAC_TEST_MODE = True
PLEXTRAC_MOCK_RESPONSES = True
```

### Staging Environment

**Purpose:** Pre-production testing with real Plextrac instance
**Components:** Containerized services on staging infrastructure

**Docker Compose Setup:**
```yaml
# docker-compose.staging.yml
version: '3.8'
services:
  hermes:
    build: ./Project Hermes
    environment:
      - DEBUG=False
      - PLEXTRAC_TEST_MODE=False
      - CELERY_BROKER_URL=redis://redis:6379/0
    depends_on:
      - redis
      - postgres
  
  astra:
    build: ./Project Astra
    environment:
      - NODE_ENV=staging
      - NEXT_PUBLIC_HERMES_URL=http://hermes:8011
    depends_on:
      - hermes
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=aspm_staging
      - POSTGRES_USER=aspm
      - POSTGRES_PASSWORD=staging_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  celery:
    build: ./Project Hermes
    command: celery -A hermes_service worker --loglevel=info
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/0
    depends_on:
      - redis
      - postgres

volumes:
  postgres_data:
```

**Deployment Commands:**
```bash
# Build and deploy
docker-compose -f docker-compose.staging.yml build
docker-compose -f docker-compose.staging.yml up -d

# Run migrations
docker-compose -f docker-compose.staging.yml exec hermes python manage.py migrate

# Load integration providers
docker-compose -f docker-compose.staging.yml exec hermes python manage.py load_providers

# Check status
docker-compose -f docker-compose.staging.yml ps
```

### Production Environment

**Purpose:** Live production deployment
**Components:** Kubernetes cluster with high availability

**Kubernetes Manifests:**
```yaml
# k8s/plextrac-connector.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: plextrac-connector
  namespace: aspm-production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: plextrac-connector
  template:
    metadata:
      labels:
        app: plextrac-connector
    spec:
      containers:
      - name: hermes
        image: aspm/hermes:latest
        ports:
        - containerPort: 8011
        env:
        - name: DEBUG
          value: "False"
        - name: PLEXTRAC_TEST_MODE
          value: "False"
        - name: CELERY_BROKER_URL
          valueFrom:
            secretKeyRef:
              name: aspm-secrets
              key: redis-url
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /api/v1/integrations/healthz
            port: 8011
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/integrations/readyz
            port: 8011
          initialDelaySeconds: 5
          periodSeconds: 5

---
apiVersion: v1
kind: Service
metadata:
  name: plextrac-connector-service
  namespace: aspm-production
spec:
  selector:
    app: plextrac-connector
  ports:
  - port: 8011
    targetPort: 8011
  type: ClusterIP

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: plextrac-celery-worker
  namespace: aspm-production
spec:
  replicas: 2
  selector:
    matchLabels:
      app: plextrac-celery-worker
  template:
    metadata:
      labels:
        app: plextrac-celery-worker
    spec:
      containers:
      - name: celery
        image: aspm/hermes:latest
        command: ["celery", "-A", "hermes_service", "worker", "--loglevel=info"]
        env:
        - name: CELERY_BROKER_URL
          valueFrom:
            secretKeyRef:
              name: aspm-secrets
              key: redis-url
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "250m"
```

**Deployment Commands:**
```bash
# Apply manifests
kubectl apply -f k8s/plextrac-connector.yaml

# Check deployment status
kubectl get pods -n aspm-production -l app=plextrac-connector
kubectl get pods -n aspm-production -l app=plextrac-celery-worker

# View logs
kubectl logs -f deployment/plextrac-connector -n aspm-production
kubectl logs -f deployment/plextrac-celery-worker -n aspm-production

# Scale if needed
kubectl scale deployment plextrac-connector --replicas=5 -n aspm-production
```

## Configuration Management

### Environment Variables

**Required Variables:**
```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# Redis
REDIS_URL=redis://host:6379/0

# Plextrac
PLEXTRAC_TEST_MODE=False
PLEXTRAC_DEFAULT_BATCH_SIZE=100
PLEXTRAC_DEFAULT_SYNC_INTERVAL=3600

# Security
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret

# Monitoring
SENTRY_DSN=https://your-sentry-dsn
PROMETHEUS_ENABLED=True
```

**Optional Variables:**
```bash
# Performance
CELERY_WORKER_CONCURRENCY=4
CELERY_TASK_TIME_LIMIT=1800
CELERY_TASK_SOFT_TIME_LIMIT=1500

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Features
PLEXTRAC_ENABLE_PUSH=True
PLEXTRAC_ENABLE_PULL=True
PLEXTRAC_CUSTOM_FIELD_VALIDATION=warn
```

### Secrets Management

**Using Kubernetes Secrets:**
```bash
# Create secret
kubectl create secret generic aspm-secrets \
  --from-literal=database-url="postgresql://user:pass@host:5432/dbname" \
  --from-literal=redis-url="redis://host:6379/0" \
  --from-literal=secret-key="your-secret-key" \
  --namespace=aspm-production

# Update secret
kubectl patch secret aspm-secrets \
  --patch='{"data":{"secret-key":"'$(echo -n "new-secret-key" | base64)'"}}' \
  --namespace=aspm-production
```

**Using AWS Secrets Manager:**
```python
# settings.py
import boto3
import json

def get_secret(secret_name):
    client = boto3.client('secretsmanager', region_name='us-west-2')
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response['SecretString'])

secrets = get_secret('aspm/plextrac-connector')
DATABASE_URL = secrets['database_url']
REDIS_URL = secrets['redis_url']
SECRET_KEY = secrets['secret_key']
```

## Monitoring & Observability

### Health Checks

**Application Health:**
```python
# healthz endpoint
GET /api/v1/integrations/healthz
Response: {"status": "healthy", "timestamp": "2025-10-20T10:00:00Z"}

# readyz endpoint  
GET /api/v1/integrations/readyz
Response: {"status": "ready", "dependencies": {"database": "ok", "redis": "ok"}}
```

**Kubernetes Health Checks:**
```yaml
livenessProbe:
  httpGet:
    path: /api/v1/integrations/healthz
    port: 8011
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /api/v1/integrations/readyz
    port: 8011
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 3
```

### Metrics Collection

**Prometheus Metrics:**
```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Sync metrics
sync_jobs_total = Counter('plextrac_sync_jobs_total', 'Total sync jobs', ['status'])
sync_duration_seconds = Histogram('plextrac_sync_duration_seconds', 'Sync duration')
findings_synced_total = Counter('plextrac_findings_synced_total', 'Total findings synced')
api_requests_total = Counter('plextrac_api_requests_total', 'API requests', ['method', 'status'])

# System metrics
active_connectors = Gauge('plextrac_active_connectors', 'Active connectors')
last_sync_timestamp = Gauge('plextrac_last_sync_timestamp', 'Last sync timestamp')
```

**Grafana Dashboard:**
```json
{
  "dashboard": {
    "title": "Plextrac Connector Metrics",
    "panels": [
      {
        "title": "Sync Jobs Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(plextrac_sync_jobs_total[5m])",
            "legendFormat": "{{status}}"
          }
        ]
      },
      {
        "title": "Sync Duration",
        "type": "graph", 
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(plextrac_sync_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      }
    ]
  }
}
```

### Logging

**Structured Logging:**
```python
# logging.py
import structlog
import logging

logger = structlog.get_logger()

# Sync job logging
logger.info(
    "sync_job_completed",
    connector_id="plextrac-123",
    job_id="job-456",
    findings_synced=150,
    duration_seconds=45.2,
    status="success"
)

# Error logging
logger.error(
    "sync_job_failed",
    connector_id="plextrac-123", 
    job_id="job-456",
    error="Connection timeout",
    retry_count=3
)
```

**Log Aggregation:**
```yaml
# fluentd config
<source>
  @type tail
  path /var/log/plextrac-connector/*.log
  pos_file /var/log/fluentd/plextrac-connector.log.pos
  tag plextrac.connector
  format json
</source>

<match plextrac.connector>
  @type elasticsearch
  host elasticsearch.logging.svc.cluster.local
  port 9200
  index_name plextrac-connector
</match>
```

### Alerting

**Alert Rules:**
```yaml
# alertmanager.yml
groups:
- name: plextrac-connector
  rules:
  - alert: PlextracSyncFailure
    expr: rate(plextrac_sync_jobs_total{status="failed"}[5m]) > 0.1
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "Plextrac sync failures detected"
      description: "Sync failure rate is {{ $value }} failures per second"

  - alert: PlextracSyncLatency
    expr: histogram_quantile(0.95, rate(plextrac_sync_duration_seconds_bucket[5m])) > 300
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Plextrac sync latency high"
      description: "95th percentile sync duration is {{ $value }} seconds"

  - alert: PlextracConnectorDown
    expr: up{job="plextrac-connector"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Plextrac connector is down"
      description: "Plextrac connector has been down for more than 1 minute"
```

## Maintenance Procedures

### Regular Maintenance

**Daily Tasks:**
```bash
# Check connector health
curl -f http://localhost:8011/api/v1/integrations/healthz

# Review sync logs
kubectl logs -f deployment/plextrac-connector -n aspm-production --since=24h

# Check failed sync jobs
kubectl exec -it deployment/plextrac-connector -n aspm-production -- \
  python manage.py shell -c "
from integrations.models import ConnectorSyncJob
failed_jobs = ConnectorSyncJob.objects.filter(status='FAILED')
print(f'Failed jobs: {failed_jobs.count()}')
"
```

**Weekly Tasks:**
```bash
# Review performance metrics
kubectl top pods -n aspm-production

# Check disk usage
kubectl exec -it deployment/plextrac-connector -n aspm-production -- df -h

# Review error rates
kubectl logs deployment/plextrac-connector -n aspm-production --since=7d | \
  grep -c "ERROR"
```

**Monthly Tasks:**
```bash
# Update dependencies
docker build --no-cache -t aspm/hermes:latest ./Project Hermes

# Review and rotate secrets
kubectl create secret generic aspm-secrets-new \
  --from-literal=secret-key="$(openssl rand -base64 32)" \
  --namespace=aspm-production

# Database maintenance
kubectl exec -it deployment/plextrac-connector -n aspm-production -- \
  python manage.py dbshell -c "VACUUM ANALYZE;"
```

### Backup & Recovery

**Database Backup:**
```bash
# Create backup
kubectl exec -it deployment/postgres -n aspm-production -- \
  pg_dump -U aspm aspm_production > backup-$(date +%Y%m%d).sql

# Restore backup
kubectl exec -i deployment/postgres -n aspm-production -- \
  psql -U aspm aspm_production < backup-20251020.sql
```

**Configuration Backup:**
```bash
# Backup Kubernetes configs
kubectl get all -n aspm-production -o yaml > k8s-backup-$(date +%Y%m%d).yaml

# Backup secrets
kubectl get secrets -n aspm-production -o yaml > secrets-backup-$(date +%Y%m%d).yaml
```

### Scaling Procedures

**Horizontal Scaling:**
```bash
# Scale connector pods
kubectl scale deployment plextrac-connector --replicas=5 -n aspm-production

# Scale Celery workers
kubectl scale deployment plextrac-celery-worker --replicas=3 -n aspm-production

# Check resource usage
kubectl top nodes
kubectl top pods -n aspm-production
```

**Vertical Scaling:**
```yaml
# Update resource limits
apiVersion: apps/v1
kind: Deployment
metadata:
  name: plextrac-connector
spec:
  template:
    spec:
      containers:
      - name: hermes
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

## Troubleshooting

### Common Issues

#### 1. High Memory Usage

**Symptoms:**
- Pods getting OOMKilled
- Slow response times
- High memory metrics

**Solutions:**
```bash
# Check memory usage
kubectl top pods -n aspm-production

# Increase memory limits
kubectl patch deployment plextrac-connector -n aspm-production -p '
{"spec":{"template":{"spec":{"containers":[{"name":"hermes","resources":{"limits":{"memory":"2Gi"}}}]}}}}
'

# Check for memory leaks
kubectl exec -it deployment/plextrac-connector -n aspm-production -- \
  python -c "import psutil; print(psutil.virtual_memory())"
```

#### 2. Database Connection Issues

**Symptoms:**
- Connection timeout errors
- Database connection pool exhausted
- Slow queries

**Solutions:**
```bash
# Check database connections
kubectl exec -it deployment/plextrac-connector -n aspm-production -- \
  python manage.py dbshell -c "SELECT count(*) FROM pg_stat_activity;"

# Restart connector pods
kubectl rollout restart deployment/plextrac-connector -n aspm-production

# Check database logs
kubectl logs deployment/postgres -n aspm-production --since=1h
```

#### 3. Celery Worker Issues

**Symptoms:**
- Tasks stuck in queue
- Worker processes dying
- High task latency

**Solutions:**
```bash
# Check Celery status
kubectl exec -it deployment/plextrac-celery-worker -n aspm-production -- \
  celery -A hermes_service inspect active

# Restart workers
kubectl rollout restart deployment/plextrac-celery-worker -n aspm-production

# Check Redis queue
kubectl exec -it deployment/redis -n aspm-production -- \
  redis-cli llen celery
```

### Performance Tuning

**Database Optimization:**
```sql
-- Add indexes for sync queries
CREATE INDEX CONCURRENTLY idx_findings_connector_created 
ON findings(connector_id, created_at);

CREATE INDEX CONCURRENTLY idx_connector_mappings_sync 
ON connector_mappings(connector_id, auto_sync_enabled, last_sync_at);

-- Analyze tables
ANALYZE findings;
ANALYZE connector_mappings;
ANALYZE connector_sync_jobs;
```

**Application Tuning:**
```python
# settings.py
# Increase connection pool
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'OPTIONS': {
            'MAX_CONNS': 20,
            'MIN_CONNS': 5,
        }
    }
}

# Celery optimization
CELERY_WORKER_CONCURRENCY = 4
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
```

## Security Considerations

### Network Security

**Firewall Rules:**
```bash
# Allow outbound HTTPS to Plextrac
iptables -A OUTPUT -p tcp --dport 443 -d plextrac.com -j ACCEPT

# Block unnecessary outbound connections
iptables -A OUTPUT -p tcp --dport 80 -j DROP
iptables -A OUTPUT -p tcp --dport 22 -j DROP
```

**TLS Configuration:**
```python
# settings.py
# Enforce TLS 1.2+
import ssl
ssl_context = ssl.create_default_context()
ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2
ssl_context.check_hostname = True
ssl_context.verify_mode = ssl.CERT_REQUIRED
```

### Access Control

**RBAC Configuration:**
```yaml
# rbac.yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: plextrac-connector-role
  namespace: aspm-production
rules:
- apiGroups: [""]
  resources: ["secrets", "configmaps"]
  verbs: ["get", "list"]
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: plextrac-connector-binding
  namespace: aspm-production
subjects:
- kind: ServiceAccount
  name: plextrac-connector-sa
  namespace: aspm-production
roleRef:
  kind: Role
  name: plextrac-connector-role
  apiGroup: rbac.authorization.k8s.io
```

### Data Protection

**Encryption at Rest:**
```yaml
# Enable encryption for secrets
apiVersion: v1
kind: Secret
metadata:
  name: aspm-secrets
  namespace: aspm-production
type: Opaque
data:
  database-url: <base64-encoded-encrypted-url>
  redis-url: <base64-encoded-encrypted-url>
```

**Encryption in Transit:**
```python
# settings.py
# Force HTTPS for all connections
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
```

## Disaster Recovery

### Recovery Procedures

**Complete System Recovery:**
```bash
# 1. Restore database
kubectl exec -i deployment/postgres -n aspm-production -- \
  psql -U aspm aspm_production < backup-20251020.sql

# 2. Restore configurations
kubectl apply -f k8s-backup-20251020.yaml

# 3. Restore secrets
kubectl apply -f secrets-backup-20251020.yaml

# 4. Restart services
kubectl rollout restart deployment/plextrac-connector -n aspm-production
kubectl rollout restart deployment/plextrac-celery-worker -n aspm-production

# 5. Verify recovery
kubectl get pods -n aspm-production
curl -f http://localhost:8011/api/v1/integrations/healthz
```

**Partial Recovery (Connector Only):**
```bash
# 1. Scale down connector
kubectl scale deployment plextrac-connector --replicas=0 -n aspm-production

# 2. Restore connector data
kubectl exec -i deployment/postgres -n aspm-production -- \
  psql -U aspm aspm_production -c "
  DELETE FROM connector_mappings WHERE connector_id IN (
    SELECT id FROM connectors WHERE provider_id = 'plextrac'
  );
  "

# 3. Scale back up
kubectl scale deployment plextrac-connector --replicas=3 -n aspm-production

# 4. Re-run initial sync
kubectl exec -it deployment/plextrac-connector -n aspm-production -- \
  python manage.py shell -c "
from integrations.tasks import sync_plextrac_findings
sync_plextrac_findings.delay('recovery-job-id', [])
  "
```

---

*Last updated: October 2025*
*Version: 1.0*
