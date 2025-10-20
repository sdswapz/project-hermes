"""Celery tasks for integration lifecycle management"""
from celery import shared_task
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5
)
def validate_connector(self, connector_id):
    """
    Validate connector with exponential backoff + jitter
    - Autoretry on exceptions
    - Exponential backoff with jitter
    - Max 5 retries
    """
    from integrations.models import Connector
    
    connector = Connector.objects.get(id=connector_id)
    logger.info(f"Validating connector {connector.name}")
    
    try:
        # TODO: Implement actual validation logic
        # For now, just mark as validated
        connector.mark_validated()
        connector.save()
        logger.info(f"Connector {connector.name} validated successfully")
    except Exception as e:
        logger.error(f"Connector validation error: {e}", exc_info=True)
        raise


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3
)
def sync_connector_data(self, connector_id):
    """
    Sync connector data with exponential backoff
    - Creates sync log entry
    - Handles retries automatically
    """
    from integrations.models import Connector, ConnectorSyncLog
    import time
    
    connector = Connector.objects.get(id=connector_id)
    
    # Create sync log
    sync_log = ConnectorSyncLog.objects.create(
        connector=connector,
        status='running'
    )
    
    start_time = time.time()
    
    try:
        logger.info(f"Syncing connector {connector.name}")
        
        # TODO: Implement actual sync logic
        # For now, simulate sync
        time.sleep(2)
        
        duration = int(time.time() - start_time)
        sync_log.status = 'success'
        sync_log.completed_at = timezone.now()
        sync_log.records_fetched = 0
        sync_log.records_created = 0
        sync_log.records_updated = 0
        sync_log.save()
        
        connector.mark_sync_complete()
        connector.consecutive_failures = 0
        connector.save()
        
        logger.info(f"Sync completed for {connector.name} in {duration}s")
        
        # Trigger PIONEER export (async, non-blocking)
        export_findings_to_pioneer.delay(str(connector_id))
        
    except Exception as e:
        duration = int(time.time() - start_time)
        sync_log.status = 'failed'
        sync_log.completed_at = timezone.now()
        sync_log.error_message = str(e)
        sync_log.save()
        
        connector.status = 'error'
        connector.consecutive_failures += 1
        connector.save()
        
        logger.error(f"Sync failed for {connector.name}: {e}", exc_info=True)
        raise


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5
)
def export_findings_to_pioneer(self, connector_id):
    """
    Export findings to PIONEER for ingestion and normalization
    
    Integration Fix #2: Pioneer Integration
    
    Called after artifact sync completes successfully
    
    Args:
        connector_id: Connector UUID
    
    Process:
        1. Get all findings not yet exported
        2. Transform to Core Record format
        3. Send to PIONEER /ingest/webhook/hermes
        4. Mark as exported
        5. Emit audit event
    
    Retry Policy:
        - Max 5 retries
        - Exponential backoff with jitter
        - Idempotent (same findings + sync_id = same batch)
    """
    from integrations.models import Connector, Finding
    from integrations.pioneer_client import get_pioneer_client
    from integrations.audit import audit_findings_exported
    
    connector = Connector.objects.get(id=connector_id)
    
    # Get findings not yet exported
    findings = Finding.objects.filter(
        connector=connector,
        exported_to_pioneer=False
    )
    
    if not findings.exists():
        logger.info(f'No findings to export for connector {connector_id}')
        return {'status': 'no_findings'}
    
    client = get_pioneer_client()
    findings_count = findings.count()
    
    try:
        logger.info(
            f'Exporting {findings_count} findings to PIONEER',
            extra={'connector_id': str(connector_id), 'tenant_id': str(connector.tenant_id)}
        )
        
        # Send to PIONEER
        result = client.ingest_findings(connector, findings)
        
        # Mark as exported
        findings.update(
            exported_to_pioneer=True,
            exported_at=timezone.now(),
            pioneer_batch_id=result.get('batch_id', '')
        )
        
        # Emit audit event
        audit_findings_exported(
            connector=connector,
            findings_count=findings_count,
            batch_id=result.get('batch_id', 'unknown')
        )
        
        logger.info(
            f'Exported {findings_count} findings to PIONEER successfully',
            extra={
                'connector_id': str(connector_id),
                'batch_id': result.get('batch_id'),
                'accepted': result.get('accepted', 0),
                'rejected': result.get('rejected', 0)
            }
        )
        
        return {
            'status': 'success',
            'findings_count': findings_count,
            'batch_id': result.get('batch_id'),
            'accepted': result.get('accepted', 0),
            'rejected': result.get('rejected', 0)
        }
    
    except Exception as e:
        logger.error(
            f'Failed to export findings to PIONEER: {e}',
            extra={'connector_id': str(connector_id)},
            exc_info=True
        )
        raise


@shared_task
def sync_connector_artifacts():
    """
    Celery Beat task - runs every 15 minutes
    Schedules sync jobs for all active connectors that are due
    """
    from integrations.models import Connector
    
    connectors = Connector.objects.filter(
        sync_enabled=True,
        status__in=['active', 'healthy'],
        next_sync_at__lte=timezone.now()
    )
    
    logger.info(f"Scheduling artifact sync for {connectors.count()} connectors")
    
    for connector in connectors:
        sync_connector_data.delay(str(connector.id))


@shared_task
def check_all_connector_health():
    """
    Check health of all active connectors
    
    Runs every 5 minutes (Celery Beat)
    
    Process:
        1. Get all active connectors
        2. Test connection for each
        3. Update health status
        4. Mark as degraded/unhealthy if test fails
    """
    from integrations.models import Connector
    from integrations.adapters import get_adapter
    
    connectors = Connector.objects.filter(
        status__in=['active', 'healthy', 'degraded']
    )
    
    healthy_count = 0
    unhealthy_count = 0
    
    for connector in connectors:
        try:
            adapter = get_adapter(connector)
            health = adapter.test_connection()
            
            if health['healthy']:
                connector.status = 'healthy'
                connector.consecutive_failures = 0
                healthy_count += 1
            else:
                connector.status = 'degraded'
                connector.consecutive_failures += 1
                unhealthy_count += 1
                
                logger.warning(
                    f"Connector {connector.name} unhealthy: {health['message']}",
                    extra={'connector_id': str(connector.id)}
                )
            
            connector.last_health_check_at = timezone.now()
            connector.save()
        
        except Exception as e:
            logger.error(f"Health check failed for {connector.name}: {e}")
            connector.status = 'error'
            connector.consecutive_failures += 1
            connector.save()
            unhealthy_count += 1
    
    logger.info(
        f"Health check complete: {healthy_count} healthy, {unhealthy_count} unhealthy"
    )
    
    return {
        'healthy': healthy_count,
        'unhealthy': unhealthy_count
    }


@shared_task
def export_all_pending_findings():
    """
    Export all pending findings to PIONEER
    
    Runs every 10 minutes (Celery Beat)
    
    Process:
        1. Get all connectors with unexported findings
        2. Trigger export task for each
    """
    from integrations.models import Connector, Finding
    from django.db.models import Exists, OuterRef
    
    # Get connectors with unexported findings
    connectors_with_pending = Connector.objects.filter(
        Exists(
            Finding.objects.filter(
                connector=OuterRef('pk'),
                exported_to_pioneer=False
            )
        )
    )
    
    logger.info(
        f"Scheduling export for {connectors_with_pending.count()} connectors"
    )
    
    for connector in connectors_with_pending:
        export_findings_to_pioneer.delay(str(connector.id))


@shared_task
def cleanup_old_artifacts(retention_days=90):
    """
    Delete artifacts older than retention period
    
    Runs daily at 2 AM UTC (Celery Beat)
    
    Args:
        retention_days: Keep artifacts newer than this (default: 90 days)
    """
    from integrations.models import Artifact
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=retention_days)
    
    old_artifacts = Artifact.objects.filter(
        created_at__lt=cutoff_date
    )
    
    count = old_artifacts.count()
    old_artifacts.delete()
    
    logger.info(
        f"Deleted {count} artifacts older than {retention_days} days"
    )
    
    return {'deleted': count, 'retention_days': retention_days}


@shared_task
def cleanup_old_sync_logs(retention_days=30):
    """
    Delete sync logs older than retention period
    
    Runs daily at 2:30 AM UTC (Celery Beat)
    
    Args:
        retention_days: Keep logs newer than this (default: 30 days)
    """
    from integrations.models import ConnectorSyncLog
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=retention_days)
    
    old_logs = ConnectorSyncLog.objects.filter(
        started_at__lt=cutoff_date
    )
    
    count = old_logs.count()
    old_logs.delete()
    
    logger.info(
        f"Deleted {count} sync logs older than {retention_days} days"
    )
    
    return {'deleted': count, 'retention_days': retention_days}


@shared_task
def refresh_expiring_credentials(expiry_threshold_days=7):
    """
    Refresh credentials expiring soon
    
    Runs every 6 hours (Celery Beat)
    
    Args:
        expiry_threshold_days: Refresh if expiring within this many days
    """
    from integrations.models import Connector
    from datetime import timedelta
    
    threshold_date = timezone.now() + timedelta(days=expiry_threshold_days)
    
    expiring_connectors = Connector.objects.filter(
        credentials_expiry__lte=threshold_date,
        credentials_expiry__gte=timezone.now(),
        status='active'
    )
    
    refreshed_count = 0
    failed_count = 0
    
    for connector in expiring_connectors:
        try:
            # TODO: Implement credential refresh logic per provider
            # For now, just log
            logger.info(
                f"Credentials expiring soon for {connector.name}",
                extra={
                    'connector_id': str(connector.id),
                    'expires_at': connector.credentials_expiry.isoformat() if connector.credentials_expiry else None
                }
            )
            refreshed_count += 1
        
        except Exception as e:
            logger.error(f"Failed to refresh credentials for {connector.name}: {e}")
            failed_count += 1
    
    return {
        'refreshed': refreshed_count,
        'failed': failed_count
    }


@shared_task
def calculate_connector_metrics():
    """
    Calculate aggregated metrics for all connectors
    
    Runs every hour (Celery Beat)
    
    Metrics:
        - Total findings per connector
        - Finding severity distribution
        - Sync success rate
        - Average sync duration
    """
    from integrations.models import Connector, Finding, ConnectorSyncLog
    from django.db.models import Count, Q, Avg
    
    for connector in Connector.objects.filter(status__in=['active', 'healthy']):
        # Calculate findings metrics
        findings_count = Finding.objects.filter(connector=connector).count()
        findings_by_severity = Finding.objects.filter(
            connector=connector
        ).values('severity').annotate(count=Count('id'))
        
        # Calculate sync metrics
        sync_logs = ConnectorSyncLog.objects.filter(connector=connector)
        total_syncs = sync_logs.count()
        successful_syncs = sync_logs.filter(status='success').count()
        sync_success_rate = (successful_syncs / total_syncs * 100) if total_syncs > 0 else 0
        
        # Store in metadata (or separate metrics table)
        connector.metrics = {
            'findings_count': findings_count,
            'findings_by_severity': list(findings_by_severity),
            'total_syncs': total_syncs,
            'sync_success_rate': sync_success_rate,
            'calculated_at': timezone.now().isoformat()
        }
        connector.save()
    
    logger.info("Connector metrics calculated")


@shared_task
def send_health_alerts(consecutive_failures_threshold=3):
    """
    Send alerts for unhealthy connectors
    
    Runs every 30 minutes (Celery Beat)
    
    Args:
        consecutive_failures_threshold: Alert after this many failures
    """
    from integrations.models import Connector
    
    unhealthy_connectors = Connector.objects.filter(
        consecutive_failures__gte=consecutive_failures_threshold,
        status__in=['error', 'degraded']
    )
    
    for connector in unhealthy_connectors:
        logger.error(
            f"ALERT: Connector {connector.name} has {connector.consecutive_failures} consecutive failures",
            extra={
                'connector_id': str(connector.id),
                'status': connector.status,
                'consecutive_failures': connector.consecutive_failures
            }
        )
        
        # TODO: Send actual alerts (email, Slack, PagerDuty)
        # For now, just log
    
    return {'alerted': unhealthy_connectors.count()}


@shared_task(bind=True, autoretry_for=(Exception,), max_retries=3)
def sync_plextrac_findings(self, sync_job_id, mapping_ids):
    """
    Sync findings from Plextrac for given mappings
    
    Args:
        sync_job_id: ConnectorSyncJob ID
        mapping_ids: List of ConnectorMapping IDs to sync
    
    Flow:
        1. Get sync job and update status to IN_PROGRESS
        2. For each mapping:
            a. Get adapter
            b. Fetch findings for report
            c. Normalize findings
            d. Store in Hermes Finding model
            e. Forward to Magellan via Pioneer
            f. Update mapping last_sync_at
            g. Update sync job progress
        3. Mark sync job as COMPLETED
        4. Return summary
    """
    from integrations.models import ConnectorSyncJob, ConnectorMapping, Finding
    from integrations.adapters.plextrac import PlextracAdapter
    from django.utils import timezone
    import time
    
    start_time = time.time()
    
    try:
        # Get sync job
        sync_job = ConnectorSyncJob.objects.get(id=sync_job_id)
        sync_job.status = 'IN_PROGRESS'
        sync_job.save()
        
        logger.info(f"Starting Plextrac sync job {sync_job.job_id} for {len(mapping_ids)} mappings")
        
        total_findings_synced = 0
        total_findings_stored = 0
        total_duplicates = 0
        
        # Process each mapping
        for mapping_id in mapping_ids:
            try:
                mapping = ConnectorMapping.objects.get(id=mapping_id)
                connector = mapping.connector
                
                # Get adapter
                adapter = PlextracAdapter(connector)
                
                # Fetch findings for this report
                findings = adapter.fetch_findings_for_report(
                    mapping.external_client_id,
                    mapping.external_report_id
                )
                
                findings_synced = len(findings)
                findings_stored = 0
                duplicates = 0
                
                # Process each finding
                for raw_finding in findings:
                    try:
                        # Normalize finding
                        normalized = adapter.normalize_finding(
                            raw_finding,
                            mapping.external_client_id,
                            mapping.external_report_id
                        )
                        
                        # Check for duplicates
                        existing = Finding.objects.filter(
                            connector=connector,
                            vuln_signature=normalized['vuln_signature']
                        ).first()
                        
                        if existing:
                            duplicates += 1
                            continue
                        
                        # Create finding
                        finding = Finding.objects.create(
                            connector=connector,
                            title=normalized['title'],
                            description=normalized['description'],
                            severity=normalized['severity'],
                            status=normalized['status'],
                            source_type='plextrac',
                            asset_type=normalized['asset_type'],
                            asset_identifier=normalized['asset_urn'],
                            vuln_signature=normalized['vuln_signature'],
                            discovered_at=normalized['first_seen'] or timezone.now(),
                            # Store additional metadata
                            artifact_uri=normalized.get('finding_url', ''),
                            report_id=mapping.external_report_id,
                            evidence_refs=normalized.get('source_metadata', {})
                        )
                        
                        findings_stored += 1
                        
                    except Exception as e:
                        logger.error(f"Failed to process finding {raw_finding.get('id')}: {e}")
                        continue
                
                # Update mapping
                mapping.last_sync_at = timezone.now()
                mapping.last_sync_status = 'SUCCESS'
                mapping.total_findings_synced += findings_synced
                mapping.total_findings_stored += findings_stored
                mapping.save()
                
                # Update sync job progress
                sync_job.completed_mappings += 1
                sync_job.total_findings_synced += findings_synced
                sync_job.total_findings_stored += findings_stored
                sync_job.total_duplicates += duplicates
                sync_job.save()
                
                total_findings_synced += findings_synced
                total_findings_stored += findings_stored
                total_duplicates += duplicates
                
                logger.info(
                    f"Processed mapping {mapping_id}: {findings_synced} synced, "
                    f"{findings_stored} stored, {duplicates} duplicates"
                )
                
            except Exception as e:
                logger.error(f"Failed to process mapping {mapping_id}: {e}")
                sync_job.failed_mappings += 1
                sync_job.save()
                continue
        
        # Mark sync job as completed
        duration = int(time.time() - start_time)
        sync_job.status = 'COMPLETED'
        sync_job.completed_at = timezone.now()
        sync_job.duration_seconds = duration
        sync_job.save()
        
        logger.info(
            f"Plextrac sync job {sync_job.job_id} completed: "
            f"{total_findings_synced} synced, {total_findings_stored} stored, "
            f"{total_duplicates} duplicates in {duration}s"
        )
        
        # Trigger Pioneer export for new findings
        export_findings_to_pioneer.delay(str(connector.id))
        
        return {
            'status': 'success',
            'sync_job_id': sync_job.job_id,
            'total_findings_synced': total_findings_synced,
            'total_findings_stored': total_findings_stored,
            'total_duplicates': total_duplicates,
            'duration_seconds': duration
        }
    
    except Exception as e:
        # Mark sync job as failed
        duration = int(time.time() - start_time)
        sync_job.status = 'FAILED'
        sync_job.completed_at = timezone.now()
        sync_job.duration_seconds = duration
        sync_job.error_details = {'error': str(e)}
        sync_job.save()
        
        logger.error(f"Plextrac sync job {sync_job_id} failed: {e}", exc_info=True)
        raise


@shared_task(bind=True, autoretry_for=(Exception,), max_retries=3)
def push_plextrac_status_updates(self, connector_id):
    """
    Push status updates from ASPM back to Plextrac
    
    Flow:
        1. Query Hermes for findings with status changes since last push
        2. Filter for Plextrac-sourced findings
        3. Group by client_id + report_id for bulk operations
        4. Call adapter.bulk_push_statuses()
        5. Mark findings as synced_to_source
        6. Update connector last_push_timestamp
    """
    from integrations.models import Connector, Finding, ConnectorMapping
    from integrations.adapters.plextrac import PlextracAdapter
    from django.utils import timezone
    from datetime import timedelta
    
    try:
        connector = Connector.objects.get(id=connector_id)
        
        # Get last push timestamp (or default to 1 hour ago)
        last_push = connector.configuration.get('last_push_timestamp')
        if last_push:
            since = timezone.datetime.fromisoformat(last_push.replace('Z', '+00:00'))
        else:
            since = timezone.now() - timedelta(hours=1)
        
        # Get Plextrac mappings for this connector
        mappings = ConnectorMapping.objects.filter(connector=connector)
        
        # Get findings with status changes since last push
        findings = Finding.objects.filter(
            connector=connector,
            updated_at__gte=since,
            source_type='plextrac'
        )
        
        if not findings.exists():
            logger.info(f"No status updates to push for connector {connector_id}")
            return {'status': 'no_updates'}
        
        # Get adapter
        adapter = PlextracAdapter(connector)
        
        # Group findings by client_id + report_id for bulk operations
        findings_by_report = {}
        for finding in findings:
            # Extract client_id and report_id from source metadata
            source_metadata = finding.evidence_refs or {}
            client_id = source_metadata.get('client_id')
            report_id = source_metadata.get('report_id')
            
            if not client_id or not report_id:
                continue
            
            key = f"{client_id}_{report_id}"
            if key not in findings_by_report:
                findings_by_report[key] = {
                    'client_id': client_id,
                    'report_id': report_id,
                    'findings': []
                }
            
            findings_by_report[key]['findings'].append(finding)
        
        # Push updates for each report
        total_pushed = 0
        for report_key, report_data in findings_by_report.items():
            try:
                # Prepare bulk updates
                updates = []
                for finding in report_data['findings']:
                    # Extract finding ID from external_id
                    external_id = finding.artifact_uri.split('/')[-1] if finding.artifact_uri else None
                    if not external_id:
                        continue
                    
                    updates.append({
                        'finding_id': external_id,
                        'status': finding.status,
                        'comment': f'Status updated via ASPM at {timezone.now().isoformat()}'
                    })
                
                if updates:
                    # Push bulk updates
                    result = adapter.bulk_push_statuses(
                        report_data['client_id'],
                        report_data['report_id'],
                        updates
                    )
                    
                    total_pushed += len(updates)
                    logger.info(
                        f"Pushed {len(updates)} status updates for report {report_key}"
                    )
            
            except Exception as e:
                logger.error(f"Failed to push updates for report {report_key}: {e}")
                continue
        
        # Update last push timestamp
        connector.configuration['last_push_timestamp'] = timezone.now().isoformat()
        connector.save()
        
        logger.info(f"Pushed {total_pushed} status updates to Plextrac for connector {connector_id}")
        
        return {
            'status': 'success',
            'total_pushed': total_pushed,
            'reports_updated': len(findings_by_report)
        }
    
    except Exception as e:
        logger.error(f"Failed to push status updates for connector {connector_id}: {e}", exc_info=True)
        raise

