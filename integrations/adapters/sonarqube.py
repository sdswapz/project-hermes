# Project Hermes - SonarQube Adapter
# Integration Fix #8: Provider Adapters

"""
Adapter for SonarQube / SonarCloud

SonarQube is a SAST tool for code quality and security analysis

API Documentation:
==================
- https://docs.sonarqube.org/latest/extend/web-api/
- https://sonarcloud.io/web_api

Config Format:
==============
{
    'api_url': 'https://sonarcloud.io',
    'api_token': '<token>',
    'organization': 'my-org',  # SonarCloud only
    'project_key': 'my-project'
}
"""

import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from .base import BaseAdapter

logger = logging.getLogger(__name__)


class SonarQubeAdapter(BaseAdapter):
    """
    Adapter for SonarQube / SonarCloud
    
    Supports:
    - SonarQube (self-hosted)
    - SonarCloud (SaaS)
    
    Finding Types:
    - VULNERABILITY (security)
    - BUG (reliability)
    - CODE_SMELL (maintainability)
    - SECURITY_HOTSPOT (needs review)
    """
    
    def __init__(self, connector):
        super().__init__(connector)
        
        # Required config
        self.api_url = self.config.get('api_url', 'https://sonarcloud.io')
        self.api_token = self.config.get('api_token')
        self.project_key = self.config.get('project_key')
        
        # Optional config (SonarCloud)
        self.organization = self.config.get('organization')
        
        # Auth
        self.auth = (self.api_token, '') if self.api_token else None
    
    def validate_credentials(self) -> bool:
        """Validate SonarQube API token"""
        try:
            response = requests.get(
                f"{self.api_url}/api/authentication/validate",
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('valid', False)
            
            return False
        
        except Exception as e:
            logger.error(f"SonarQube credential validation failed: {e}")
            return False
    
    def fetch_findings(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Fetch issues from SonarQube API
        
        API: /api/issues/search
        
        Pagination:
            - pageSize (ps): max 500
            - page (p): 1-indexed
        """
        url = f"{self.api_url}/api/issues/search"
        
        params = {
            'componentKeys': self.project_key,
            'resolved': 'false',  # Only unresolved issues
            'types': 'VULNERABILITY,SECURITY_HOTSPOT',  # Security findings only
            'ps': 500  # Page size (max)
        }
        
        # Add organization for SonarCloud
        if self.organization:
            params['organization'] = self.organization
        
        # Filter by created date
        if since:
            params['createdAfter'] = since.strftime('%Y-%m-%dT%H:%M:%S%z')
        
        all_issues = []
        page = 1
        
        try:
            while True:
                params['p'] = page
                
                response = requests.get(
                    url,
                    params=params,
                    auth=self.auth,
                    timeout=30
                )
                
                response.raise_for_status()
                data = response.json()
                
                issues = data.get('issues', [])
                all_issues.extend(issues)
                
                logger.info(
                    f"Fetched {len(issues)} issues from SonarQube (page {page})"
                )
                
                # Check if more pages
                total = data.get('total', 0)
                if page * params['ps'] >= total:
                    break
                
                page += 1
                
                # Safety: max 100 pages
                if page > 100:
                    logger.warning("Reached max page limit (100), stopping pagination")
                    break
            
            logger.info(
                f"Fetched total {len(all_issues)} issues from SonarQube"
            )
            
            return all_issues
        
        except Exception as e:
            logger.error(f"Failed to fetch findings from SonarQube: {e}")
            return []
    
    def normalize_finding(self, raw_finding: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform SonarQube issue to Hermes Finding
        
        SonarQube Issue Format:
        {
            'key': 'AXz1234',
            'rule': 'squid:S2091',
            'severity': 'MAJOR',
            'message': 'SQL injection vulnerability',
            'component': 'my-project:src/main/java/App.java',
            'line': 42,
            'status': 'OPEN',
            'type': 'VULNERABILITY',
            'tags': ['cwe', 'owasp-a1'],
            'creationDate': '2023-01-15T10:30:00+0000',
            ...
        }
        """
        # Extract file path from component
        component = raw_finding.get('component', '')
        file_path = component.split(':')[-1] if ':' in component else component
        
        # Extract CWE tags
        cwe_ids = [
            tag.upper() for tag in raw_finding.get('tags', [])
            if tag.lower().startswith('cwe')
        ]
        
        # Build finding URL
        issue_key = raw_finding['key']
        finding_url = f"{self.api_url}/project/issues?id={self.project_key}&open={issue_key}"
        
        return {
            'external_id': issue_key,
            'title': raw_finding.get('message', 'SonarQube Issue'),
            'description': self._build_description(raw_finding),
            'severity': self._map_severity(raw_finding.get('severity', 'MEDIUM')),
            'status': self._map_status(raw_finding.get('status', 'OPEN')),
            'rule_id': raw_finding.get('rule', ''),
            'cwe_ids': cwe_ids,
            'cve_ids': [],  # SonarQube doesn't provide CVEs
            'file_path': file_path,
            'line_number': raw_finding.get('line', 0),
            'column_number': 0,  # SonarQube doesn't provide column
            'code_snippet': raw_finding.get('message', ''),  # Limited snippet
            'asset_type': 'repository',
            'asset_urn': f'git::{self.project_key}',
            'asset_name': self.project_key,
            'finding_url': finding_url,
            'first_seen': self._parse_date(raw_finding.get('creationDate')),
            'vuln_signature': self._generate_signature(raw_finding),
            'asset_metadata': {
                'sonar_type': raw_finding.get('type'),
                'sonar_project': raw_finding.get('project'),
                'sonar_organization': self.organization
            }
        }
    
    def test_connection(self) -> Dict[str, Any]:
        """Test connection to SonarQube"""
        try:
            # Test authentication
            if not self.validate_credentials():
                return {
                    'healthy': False,
                    'message': 'Invalid API token',
                    'metadata': {}
                }
            
            # Test project access
            response = requests.get(
                f"{self.api_url}/api/components/show",
                params={'component': self.project_key},
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                component = data.get('component', {})
                
                return {
                    'healthy': True,
                    'message': 'Connection successful',
                    'metadata': {
                        'api_url': self.api_url,
                        'project_key': self.project_key,
                        'project_name': component.get('name'),
                        'language': component.get('language'),
                        'last_analysis': component.get('analysisDate')
                    }
                }
            elif response.status_code == 404:
                return {
                    'healthy': False,
                    'message': f'Project not found: {self.project_key}',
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
    
    def _map_severity(self, sonar_severity: str) -> str:
        """
        Map SonarQube severity to Hermes severity
        
        SonarQube Severities:
        - BLOCKER
        - CRITICAL
        - MAJOR
        - MINOR
        - INFO
        """
        mapping = {
            'BLOCKER': 'critical',
            'CRITICAL': 'critical',
            'MAJOR': 'high',
            'MINOR': 'medium',
            'INFO': 'low'
        }
        
        return mapping.get(sonar_severity.upper(), 'medium')
    
    def _map_status(self, sonar_status: str) -> str:
        """
        Map SonarQube status to Hermes status
        
        SonarQube Statuses:
        - OPEN
        - CONFIRMED
        - REOPENED
        - RESOLVED
        - CLOSED
        """
        mapping = {
            'OPEN': 'open',
            'CONFIRMED': 'open',
            'REOPENED': 'open',
            'RESOLVED': 'closed',
            'CLOSED': 'closed',
            'FALSE-POSITIVE': 'false_positive',
            'WONTFIX': 'accepted_risk'
        }
        
        return mapping.get(sonar_status.upper(), 'open')
    
    def _generate_signature(self, raw_finding: Dict[str, Any]) -> str:
        """Generate deterministic signature for deduplication"""
        import hashlib
        
        # Signature components
        rule = raw_finding.get('rule', '')
        component = raw_finding.get('component', '')
        line = raw_finding.get('line', 0)
        message = raw_finding.get('message', '')
        
        sig_string = f"{rule}:{component}:{line}:{message}"
        return hashlib.sha256(sig_string.encode('utf-8')).hexdigest()
    
    def _build_description(self, raw_finding: Dict[str, Any]) -> str:
        """Build rich description from SonarQube issue"""
        parts = [
            raw_finding.get('message', ''),
            f"\nType: {raw_finding.get('type')}",
            f"Rule: {raw_finding.get('rule')}"
        ]
        
        # Add effort (if available)
        if 'effort' in raw_finding:
            parts.append(f"Effort: {raw_finding['effort']}")
        
        # Add tags
        tags = raw_finding.get('tags', [])
        if tags:
            parts.append(f"Tags: {', '.join(tags)}")
        
        return '\n'.join(parts)
    
    def _parse_date(self, date_string: Optional[str]) -> Optional[datetime]:
        """Parse SonarQube date format"""
        if not date_string:
            return None
        
        try:
            # SonarQube format: 2023-01-15T10:30:00+0000
            from dateutil import parser
            return parser.parse(date_string)
        except Exception:
            return None

