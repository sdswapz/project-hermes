# Project Hermes - Base Adapter
# Integration Fix #8: Provider Adapters

"""
Base adapter for security tool integrations

Each tool (SonarQube, Snyk, etc.) implements this interface

Contract:
=========
1. validate_credentials() - Test API credentials
2. fetch_findings() - Get findings from tool
3. normalize_finding() - Transform to Hermes format
4. test_connection() - Health check
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib


class BaseAdapter(ABC):
    """
    Base adapter for security tool integrations
    
    Subclasses implement tool-specific logic for:
    - API authentication
    - Finding retrieval
    - Format normalization
    - Health checks
    
    Example:
        class MyToolAdapter(BaseAdapter):
            def validate_credentials(self):
                return requests.get(f"{self.api_url}/auth/validate").ok
            
            def fetch_findings(self, since=None):
                return requests.get(f"{self.api_url}/findings").json()
            
            def normalize_finding(self, raw):
                return {'title': raw['issue'], 'severity': raw['level']}
            
            def test_connection(self):
                return {'healthy': True, 'message': 'OK'}
    """
    
    def __init__(self, connector):
        """
        Initialize adapter with connector
        
        Args:
            connector: Connector model instance
        """
        self.connector = connector
        self.config = connector.config or {}
        self.provider = connector.provider
    
    @abstractmethod
    def validate_credentials(self) -> bool:
        """
        Validate API credentials
        
        Returns:
            True if credentials are valid, False otherwise
        
        Example:
            return requests.get(
                f"{self.api_url}/auth/validate",
                headers={'Authorization': f'Bearer {self.api_token}'}
            ).status_code == 200
        """
        pass
    
    @abstractmethod
    def fetch_findings(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Fetch findings from external tool
        
        Args:
            since: Only fetch findings created/updated after this datetime
        
        Returns:
            List of raw findings in tool-specific format
        
        Example:
            [
                {'issue_id': '123', 'severity': 'HIGH', 'file': 'app.py'},
                {'issue_id': '124', 'severity': 'MEDIUM', 'file': 'db.py'}
            ]
        
        Note:
            - Implement pagination if tool supports it
            - Handle rate limiting gracefully
            - Return empty list on errors (log errors separately)
        """
        pass
    
    @abstractmethod
    def normalize_finding(self, raw_finding: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform tool-specific finding to Hermes Finding format
        
        Args:
            raw_finding: Finding in tool's native format
        
        Returns:
            Dict compatible with Hermes Finding model
        
        Required Fields:
            - external_id: str
            - title: str
            - severity: str (critical/high/medium/low)
            - status: str (open/closed/false_positive/accepted_risk)
            - asset_type: str (repository/service/host/container/cloud)
            - asset_urn: str
        
        Optional Fields:
            - description: str
            - rule_id: str
            - cwe_ids: List[str]
            - cve_ids: List[str]
            - file_path: str
            - line_number: int
            - column_number: int
            - code_snippet: str
            - finding_url: str
            - first_seen: datetime
            - vuln_signature: str (for deduplication)
        
        Example:
            {
                'external_id': raw['id'],
                'title': raw['message'],
                'severity': self._map_severity(raw['severity']),
                'status': 'open',
                'rule_id': raw['rule'],
                'file_path': raw['file'],
                'line_number': raw.get('line', 0),
                'asset_type': 'repository',
                'asset_urn': f'git::{self.config["project"]}',
                'vuln_signature': self._generate_signature(raw)
            }
        """
        pass
    
    @abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        """
        Test connectivity to external tool
        
        Returns:
            Dict with health status:
            {
                'healthy': bool,
                'message': str,
                'metadata': dict (optional additional info)
            }
        
        Example:
            try:
                response = requests.get(f"{self.api_url}/ping", timeout=5)
                if response.ok:
                    return {
                        'healthy': True,
                        'message': 'Connection successful',
                        'metadata': {'response_time_ms': response.elapsed.total_seconds() * 1000}
                    }
                else:
                    return {
                        'healthy': False,
                        'message': f'HTTP {response.status_code}',
                        'metadata': {}
                    }
            except Exception as e:
                return {
                    'healthy': False,
                    'message': str(e),
                    'metadata': {}
                }
        """
        pass
    
    # ==========================================
    # Helper Methods (can be overridden)
    # ==========================================
    
    def _generate_signature(self, finding_data: Dict[str, Any]) -> str:
        """
        Generate deterministic signature for finding deduplication
        
        Args:
            finding_data: Normalized finding dict
        
        Returns:
            SHA256 hex string (64 chars)
        
        Default Implementation:
            Combines: rule_id + file_path + line_number
        
        Override for tool-specific logic
        """
        sig_parts = [
            finding_data.get('rule_id', ''),
            finding_data.get('file_path', ''),
            str(finding_data.get('line_number', 0))
        ]
        
        sig_string = '|'.join(sig_parts)
        return hashlib.sha256(sig_string.encode('utf-8')).hexdigest()
    
    def _map_severity(self, tool_severity: str) -> str:
        """
        Map tool-specific severity to Hermes severity
        
        Hermes Severities: critical, high, medium, low
        
        Override with tool-specific mapping
        
        Example:
            mapping = {
                'BLOCKER': 'critical',
                'MAJOR': 'high',
                'MINOR': 'medium',
                'INFO': 'low'
            }
            return mapping.get(tool_severity.upper(), 'medium')
        """
        # Default mapping
        severity_lower = tool_severity.lower()
        
        if severity_lower in ['critical', 'blocker', 'urgent']:
            return 'critical'
        elif severity_lower in ['high', 'major', 'important']:
            return 'high'
        elif severity_lower in ['medium', 'moderate', 'warning']:
            return 'medium'
        else:
            return 'low'
    
    def _map_status(self, tool_status: str) -> str:
        """
        Map tool-specific status to Hermes status
        
        Hermes Statuses: open, closed, false_positive, accepted_risk
        
        Override with tool-specific mapping
        """
        status_lower = tool_status.lower()
        
        if status_lower in ['open', 'new', 'active', 'unresolved']:
            return 'open'
        elif status_lower in ['closed', 'resolved', 'fixed']:
            return 'closed'
        elif status_lower in ['false_positive', 'fp', 'not_a_bug']:
            return 'false_positive'
        elif status_lower in ['accepted_risk', 'wont_fix', 'accepted']:
            return 'accepted_risk'
        else:
            return 'open'  # Default to open if uncertain

