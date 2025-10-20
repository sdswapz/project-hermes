# Project Hermes Infrastructure Requirements

Hermes is a Django + Celery application that orchestrates integrations, handles connector lifecycles, and exports normalized findings. This document summarizes production infrastructure needs.

## 1. Application Tier
- **Runtime**: Python 3.10, Django 4.2, DRF, Celery 5.3
- **Deployments**: 
  - API pods (`hermes-api`): min 3 replicas, 500m CPU / 1 GiB RAM each
  - Celery workers: min 4 replicas, 1 CPU / 1.5 GiB RAM each (autoscale via KEDA on queue depth)
  - Celery beat scheduler: 1 replica, 250m CPU / 512 MiB RAM
- **Container Image**: `ghcr.io/gosentrix/hermes:<tag>`
- **Secrets**: Managed via Vault (`secret/hermes/<env>`) or Kubernetes Secrets

## 2. Data Storage
- **Primary Database**: PostgreSQL 13+ (Aurora or equivalent)
  - Multi-AZ deployment with 200 GB storage (auto-scale)
  - PITR enabled with 7-day retention
  - Recommended parameters: `max_connections=400`, `statement_timeout=60s`
- **Object Storage**: Evidence payloads stored encrypted in S3 bucket `gosentrix-hermes-evidence-<env>`

## 3. Messaging & Caching
- **Redis 6.2** (cluster disabled) for Celery broker + result backend
  - 3-node HA (1 primary, 2 replicas), `notify-keyspace-events Ex`
  - Persistence: `appendonly yes`, `appendfsync everysec`
- **Kafka** (optional) for streaming outbound notifications: topic `hermes.notifications`

## 4. Networking
- Exposed internally behind Cassini routes (`/api/hermes/*`)
- Outbound internet access via NAT with egress allowlist per connector
- VPN / VPC endpoints for enterprise connectors that require private connectivity
- Webhook ingress endpoints secured with `hermes-hmac-validator`

## 5. Observability
- **Metrics**: Prometheus scrape `/metrics` (exporter via Django middleware + Celery)
- **Logs**: Structured JSON to Fluent Bit → Loki/ELK (`logs/hermes_service.log`, `logs/celery/*.log`)
- **Tracing**: OpenTelemetry instrumentation to Tempo (service name `hermes-service`)
- **Dashboards**: Grafana `Hermes - Connector Health`, `Hermes - Queue Depth`

## 6. Integrations
- **Aegis**: Requires internal token exchange for API requests (configure `AEGIS_BASE_URL`, `Aegis-Internal-Token`)
- **Pioneer**: HMAC secret stored in Vault path `secret/hermes/pioneer`
- **Cassini**: Kong route definitions maintained in `Project Cassini/kong/services/hermes.yaml`

## 7. CI/CD
- GitHub Actions workflow `.github/workflows/hermes-deploy.yml`
- Steps: lint → unit tests → integration suite (`pytest integrations/tests`) → container build → deploy via ArgoCD
- Feature flags managed through LaunchDarkly project `hermes-integrations`

## 8. Compliance
- Connector credentials stored in HashiCorp Vault with dynamic lease (12h)
- Quarterly penetration testing on webhook endpoints
- GDPR: opt-out handling for tenant data purge via `python manage.py purge_tenant_data --tenant <id>`

Review and update as new connectors or infrastructure components are introduced.
