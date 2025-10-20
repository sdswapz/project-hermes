# Project Hermes - Plextrac Adapter
# Plextrac Two-Way Communication Connector

"""
Adapter for Plextrac PTaaS platform

Plextrac is a penetration testing as a service platform that provides
comprehensive security assessment reporting and finding management.

API Documentation:
==================
- https://docs.plextrac.com/api/
- Two-way communication: Pull findings, Push status updates

Config Format:
==============
{
    'instance_url': 'https://reporting.certuscyber.com',
    'username': 'api_connector@company.com',
    'password': 'encrypted_via_connector_model',
    'tenant_id': 'abc123def456',  # Obtained on first auth
    'api_token': 'encrypted',     # Obtained on first auth, refreshed every 24h
    'sync_interval_hours': 1,
    'batch_size': 100,
    'enable_push': True,
    'enable_pull': True,
    'custom_field_validation': 'warn'  # 'strict'|'warn'|'ignore'
}
"""

import requests
import hashlib
import time
import random
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from .base import BaseAdapter

logger = logging.getLogger(__name__)


class PlextracAdapter(BaseAdapter):
    """
    Adapter for Plextrac PTaaS platform
    
    Supports:
    - Two-way communication (pull findings, push status updates)
    - Workspace/Project mapping (clients → workspaces, reports → projects)
    - Custom field synchronization
    - Bulk operations for performance
    - Token-based authentication with auto-refresh
    """
    
    def __init__(self, connector):
        super().__init__(connector)
        
        # Required config
        self.instance_url = self.config.get('instance_url', '').rstrip('/')
        self.username = self.config.get('username')
        self.password = self.config.get('password')
        self.tenant_id = self.config.get('tenant_id')
        self.api_token = self.config.get('api_token')
        
        # Optional config
        self.sync_interval_hours = self.config.get('sync_interval_hours', 1)
        self.batch_size = self.config.get('batch_size', 100)
        self.enable_push = self.config.get('enable_push', True)
        self.enable_pull = self.config.get('enable_pull', True)
        self.custom_field_validation = self.config.get('custom_field_validation', 'warn')
        
        # Required custom fields for ASPM integration
        self.required_custom_fields = [
            'risk_score',
            'aspm_severity', 
            'remediation_deadline',
            'cvss_score',
            'cwe_id',
            'external_references'
        ]
    
    def validate_credentials(self) -> bool:
        """Validate Plextrac API credentials and get initial token"""
        try:
            # Authenticate to get token and tenant_id
            auth_data = self._get_auth_token()
            if auth_data:
                # Store token and tenant_id in config for future use
                self.config['api_token'] = auth_data['api_token']
                self.config['tenant_id'] = auth_data['tenant_id']
                self.connector.configuration = self.config
                self.connector.save(update_fields=['configuration'])
                return True
            return False
        
        except Exception as e:
            logger.error(f"Plextrac credential validation failed: {e}")
            return False
    
    def test_connection(self) -> Dict[str, Any]:
        """Test connectivity to Plextrac and validate setup"""
        try:
            # Test authentication
            if not self.validate_credentials():
                return {
                    'healthy': False,
                    'message': 'Authentication failed',
                    'metadata': {}
                }
            
            # Test API access
            headers = self._get_auth_headers()
            response = requests.get(
                f"{self.instance_url}/api/v1/clients?limit=1",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                # Validate custom fields
                custom_fields_status = self.validate_custom_fields()
                
                return {
                    'healthy': True,
                    'message': 'Connection successful',
                    'metadata': {
                        'instance_url': self.instance_url,
                        'tenant_id': self.tenant_id,
                        'custom_fields_validated': custom_fields_status,
                        'api_access': True
                    }
                }
            elif response.status_code == 401:
                return {
                    'healthy': False,
                    'message': 'Invalid API token - please re-authenticate',
                    'metadata': {}
                }
            else:
                return {
                    'healthy': False,
                    'message': f'HTTP {response.status_code}: {response.text[:100]}',
                    'metadata': {}
                }
        
        except Exception as e:
            return {
                'healthy': False,
                'message': str(e),
                'metadata': {}
            }
    
    def validate_custom_fields(self) -> Dict[str, str]:
        """Validate that required custom fields exist in Plextrac"""
        try:
            headers = self._get_auth_headers()
            response = requests.get(
                f"{self.instance_url}/api/v1/tenant/custom-fields",
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                return {'error': f'Failed to fetch custom fields: HTTP {response.status_code}'}
            
            data = response.json()
            finding_fields = {field['name']: field['type'] for field in data.get('data', {}).get('finding_fields', [])}
            
            validation_results = {}
            missing_fields = []
            
            for field_name in self.required_custom_fields:
                if field_name in finding_fields:
                    validation_results[field_name] = f"✓ Found ({finding_fields[field_name]})"
                else:
                    validation_results[field_name] = "✗ Missing"
                    missing_fields.append(field_name)
            
            if missing_fields and self.custom_field_validation == 'strict':
                raise Exception(f"Missing required custom fields: {', '.join(missing_fields)}")
            elif missing_fields and self.custom_field_validation == 'warn':
                logger.warning(f"Missing recommended custom fields: {', '.join(missing_fields)}")
            
            return validation_results
        
        except Exception as e:
            logger.error(f"Custom field validation failed: {e}")
            return {'error': str(e)}
    
    def fetch_users(self) -> List[Dict[str, Any]]:
        """Fetch all users from Plextrac instance"""
        try:
            headers = self._get_auth_headers()
            all_users = []
            offset = 0
            limit = 100
            
            while True:
                response = requests.get(
                    f"{self.instance_url}/api/v1/users",
                    headers=headers,
                    params={'limit': limit, 'offset': offset},
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                users = data.get('data', [])
                all_users.extend(users)
                
                # Check pagination
                total = data.get('meta', {}).get('pagination', {}).get('total', 0)
                if offset + limit >= total:
                    break
                
                offset += limit
            
            logger.info(f"Fetched {len(all_users)} users from Plextrac")
            return all_users
        
        except Exception as e:
            logger.error(f"Failed to fetch users from Plextrac: {e}")
            return []
    
    def fetch_clients(self) -> List[Dict[str, Any]]:
        """Fetch all clients from Plextrac instance"""
        try:
            headers = self._get_auth_headers()
            all_clients = []
            offset = 0
            limit = 100
            
            while True:
                response = requests.get(
                    f"{self.instance_url}/api/v1/clients",
                    headers=headers,
                    params={'limit': limit, 'offset': offset},
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                clients = data.get('data', [])
                all_clients.extend(clients)
                
                # Check pagination
                total = data.get('meta', {}).get('pagination', {}).get('total', 0)
                if offset + limit >= total:
                    break
                
                offset += limit
            
            logger.info(f"Fetched {len(all_clients)} clients from Plextrac")
            return all_clients
        
        except Exception as e:
            logger.error(f"Failed to fetch clients from Plextrac: {e}")
            return []
    
    def fetch_reports_for_client(self, client_id: str) -> List[Dict[str, Any]]:
        """Fetch all reports for a specific client"""
        try:
            headers = self._get_auth_headers()
            all_reports = []
            offset = 0
            limit = 100
            
            while True:
                response = requests.post(
                    f"{self.instance_url}/api/v2/clients/{client_id}/reports",
                    headers=headers,
                    json={
                        'pagination': {'offset': offset, 'limit': limit},
                        'sort': [{'by': 'name', 'order': 'ASC'}],
                        'filters': []
                    },
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                reports = data.get('data', [])
                all_reports.extend(reports)
                
                # Check pagination
                total = data.get('meta', {}).get('pagination', {}).get('total', 0)
                if offset + limit >= total:
                    break
                
                offset += limit
            
            logger.info(f"Fetched {len(all_reports)} reports for client {client_id}")
            return all_reports
        
        except Exception as e:
            logger.error(f"Failed to fetch reports for client {client_id}: {e}")
            return []
    
    def get_report_count_for_client(self, client_id: str) -> int:
        """Get total report count for a client (lightweight call)"""
        try:
            headers = self._get_auth_headers()
            response = requests.post(
                f"{self.instance_url}/api/v2/clients/{client_id}/reports",
                headers=headers,
                json={
                    'pagination': {'offset': 0, 'limit': 1},
                    'sort': [],
                    'filters': []
                },
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            return data.get('meta', {}).get('pagination', {}).get('total', 0)
        
        except Exception as e:
            logger.error(f"Failed to get report count for client {client_id}: {e}")
            return 0
    
    def fetch_findings_for_report(self, client_id: str, report_id: str, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Fetch all findings for a specific report"""
        try:
            headers = self._get_auth_headers()
            all_findings = []
            offset = 0
            limit = self.batch_size
            
            while True:
                request_body = {
                    'pagination': {'offset': offset, 'limit': limit},
                    'sort': [{'by': 'title', 'order': 'ASC'}],
                    'filters': []
                }
                
                # Add date filter if since provided
                if since:
                    request_body['filters'].append({
                        'field': 'created_at',
                        'operator': 'gte',
                        'value': int(since.timestamp() * 1000)  # Convert to milliseconds
                    })
                
                response = requests.post(
                    f"{self.instance_url}/api/v2/clients/{client_id}/reports/{report_id}/findings",
                    headers=headers,
                    json=request_body,
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                findings = data.get('data', [])
                all_findings.extend(findings)
                
                # Check pagination
                total = data.get('meta', {}).get('pagination', {}).get('total', 0)
                if offset + limit >= total:
                    break
                
                offset += limit
                
                # Rate limiting
                time.sleep(0.1)
            
            logger.info(f"Fetched {len(all_findings)} findings for report {report_id}")
            return all_findings
        
        except Exception as e:
            logger.error(f"Failed to fetch findings for report {report_id}: {e}")
            return []
    
    def fetch_finding_details(self, client_id: str, report_id: str, finding_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific finding"""
        try:
            headers = self._get_auth_headers()
            response = requests.get(
                f"{self.instance_url}/api/v1/client/{client_id}/report/{report_id}/flaw/{finding_id}",
                headers=headers,
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            return data.get('data')
        
        except Exception as e:
            logger.error(f"Failed to fetch finding details for {finding_id}: {e}")
            return None
    
    def fetch_assets_for_client(self, client_id: str) -> List[Dict[str, Any]]:
        """Fetch all assets for a specific client"""
        try:
            headers = self._get_auth_headers()
            all_assets = []
            offset = 0
            limit = 100
            
            while True:
                response = requests.post(
                    f"{self.instance_url}/api/v2/client/{client_id}/assets",
                    headers=headers,
                    json={
                        'pagination': {'offset': offset, 'limit': limit},
                        'sort': [{'by': 'name', 'order': 'ASC'}],
                        'filters': []
                    },
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                assets = data.get('data', [])
                all_assets.extend(assets)
                
                # Check pagination
                total = data.get('meta', {}).get('pagination', {}).get('total', 0)
                if offset + limit >= total:
                    break
                
                offset += limit
            
            logger.info(f"Fetched {len(all_assets)} assets for client {client_id}")
            return all_assets
        
        except Exception as e:
            logger.error(f"Failed to fetch assets for client {client_id}: {e}")
            return []
    
    def normalize_finding(self, raw_finding: Dict[str, Any], client_id: str = None, report_id: str = None) -> Dict[str, Any]:
        """
        Transform Plextrac finding to Hermes Finding format
        
        Plextrac Finding Format:
        {
            'id': 9001,
            'title': 'SQL Injection in Login Form',
            'severity': 'Critical',
            'status': 'Open',
            'sub_status': 'Pending Fix',
            'description': '<p>SQL injection vulnerability...</p>',
            'recommendations': '<p>Use parameterized queries...</p>',
            'source': 'plextrac',
            'date_reported': 1633024800000,
            'created_at': 1633024800000,
            'updated_at': 1695480000000,
            'assigned_to': 'john.doe@company.com',
            'affected_assets': [
                {'id': 7001, 'name': 'Customer Portal'}
            ]
        }
        """
        # Generate unique external ID
        external_id = f"plextrac_{client_id}_{report_id}_{raw_finding['id']}"
        
        # Build finding URL
        finding_url = f"{self.instance_url}/client/{client_id}/report/{report_id}/flaw/{raw_finding['id']}"
        
        # Extract affected assets
        affected_assets = raw_finding.get('affected_assets', [])
        asset_urns = []
        for asset in affected_assets:
            asset_urns.append(f"plextrac_asset::{asset['id']}")
        
        # Generate signature for deduplication
        signature = self._generate_signature(raw_finding, client_id, report_id)
        
        # Parse timestamps
        first_seen = self._parse_plextrac_timestamp(raw_finding.get('date_reported') or raw_finding.get('created_at'))
        
        return {
            'external_id': external_id,
            'title': raw_finding.get('title', 'Plextrac Finding'),
            'description': self._clean_html(raw_finding.get('description', '')),
            'severity': self._map_severity(raw_finding.get('severity', 'Medium')),
            'status': self._map_status(raw_finding.get('status', 'Open')),
            'rule_id': f"plextrac_{raw_finding['id']}",
            'cwe_ids': [],  # Would need to extract from custom fields
            'cve_ids': [],  # Would need to extract from custom fields
            'file_path': '',  # Not applicable for PTaaS
            'line_number': 0,
            'column_number': 0,
            'code_snippet': '',
            'asset_type': 'service',  # PTaaS findings are typically service-level
            'asset_urn': asset_urns[0] if asset_urns else f"plextrac_client::{client_id}",
            'asset_name': affected_assets[0]['name'] if affected_assets else f"Client {client_id}",
            'finding_url': finding_url,
            'first_seen': first_seen,
            'vuln_signature': signature,
            'source_metadata': {
                'client_id': client_id,
                'report_id': report_id,
                'finding_id': raw_finding['id'],
                'assigned_to': raw_finding.get('assigned_to'),
                'sub_status': raw_finding.get('sub_status'),
                'affected_assets': affected_assets
            }
        }
    
    def push_status_update(self, client_id: str, report_id: str, finding_id: str, status: str, comment: str = None) -> bool:
        """Push status update back to Plextrac"""
        try:
            headers = self._get_auth_headers()
            
            # Map Hermes status to Plextrac status
            plextrac_status = self._reverse_map_status(status)
            
            # Update finding status
            response = requests.patch(
                f"{self.instance_url}/api/v1/client/{client_id}/report/{report_id}/flaw/{finding_id}",
                headers=headers,
                json={'status': plextrac_status},
                timeout=10
            )
            
            response.raise_for_status()
            
            # Add comment if provided
            if comment:
                response = requests.post(
                    f"{self.instance_url}/api/v1/client/{client_id}/report/{report_id}/flaw/{finding_id}/update",
                    headers=headers,
                    json={
                        'status': plextrac_status,
                        'comment': comment
                    },
                    timeout=10
                )
                response.raise_for_status()
            
            logger.info(f"Successfully updated status for finding {finding_id} to {plextrac_status}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to push status update for finding {finding_id}: {e}")
            return False
    
    def push_custom_fields(self, client_id: str, report_id: str, finding_id: str, custom_fields: Dict[str, Any]) -> bool:
        """Push custom field updates to Plextrac"""
        try:
            headers = self._get_auth_headers()
            
            # Map ASPM fields to Plextrac custom fields
            plextrac_fields = {}
            for field, value in custom_fields.items():
                if field == 'risk_score':
                    plextrac_fields['risk_score'] = str(value)
                elif field == 'cvss_score':
                    plextrac_fields['cvss_score'] = str(value)
                elif field == 'cwe_id':
                    plextrac_fields['cwe_id'] = str(value)
                elif field == 'remediation_deadline':
                    plextrac_fields['remediation_deadline'] = value
                elif field == 'aspm_severity':
                    plextrac_fields['aspm_severity'] = str(value)
                elif field == 'external_references':
                    plextrac_fields['external_references'] = str(value)
            
            response = requests.patch(
                f"{self.instance_url}/api/v1/client/{client_id}/report/{report_id}/flaw/{finding_id}",
                headers=headers,
                json={'custom_fields': plextrac_fields},
                timeout=10
            )
            
            response.raise_for_status()
            logger.info(f"Successfully updated custom fields for finding {finding_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to push custom fields for finding {finding_id}: {e}")
            return False
    
    def bulk_push_statuses(self, client_id: str, report_id: str, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Bulk update finding statuses in Plextrac"""
        try:
            headers = self._get_auth_headers()
            
            # Prepare bulk update payload
            bulk_updates = []
            for update in updates:
                plextrac_status = self._reverse_map_status(update['status'])
                bulk_updates.append({
                    'finding_id': str(update['finding_id']),
                    'status': plextrac_status,
                    'comment': update.get('comment', '')
                })
            
            response = requests.post(
                f"{self.instance_url}/api/v2/clients/{client_id}/reports/{report_id}/findings/bulk-update",
                headers=headers,
                json={'updates': bulk_updates},
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"Bulk updated {len(bulk_updates)} findings in Plextrac")
            return data.get('data', {})
        
        except Exception as e:
            logger.error(f"Failed to bulk push status updates: {e}")
            return {'error': str(e)}
    
    def fetch_findings(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Fetch findings from all mapped reports
        
        This is the main entry point for the base adapter interface
        """
        # This method will be called by the sync task with specific mappings
        # For now, return empty list as we'll handle this in the orchestration layer
        return []
    
    # ==========================================
    # Helper Methods
    # ==========================================
    
    def _get_auth_token(self) -> Optional[Dict[str, str]]:
        """Obtain or refresh API token from Plextrac"""
        try:
            response = requests.post(
                f"{self.instance_url}/api/v1/authenticate",
                json={
                    'username': self.username,
                    'password': self.password
                },
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') == 'success':
                auth_data = data.get('data', {})
                return {
                    'api_token': auth_data.get('api_token'),
                    'tenant_id': auth_data.get('tenant_id')
                }
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to authenticate with Plextrac: {e}")
            return None
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Build authentication headers for API requests"""
        if not self.api_token or not self.tenant_id:
            # Try to refresh token
            auth_data = self._get_auth_token()
            if auth_data:
                self.api_token = auth_data['api_token']
                self.tenant_id = auth_data['tenant_id']
        
        return {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json',
            'X-Tenant-ID': self.tenant_id
        }
    
    def _map_severity(self, plextrac_severity: str) -> str:
        """Map Plextrac severity to Hermes severity"""
        mapping = {
            'Critical': 'critical',
            'High': 'high',
            'Medium': 'medium',
            'Low': 'low',
            'Information': 'low'
        }
        return mapping.get(plextrac_severity, 'medium')
    
    def _map_status(self, plextrac_status: str) -> str:
        """Map Plextrac status to Hermes status"""
        mapping = {
            'Open': 'open',
            'In Process': 'in_progress',
            'Closed': 'closed'
        }
        return mapping.get(plextrac_status, 'open')
    
    def _reverse_map_status(self, hermes_status: str) -> str:
        """Map Hermes status to Plextrac status for push operations"""
        mapping = {
            'open': 'Open',
            'in_progress': 'In Process',
            'closed': 'Closed',
            'false_positive': 'Closed',
            'accepted_risk': 'Closed'
        }
        return mapping.get(hermes_status, 'Open')
    
    def _generate_signature(self, finding: Dict[str, Any], client_id: str, report_id: str) -> str:
        """Generate deterministic signature for deduplication"""
        sig_parts = [
            str(client_id),
            str(report_id),
            str(finding['id']),
            finding.get('title', ''),
            finding.get('severity', '')
        ]
        
        sig_string = '|'.join(sig_parts)
        return hashlib.sha256(sig_string.encode('utf-8')).hexdigest()
    
    def _parse_plextrac_timestamp(self, timestamp: Optional[int]) -> Optional[datetime]:
        """Parse Plextrac millisecond timestamp to datetime"""
        if not timestamp:
            return None
        
        try:
            # Convert milliseconds to seconds
            return datetime.fromtimestamp(timestamp / 1000)
        except (ValueError, TypeError):
            return None
    
    def _clean_html(self, html_content: str) -> str:
        """Remove HTML tags from content"""
        if not html_content:
            return ''
        
        import re
        # Remove HTML tags
        clean = re.sub(r'<[^>]+>', '', html_content)
        # Decode HTML entities
        clean = clean.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
        return clean.strip()
    
    def _retry_with_backoff(self, func, max_retries: int = 3, *args, **kwargs):
        """Execute function with exponential backoff retry"""
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise e
                
                # Check for rate limiting
                if hasattr(e, 'response') and e.response.status_code == 429:
                    retry_after = int(e.response.headers.get('Retry-After', 60))
                    wait_time = retry_after
                else:
                    # Exponential backoff with jitter
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                
                logger.warning(f"Request failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time:.1f}s: {e}")
                time.sleep(wait_time)
        
        return None
