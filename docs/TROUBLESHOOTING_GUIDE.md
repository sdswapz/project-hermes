# Project Hermes Troubleshooting Guide

Hermes orchestrates connector lifecycles and normalizes findings from 100+ security tools. Use this guide to resolve ingestion, scheduling, and export issues quickly.

## 1. Quick Checks
- `docker-compose.hermes.yml` / Kubernetes deployment healthy (`kubectl get pods -l app=hermes`)
- Celery worker queue depth: `celery -A hermes_service inspect active` (should be < 100 tasks)
- Connectivity to Aegis token exchange: `curl -H "Authorization: Bearer <ext_jwt>" https://gateway/auth/token-exchange`
- Verify outbound access to remote tool APIs (check VPC firewall rules)

## 2. Common Issues
| Symptom | Root Cause | Resolution | Observability |
| --- | --- | --- | --- |
| Connector stuck in `needs-auth` | OAuth refresh token expired | Re-run connector secret rotation (`manage.py rotate_connector_secret --id <uuid>`) | `integration_state_changes` metric |
| Sync job retries indefinitely | Remote API rate limited or schema change | Pause job (`manage.py pause_job <id>`) and adjust throttle in connector config | Check `logs/connector_<name>.log` & Sentry issue |
| Export to Pioneer fails (401) | Internal token missing/expired | Call token exchange, ensure value in `X-Internal-Context` header | Inspect Kong request log for plugin output |
| HMAC validation error from Cassini | Shared secret mismatch | Re-sync secret via Vault path `secret/hermes/webhooks/<env>` | Cassini plugin logs `hermes-hmac-validator` |
| Audit events not visible | Celery beat stopped | Restart scheduler (`make restart-scheduler`) | Prometheus metric `audit_events_published_total` |

## 3. Diagnostics
- **Management commands**
  - `python manage.py list_integrations --status active`
  - `python manage.py validate_connector --slug <tool>`
  - `python manage.py replay_export --sync-id <uuid>`
- **Database access**
  - `sqlite3 db.sqlite3 ".tables"` (dev) or Postgres in prod (`integration_service` schema)
- **Logs**
  - Application: `logs/hermes_service.log`
  - Connector specific: `logs/connectors/<slug>.log`
  - Celery: `logs/celery/worker.log`

## 4. Emergency Actions
- To drain running jobs: `celery -A hermes_service control cancel_consumer ingest_queue`
- To clear a misbehaving connector: `manage.py reset_connector_state --id <uuid> --force`
- For mass pause (incident response): `manage.py set_maintenance_mode on`

## 5. Escalation Criteria
- ≥5 connectors simultaneously failing
- Pioneer ingestion backlog > 10k items
- SLA breach on delta ingestion (>60 mins)
- Regulatory feed (SOX/SOC2) failure lasting >15 mins

Notify integrations on-call via PagerDuty and document steps in incident ticket.
