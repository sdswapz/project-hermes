# Project Hermes - PIONEER Integration Client
# Integration Fix #2: Pioneer Integration

"""
Client for sending normalized findings to PIONEER

Implements the Core Record format from Document 4 (PIONEER Production Spec)

Integration Flow:
=================
1. Hermes syncs findings from security tool
2. Findings normalized to Hermes schema
3. PIONEERClient transforms to Core Record format
4. Sent to POST /ingest/webhook/hermes
5. PIONEER normalizes, dedupes, and exports to Magellan

Security:
=========
- HMAC signature (X-Hermes-Signature: sha256=<hex>)
- Idempotency (Idempotency-Key: hermes-sync-{sync_id})
- Internal token authentication
"""

import hmac
import hashlib
import json
import uuid
import requests
from typing import List, Dict, Any
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class PIONEERClient:
    """
    Client for sending normalized findings to PIONEER
    
    Matches Core Record schema from PIONEER Production Spec
    """
    
    def __init__(self):
        self.base_url = settings.PIONEER_API_URL
        self.webhook_secret = settings.HERMES_WEBHOOK_SECRET
    
    def ingest_findings(self, connector, findings) -> Dict[str, Any]:
        """
        Convert Hermes findings to Core Records and send to PIONEER
        
        Args:
            connector: Connector instance
            findings: QuerySet of Finding objects
        
        Returns:
            Response from PIONEER {batch_id, accepted, rejected}
        
        Raises:
            requests.HTTPError: On non-2xx response
        """
        # Transform to Core Record format
        core_records = [
            self._finding_to_core_record(finding, connector)
            for finding in findings
        ]
        
        # Prepare payload
        payload = {'records': core_records}
        body = json.dumps(payload, separators=(',', ':'))
        
        # Generate HMAC signature (matches PIONEER expectations)
        signature = self._generate_signature(body)
        
        # Generate idempotency key
        idempotency_key = f'hermes-manual-{uuid.uuid4()}'
        
        # Send to PIONEER
        logger.info(
            f'Sending {len(core_records)} findings to PIONEER',
            extra={
                'connector_id': str(connector.id),
                'tenant_id': str(connector.tenant_id),
                'idempotency_key': idempotency_key
            }
        )
        
        response = requests.post(
            f"{self.base_url}/ingest/webhook/hermes",
            data=body,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self._get_internal_token()}',
                'X-Tenant-ID': str(connector.tenant_id),
                'X-Request-ID': str(uuid.uuid4()),
                'Idempotency-Key': idempotency_key,
                'X-Hermes-Signature': f'sha256={signature}',  # Fixed format
            },
            timeout=30
        )
        
        response.raise_for_status()
        result = response.json()

        logger.info(
            f'PIONEER ingestion successful',
            extra={
                'connector_id': str(connector.id),
                'batch_id': result.get('batch_id'),
                'accepted': result.get('accepted', 0),
                'rejected': result.get('rejected', 0)
            }
        )

        return result

    def notify_export(self, batch_id: str, tenant_id: str, finding_count: int) -> None:
        """Emit a log entry acknowledging export completion.

        The compliance workflow engine uses this to surface exports in the
        standard Hermes log stream without re-ingesting data.
        """
        logger.info(
            'Compliance workflow findings exported',
            extra={
                'batch_id': batch_id,
                'tenant_id': tenant_id,
                'finding_count': finding_count,
            }
        )
    
    def _finding_to_core_record(self, finding, connector) -> Dict[str, Any]:
        """
        Transform Hermes Finding to Pioneer Core Record
        
        Must match the schema in PIONEER Production Spec
        """
        return {
            'source': {
                'connector': connector.name,
                'tool': connector.provider.name,
                'version': connector.configuration.get('version', 'unknown') if connector.configuration else 'unknown',
                'connector_id': str(connector.id),
                'sync_id': 'manual'  # Will be updated when sync logs are implemented
            },
            'external': {
                'id': finding.vuln_signature,  # Use vuln_signature as external ID
                'url': finding.artifact_uri or '',
                'timestamp': finding.discovered_at.isoformat()
            },
            'asset': {
                'type': self._map_asset_type(finding.asset_type),
                'urn': finding.asset_identifier,
                'name': finding.asset_identifier,
                'metadata': {}
            },
            'finding': {
                'category': self._map_category(connector.provider.type),
                'title': finding.title,
                'description': finding.description or '',
                'identifiers': {
                    'cwe': [],
                    'cve': [],
                    'rule_id': finding.vuln_signature
                },
                'severity': finding.severity.upper(),
                'status': self._map_status(finding.status),
                'location': {
                    'file': '',
                    'line': 0,
                    'column': 0,
                    'snippet_ref': ''
                },
                'evidence': {
                    'uri': finding.artifact_uri or '',
                    'sha256': '',
                    'content_type': 'text/plain'
                } if finding.artifact_uri else {}
            },
            'tenant': {
                'id': str(connector.tenant_id),
                'workspace_id': str(connector.workspace_id) if connector.workspace_id else None,
                'project_id': None
            },
            'lineage': {
                'batch_id': f'hermes-{connector.id}-{finding.created_at.strftime("%Y%m%d%H%M%S")}',
                'hops': ['hermes']
            }
        }
    
    def _generate_snippet_ref(self, finding) -> str:
        """
        Generate opaque snippet reference (no raw code in payload)
        
        Per PIONEER spec: snippet_ref instead of raw snippet
        """
        if not finding.code_snippet:
            return ''
        
        # Generate hash of snippet for reference
        snippet_hash = hashlib.sha256(
            finding.code_snippet.encode('utf-8')
        ).hexdigest()[:16]
        
        return f'snippet://{snippet_hash}'
    
    def _generate_signature(self, body: str) -> str:
        """
        Generate HMAC-SHA256 signature
        
        Format: X-Hermes-Signature: sha256=<hex>
        Matches Pioneer expectations (Document 4)
        """
        return hmac.new(
            self.webhook_secret.encode('utf-8'),
            body.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _get_internal_token(self) -> str:
        """
        Get internal service token for PIONEER
        
        Options:
        1. Pre-shared service token (simplest)
        2. Call Aegis to get ephemeral token
        3. Use Kong-issued internal token
        
        For now: Use pre-shared token
        """
        return settings.HERMES_SERVICE_TOKEN
    
    def _map_asset_type(self, asset_type: str) -> str:
        """
        Map Hermes asset types to Pioneer types
        
        Pioneer types: REPOSITORY, SERVICE, HOST, IMAGE, CLOUD_RESOURCE
        """
        mapping = {
            'repository': 'REPOSITORY',
            'repo': 'REPOSITORY',
            'service': 'SERVICE',
            'api': 'SERVICE',
            'host': 'HOST',
            'server': 'HOST',
            'container': 'IMAGE',
            'image': 'IMAGE',
            'cloud': 'CLOUD_RESOURCE',
            'cloud_resource': 'CLOUD_RESOURCE',
        }
        
        normalized = asset_type.lower() if asset_type else 'service'
        return mapping.get(normalized, 'SERVICE')
    
    def _map_category(self, integration_type: str) -> str:
        """
        Map integration types to finding categories
        
        Pioneer categories: sast, dast, sca, secrets, cloud, container,
                           api_security, iac, pen_test, ptaas, siem, etc.
        """
        mapping = {
            'SAST': 'sast',
            'DAST': 'dast',
            'SCA': 'sca',
            'Secrets': 'secrets',
            'Cloud': 'cloud',
            'Container': 'container',
            'API Security': 'api_security',
            'IaC': 'iac',
            'Pen Test': 'pen_test',
            'PTaaS': 'ptaas',
            'Red Team': 'siem',
            'SIEM': 'siem',
            'Bug Bounty/VDP': 'bug_bounty',
            'Incident Response': 'incident',
        }
        
        return mapping.get(integration_type, 'sast')
    
    def _map_status(self, status: str) -> str:
        """
        Map Hermes status to Pioneer status
        
        Pioneer statuses: OPEN, CLOSED, FALSE_POSITIVE, ACCEPTED_RISK
        """
        mapping = {
            'open': 'OPEN',
            'new': 'OPEN',
            'closed': 'CLOSED',
            'resolved': 'CLOSED',
            'fixed': 'CLOSED',
            'false_positive': 'FALSE_POSITIVE',
            'fp': 'FALSE_POSITIVE',
            'accepted_risk': 'ACCEPTED_RISK',
            'risk_accepted': 'ACCEPTED_RISK',
        }
        
        normalized = status.lower() if status else 'open'
        return mapping.get(normalized, 'OPEN')


# Singleton instance
_client = None

def get_pioneer_client() -> PIONEERClient:
    """Get or create singleton PIONEER client"""
    global _client
    if _client is None:
        _client = PIONEERClient()
    return _client
