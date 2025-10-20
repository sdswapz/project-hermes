# Project Hermes - Celery Configuration
# Integration Fix #7: Complete Celery Beat Schedule

import os
from celery import Celery
from celery.schedules import crontab

# Set default Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hermes_service.settings')

app = Celery('hermes')

# Load config from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all registered Django apps
app.autodiscover_tasks()

# =====================================
# CELERY BEAT SCHEDULE
# =====================================
app.conf.beat_schedule = {
    # ============================================
    # 1. Sync artifacts from all active connectors
    # ============================================
    'sync-all-active-connectors': {
        'task': 'integrations.tasks.sync_connector_artifacts',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
        'options': {
            'expires': 14 * 60,  # Expire after 14 minutes (avoid overlap)
            'queue': 'sync',
            'priority': 5
        },
        'kwargs': {}
    },
    
    # ============================================
    # 2. Check connector health
    # ============================================
    'check-connector-health': {
        'task': 'integrations.tasks.check_all_connector_health',
        'schedule': crontab(minute='*/5'),  # Every 5 minutes
        'options': {
            'expires': 4 * 60,
            'queue': 'health',
            'priority': 8  # Higher priority
        },
        'kwargs': {}
    },
    
    # ============================================
    # 3. Export pending findings to PIONEER
    # ============================================
    'export-pending-findings': {
        'task': 'integrations.tasks.export_all_pending_findings',
        'schedule': crontab(minute='*/10'),  # Every 10 minutes
        'options': {
            'expires': 9 * 60,
            'queue': 'export',
            'priority': 6
        },
        'kwargs': {}
    },
    
    # ============================================
    # 4. Cleanup old artifacts (retention policy)
    # ============================================
    'cleanup-old-artifacts': {
        'task': 'integrations.tasks.cleanup_old_artifacts',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM UTC
        'options': {
            'queue': 'maintenance',
            'priority': 2  # Low priority
        },
        'kwargs': {
            'retention_days': 90  # Delete artifacts older than 90 days
        }
    },
    
    # ============================================
    # 5. Cleanup old sync logs
    # ============================================
    'cleanup-old-sync-logs': {
        'task': 'integrations.tasks.cleanup_old_sync_logs',
        'schedule': crontab(hour=2, minute=30),  # Daily at 2:30 AM UTC
        'options': {
            'queue': 'maintenance',
            'priority': 2
        },
        'kwargs': {
            'retention_days': 30  # Keep logs for 30 days
        }
    },
    
    # ============================================
    # 6. Refresh connector credentials (auto-renewal)
    # ============================================
    'refresh-expiring-credentials': {
        'task': 'integrations.tasks.refresh_expiring_credentials',
        'schedule': crontab(hour='*/6'),  # Every 6 hours
        'options': {
            'queue': 'credentials',
            'priority': 7
        },
        'kwargs': {
            'expiry_threshold_days': 7  # Refresh if expiring within 7 days
        }
    },
    
    # ============================================
    # 7. Calculate connector metrics
    # ============================================
    'calculate-connector-metrics': {
        'task': 'integrations.tasks.calculate_connector_metrics',
        'schedule': crontab(minute=0),  # Every hour
        'options': {
            'queue': 'metrics',
            'priority': 3
        },
        'kwargs': {}
    },
    
    # ============================================
    # 8. Send health alerts
    # ============================================
    'send-health-alerts': {
        'task': 'integrations.tasks.send_health_alerts',
        'schedule': crontab(minute='*/30'),  # Every 30 minutes
        'options': {
            'queue': 'alerts',
            'priority': 9  # Highest priority
        },
        'kwargs': {
            'consecutive_failures_threshold': 3
        }
    },
}

# =====================================
# CELERY CONFIGURATION
# =====================================
app.conf.update(
    # Broker & Backend
    broker_url=os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    result_backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    
    # Task settings
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Task execution
    task_acks_late=True,  # Tasks acknowledged after completion
    task_reject_on_worker_lost=True,  # Reject tasks if worker crashes
    task_track_started=True,  # Track when task starts
    
    # Result settings
    result_expires=3600,  # Results expire after 1 hour
    result_extended=True,  # Include task arguments in results
    
    # Worker settings
    worker_prefetch_multiplier=1,  # Fetch one task at a time (for long-running tasks)
    worker_max_tasks_per_child=1000,  # Restart worker after 1000 tasks
    worker_disable_rate_limits=False,
    
    # Queue routing
    task_routes={
        'integrations.tasks.sync_connector_data': {'queue': 'sync'},
        'integrations.tasks.export_findings_to_pioneer': {'queue': 'export'},
        'integrations.tasks.validate_connector': {'queue': 'validation'},
        'integrations.tasks.check_*': {'queue': 'health'},
        'integrations.tasks.cleanup_*': {'queue': 'maintenance'},
        'integrations.tasks.refresh_*': {'queue': 'credentials'},
        'integrations.tasks.calculate_*': {'queue': 'metrics'},
        'integrations.tasks.send_*': {'queue': 'alerts'},
    },
    
    # Rate limits (tasks per time period)
    task_annotations={
        'integrations.tasks.sync_connector_data': {
            'rate_limit': '100/m',  # Max 100 syncs per minute
            'time_limit': 600,  # 10 minute timeout
            'soft_time_limit': 540,  # 9 minute soft timeout
        },
        'integrations.tasks.export_findings_to_pioneer': {
            'rate_limit': '50/m',
            'time_limit': 300,
            'soft_time_limit': 270,
        },
        'integrations.tasks.validate_connector': {
            'rate_limit': '200/m',
            'time_limit': 60,
        },
    },
    
    # Beat settings
    beat_schedule_filename='/tmp/celerybeat-schedule',
    beat_sync_every=1,  # Sync schedule to disk every task
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
)


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
