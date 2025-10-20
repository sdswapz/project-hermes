# Project Hermes Disaster Recovery Procedures

Hermes orchestrates security tool integrations and feeds Pioneer + Magellan. Target objectives:
- **RPO**: ≤ 10 minutes (Postgres + Redis snapshots)
- **RTO**: ≤ 60 minutes for full ingestion pipeline restoration

## 1. Pre-Incident Preparedness
- **Database Backups**: PostgreSQL continuous PITR + nightly logical dump (`hermes_<date>.sql.gz`) stored in encrypted S3 bucket `gosentrix-dr/hermes`
- **Redis**: AOF replication to warm standby cluster; weekly restore test
- **Evidence Store**: Versioned S3 bucket with cross-region replication
- **Vault Secrets**: Connector credentials replicated to DR region using Vault Replication
- **Runbook Validation**: Quarterly tabletop exercise covering top 10 connectors

## 2. Incident Classification
| Severity | Scenario | Example |
| --- | --- | --- |
| SEV-1 | Complete ingestion outage | Postgres unavailable, all sync jobs failing |
| SEV-2 | Partial connector outage | Specific vendor API down (e.g., CrowdStrike) |
| SEV-3 | Degraded throughput | Queue backlog > 5k but progressing |

## 3. Recovery Workflow (SEV-1)
1. **Declare Incident** via PagerDuty (`Hermes Integrations`) and Slack `#flyby-incident`
2. **Pause Scheduler**: `python manage.py set_maintenance_mode on` (stops new jobs)
3. **Database Failover**
   - Promote standby cluster (`terraform apply -target=module.hermes_db`)
   - Restore to latest safe timestamp if corruption detected
4. **Redis Promotion**
   - `redis-cli -h <replica> SLAVEOF NO ONE`
   - Restore from latest AOF if data loss observed
5. **Application Redeploy**
   - Trigger ArgoCD sync for `hermes-api`, `hermes-workers`, `hermes-beat`
6. **Resume Scheduler**
   - `python manage.py set_maintenance_mode off`
   - Kick critical jobs manually: `python manage.py launch_job --connector crowdstrike`
7. **Validate**
   - Health endpoints (`/health/ready`, `/health/tasks`)
   - Synthetic export to Pioneer (`manage.py replay_export --sync-id smoke`)
   - Check Grafana `Hermes - Queue Depth` panel returns to baseline

## 4. Partial Connector Outage
- Pause affected connector(s): `python manage.py pause_connector --slug <tool>`
- Notify customer success + impacted tenants
- Raise vendor ticket and capture status
- Once resolved, resume `python manage.py resume_connector --slug <tool>` and trigger catch-up job

## 5. Communication Plan
- StatusPage updates every 30 minutes for SEV-1/2
- Direct tenant notifications for compliance-critical feeds (SOX/SOC2)
- Postmortem within 5 business days using template `docs/postmortems/Hermes.md`

## 6. Metrics to Monitor During Recovery
- `queue_depth{queue="ingest"}` and `queue_depth{queue="export"}`
- `connector_success_rate`
- `pioneer_export_latency_seconds`
- `audit_events_published_total`

## 7. Post-Recovery
- Reconcile missed exports (use `replay_export`)
- Validate connector credentials (rotate if compromised)
- Update lessons learned and adjust automation scripts
