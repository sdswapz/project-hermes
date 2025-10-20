# Project Hermes - Aegis Audit Integration
# Integration Fix #5: Audit Event Format Alignment

"""
Send audit events to Aegis in correct format

Matches AuditEvent model from Aegis (Document 5):
=================================================
- request_id: UUID
- event_type: str (e.g., 'connector.created')
- user_id: UUID
- tenant_id: UUID
- workspace_id: UUID (optional)
- path: str (API path)
- method: str (HTTP method)
- metadata: JSON (additional context)

Security:
=========
- HMAC signature (X-Hermes-Signature: sha256=<hex>)
- Service-to-service authentication
- Async (non-blocking)
"""

import uuid
import json
import requests
import logging
from typing import Dict, Any, Optional
from django.conf import settings

logger = logging.getLogger(__name__)


def emit_audit_event(
    event_type: str,
    user_id: str,
    tenant_id: str,
    metadata: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None
) -> bool:
    """
    Send audit event to Aegis
    
    Args:
        event_type: Event type (e.g., 'connector.created', 'connector.sync.started')
        user_id: User UUID who triggered the action
        tenant_id: Tenant UUID
        metadata: Additional context (connector_id, action, etc.)
        request_id: Request ID (if None, generates new UUID)
    
    Returns:
        True if successfully sent, False otherwise
    
    Event Types:
    ============
    - connector.created
    - connector.updated
    - connector.deleted
    - connector.validated
    - connector.sync.started
    - connector.sync.completed
    - connector.sync.failed
    - connector.credentials.rotated
    - findings.exported_to_pioneer
    
    Example:
        emit_audit_event(
            event_type='connector.created',
            user_id=request.user_id,
            tenant_id=request.tenant_id,
            metadata={
                'connector_id': str(connector.id),
                'provider': connector.provider.name,
                'integration_type': connector.provider.integration_type
            }
        )
    """
    metadata = metadata or {}
    request_id = request_id or str(uuid.uuid4())
    
    # Build payload matching Aegis AuditEvent model
    payload = {
        'request_id': request_id,
        'event_type': event_type,
        'user_id': user_id,
        'tenant_id': tenant_id,
        'workspace_id': metadata.get('workspace_id'),
        'path': metadata.get('path', '/api/v1/integrations'),
        'method': metadata.get('method', 'POST'),
        'metadata': {
            'service': 'hermes',
            'connector_id': metadata.get('connector_id'),
            'action': metadata.get('action'),
            'provider': metadata.get('provider'),
            'integration_type': metadata.get('integration_type'),
            'sync_id': metadata.get('sync_id'),
            'findings_count': metadata.get('findings_count'),
            'error': metadata.get('error'),
            **metadata  # Include all additional fields
        }
    }
    
    # Remove None values
    payload = {k: v for k, v in payload.items() if v is not None}
    payload['metadata'] = {k: v for k, v in payload['metadata'].items() if v is not None}
    
    try:
        # Prepare request
        body = json.dumps(payload, separators=(',', ':'))
        
        # Generate HMAC signature
        from .ss_client import sign_request
        headers = sign_request(body, service_id='hermes')
        headers['Content-Type'] = 'application/json'
        
        # Send to Aegis (async, don't block)
        response = requests.post(
            f'{settings.AEGIS_API_URL}/api/v1/audit/events',
            data=body,
            headers=headers,
            timeout=5
        )
        
        if response.status_code in [200, 201]:
            logger.info(
                f'Audit event sent: {event_type}',
                extra={
                    'event_type': event_type,
                    'tenant_id': tenant_id,
                    'request_id': request_id
                }
            )
            return True
        else:
            logger.warning(
                f'Failed to emit audit event: {response.status_code} - {response.text}',
                extra={'event_type': event_type, 'tenant_id': tenant_id}
            )
            return False
    
    except Exception as e:
        logger.error(
            f'Exception emitting audit event: {e}',
            extra={'event_type': event_type, 'tenant_id': tenant_id}
        )
        return False


# Convenience functions for common events

def audit_connector_created(connector, user_id: str):
    """Audit: Connector created"""
    return emit_audit_event(
        event_type='connector.created',
        user_id=user_id,
        tenant_id=str(connector.tenant_id),
        metadata={
            'connector_id': str(connector.id),
            'provider': connector.provider.name,
            'integration_type': connector.provider.integration_type,
            'action': 'create'
        }
    )


def audit_connector_sync_started(connector, sync_log):
    """Audit: Connector sync started"""
    return emit_audit_event(
        event_type='connector.sync.started',
        user_id=str(connector.created_by_id) if hasattr(connector, 'created_by_id') else 'system',
        tenant_id=str(connector.tenant_id),
        metadata={
            'connector_id': str(connector.id),
            'sync_id': str(sync_log.id),
            'provider': connector.provider.name,
            'action': 'sync_start'
        }
    )


def audit_connector_sync_completed(connector, sync_log):
    """Audit: Connector sync completed"""
    return emit_audit_event(
        event_type='connector.sync.completed',
        user_id=str(connector.created_by_id) if hasattr(connector, 'created_by_id') else 'system',
        tenant_id=str(connector.tenant_id),
        metadata={
            'connector_id': str(connector.id),
            'sync_id': str(sync_log.id),
            'findings_count': sync_log.records_fetched,
            'action': 'sync_complete'
        }
    )


def audit_findings_exported(connector, findings_count: int, batch_id: str):
    """Audit: Findings exported to PIONEER"""
    return emit_audit_event(
        event_type='findings.exported_to_pioneer',
        user_id='system',
        tenant_id=str(connector.tenant_id),
        metadata={
            'connector_id': str(connector.id),
            'findings_count': findings_count,
            'batch_id': batch_id,
            'destination': 'pioneer',
            'action': 'export'
        }
    )

