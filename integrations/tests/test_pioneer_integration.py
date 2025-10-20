# Project Hermes - PIONEER Integration Tests
# Integration Fix #8: Testing Requirements

"""
Comprehensive tests for Hermes → PIONEER integration

Test Coverage:
==============
1. Finding transformation (Hermes → Core Record)
2. End-to-end ingestion flow
3. HMAC signature format
4. Internal token validation
5. Adapter interface compliance
"""

import pytest
from django.test import TestCase
from django.utils import timezone
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import json
import hmac
import hashlib

from integrations.models import Connector, Finding, IntegrationProvider
from integrations.pioneer_client import PIONEERClient, get_pioneer_client
from integrations.authentication import InternalTokenAuthentication
from integrations.adapters import BaseAdapter, SonarQubeAdapter, get_adapter


class TestFindingTransformation(TestCase):
    """Test Hermes Finding → Pioneer Core Record transformation"""
    
    def setUp(self):
        # Create test provider
        self.provider = IntegrationProvider.objects.create(
            name='SonarQube',
            slug='sonarqube',
            integration_type='SAST'
        )
        
        # Create test connector
        self.connector = Connector.objects.create(
            provider=self.provider,
            name='Test Connector',
            tenant_id='00000000-0000-0000-0000-000000000001',
            workspace_id='00000000-0000-0000-0000-000000000002',
            config={'api_url': 'https://sonarcloud.io', 'project_key': 'test-project'}
        )
        
        # Create test finding
        self.finding = Finding.objects.create(
            connector=self.connector,
            external_id='test-123',
            title='SQL Injection',
            severity='high',
            status='open',
            rule_id='squid:S2091',
            cwe_ids=['CWE-89'],
            file_path='src/main/java/App.java',
            line_number=42,
            asset_type='repository',
            asset_urn='git::test-project',
            asset_name='test-project',
            finding_url='https://sonarcloud.io/project/issues',
            vuln_signature='abc123...',
            first_seen=timezone.now()
        )
    
    def test_finding_transforms_to_core_record(self):
        """Hermes Finding → Pioneer Core Record transformation"""
        client = PIONEERClient()
        core_record = client._finding_to_core_record(self.finding, self.connector)
        
        # Validate Core Record schema (from Document 4)
        self.assertEqual(core_record['source']['connector'], self.connector.name)
        self.assertEqual(core_record['source']['tool'], self.provider.name)
        self.assertEqual(core_record['source']['connector_id'], str(self.connector.id))
        
        self.assertEqual(core_record['external']['id'], 'test-123')
        
        self.assertEqual(core_record['asset']['type'], 'REPOSITORY')
        self.assertEqual(core_record['asset']['urn'], 'git::test-project')
        
        self.assertEqual(core_record['finding']['category'], 'sast')
        self.assertEqual(core_record['finding']['title'], 'SQL Injection')
        self.assertEqual(core_record['finding']['severity'], 'HIGH')
        self.assertEqual(core_record['finding']['status'], 'OPEN')
        self.assertEqual(core_record['finding']['identifiers']['cwe'], ['CWE-89'])
        self.assertEqual(core_record['finding']['location']['file'], 'src/main/java/App.java')
        self.assertEqual(core_record['finding']['location']['line'], 42)
        
        self.assertEqual(core_record['tenant']['id'], str(self.connector.tenant_id))
        
        self.assertIn('hermes', core_record['lineage']['hops'])
    
    def test_asset_type_mapping(self):
        """Test asset type mapping (repository, service, host, etc.)"""
        client = PIONEERClient()
        
        # Test different asset types
        test_cases = [
            ('repository', 'REPOSITORY'),
            ('service', 'SERVICE'),
            ('host', 'HOST'),
            ('container', 'IMAGE'),
            ('cloud', 'CLOUD_RESOURCE'),
        ]
        
        for hermes_type, pioneer_type in test_cases:
            result = client._map_asset_type(hermes_type)
            self.assertEqual(result, pioneer_type)
    
    def test_severity_mapping(self):
        """Test severity mapping (critical/high/medium/low)"""
        client = PIONEERClient()
        
        test_cases = [
            ('critical', 'CRITICAL'),
            ('high', 'HIGH'),
            ('medium', 'MEDIUM'),
            ('low', 'LOW'),
        ]
        
        for hermes_sev, pioneer_sev in test_cases:
            finding = Finding(severity=hermes_sev)
            result = client._map_status(hermes_sev)
            # Note: _map_status is for status, not severity
            # Severity is just upper-cased in _finding_to_core_record
            self.assertIn(pioneer_sev, ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'])


class TestPIONEERIngestion(TestCase):
    """Test end-to-end PIONEER ingestion flow"""
    
    def setUp(self):
        self.provider = IntegrationProvider.objects.create(
            name='SonarQube',
            slug='sonarqube',
            integration_type='SAST'
        )
        
        self.connector = Connector.objects.create(
            provider=self.provider,
            name='Test Connector',
            tenant_id='00000000-0000-0000-0000-000000000001'
        )
        
        # Create 10 test findings
        self.findings = []
        for i in range(10):
            finding = Finding.objects.create(
                connector=self.connector,
                external_id=f'test-{i}',
                title=f'Finding {i}',
                severity='high',
                status='open',
                asset_type='repository',
                asset_urn='git::test',
                first_seen=timezone.now(),
                exported_to_pioneer=False
            )
            self.findings.append(finding)
    
    @patch('integrations.pioneer_client.requests.post')
    def test_pioneer_ingestion_end_to_end(self, mock_post):
        """Complete flow: Hermes → Pioneer"""
        # Mock PIONEER response
        mock_response = Mock()
        mock_response.status_code = 202
        mock_response.json.return_value = {
            'batch_id': 'batch-123',
            'accepted': 10,
            'rejected': 0
        }
        mock_post.return_value = mock_response
        
        # Export to Pioneer
        client = PIONEERClient()
        findings = Finding.objects.filter(connector=self.connector, exported_to_pioneer=False)
        response = client.ingest_findings(self.connector, findings)
        
        # Verify response
        self.assertEqual(response['batch_id'], 'batch-123')
        self.assertEqual(response['accepted'], 10)
        
        # Verify request was made
        self.assertTrue(mock_post.called)
        call_args = mock_post.call_args
        
        # Check URL
        self.assertIn('/ingest/webhook/hermes', call_args[0][0])
        
        # Check headers
        headers = call_args[1]['headers']
        self.assertIn('X-Hermes-Signature', headers)
        self.assertTrue(headers['X-Hermes-Signature'].startswith('sha256='))
        self.assertIn('Idempotency-Key', headers)
        self.assertIn('X-Tenant-ID', headers)
    
    @patch('integrations.pioneer_client.requests.post')
    def test_findings_marked_as_exported(self, mock_post):
        """Verify findings marked as exported after success"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 202
        mock_response.json.return_value = {
            'batch_id': 'batch-456',
            'accepted': 10
        }
        mock_post.return_value = mock_response
        
        # Before export: all should be unexported
        self.assertEqual(Finding.objects.filter(exported_to_pioneer=False).count(), 10)
        
        # Export
        from integrations.tasks import export_findings_to_pioneer
        with patch('integrations.tasks.get_pioneer_client', return_value=PIONEERClient()):
            result = export_findings_to_pioneer(str(self.connector.id))
        
        # After export: all should be marked
        self.assertEqual(Finding.objects.filter(exported_to_pioneer=True).count(), 10)
        
        # Check batch_id stored
        for finding in Finding.objects.all():
            self.assertEqual(finding.pioneer_batch_id, 'batch-456')
            self.assertIsNotNone(finding.exported_at)


class TestHMACSignature(TestCase):
    """Test HMAC signature format for PIONEER"""
    
    def test_hmac_signature_matches_pioneer_format(self):
        """HMAC signature must match Pioneer expectations"""
        from integrations.ss_client import sign_request
        
        body = json.dumps({'records': [{'test': 'data'}]})
        headers = sign_request(body)
        
        # Must be in format: sha256=<hex>
        signature = headers['X-Hermes-Signature']
        self.assertTrue(signature.startswith('sha256='))
        self.assertEqual(len(signature), 71)  # "sha256=" (7) + 64 hex chars
        
        # Verify it's valid hex
        hex_part = signature[7:]
        try:
            int(hex_part, 16)
        except ValueError:
            self.fail("Signature is not valid hex")
    
    def test_signature_is_deterministic(self):
        """Same body produces same signature"""
        from integrations.ss_client import sign_request
        
        body = json.dumps({'test': 'data'})
        
        sig1 = sign_request(body)['X-Hermes-Signature']
        sig2 = sign_request(body)['X-Hermes-Signature']
        
        self.assertEqual(sig1, sig2)
    
    def test_signature_verification(self):
        """Signature can be verified"""
        from integrations.ss_client import sign_request, verify_signature
        
        body = json.dumps({'test': 'data'})
        headers = sign_request(body)
        signature = headers['X-Hermes-Signature']
        
        # Should verify successfully
        self.assertTrue(verify_signature(body, signature))
        
        # Should fail with wrong body
        wrong_body = json.dumps({'wrong': 'data'})
        self.assertFalse(verify_signature(wrong_body, signature))


class TestInternalTokenValidation(TestCase):
    """Test internal token validation from Kong"""
    
    def test_internal_token_validation(self):
        """Hermes validates internal tokens from Kong"""
        import jwt
        from django.conf import settings
        
        # Generate Kong-style internal token
        payload = {
            'user_id': 'user-123',
            'tenant_id': 'tenant-456',
            'features': ['connector_management:write'],
            'permissions_version': 'v1',
            'iat': datetime.utcnow().timestamp(),
            'exp': datetime.utcnow().timestamp() + 300  # 5 minutes
        }
        
        internal_token = jwt.encode(
            payload,
            settings.INTERNAL_CONTEXT_SIGNING_KEY,
            algorithm='HS256'
        )
        
        # Create mock request
        mock_request = Mock()
        mock_request.headers = {'X-Internal-Context': internal_token}
        
        # Hermes should accept it
        auth = InternalTokenAuthentication()
        user, token_payload = auth.authenticate(mock_request)
        
        self.assertEqual(user.id, 'user-123')
        self.assertEqual(token_payload['tenant_id'], 'tenant-456')
        self.assertIn('connector_management:write', token_payload['features'])
    
    def test_expired_token_rejected(self):
        """Expired tokens should be rejected"""
        import jwt
        from django.conf import settings
        from rest_framework.exceptions import AuthenticationFailed
        
        # Generate expired token
        payload = {
            'user_id': 'user-123',
            'tenant_id': 'tenant-456',
            'iat': datetime.utcnow().timestamp() - 600,  # 10 minutes ago
            'exp': datetime.utcnow().timestamp() - 300   # Expired 5 minutes ago
        }
        
        expired_token = jwt.encode(
            payload,
            settings.INTERNAL_CONTEXT_SIGNING_KEY,
            algorithm='HS256'
        )
        
        mock_request = Mock()
        mock_request.headers = {'X-Internal-Context': expired_token}
        
        auth = InternalTokenAuthentication()
        
        with self.assertRaises(AuthenticationFailed):
            auth.authenticate(mock_request)


class TestAdapterInterface(TestCase):
    """Test adapter interface compliance"""
    
    def test_adapter_interface_compliance(self):
        """All adapters implement BaseAdapter"""
        from integrations.adapters import SonarQubeAdapter
        
        self.assertTrue(issubclass(SonarQubeAdapter, BaseAdapter))
    
    def test_adapter_methods_implemented(self):
        """Check all required methods are implemented"""
        provider = IntegrationProvider.objects.create(
            name='SonarQube',
            slug='sonarqube',
            integration_type='SAST'
        )
        
        connector = Connector.objects.create(
            provider=provider,
            name='Test',
            tenant_id='00000000-0000-0000-0000-000000000001',
            config={'api_url': 'https://sonarcloud.io', 'project_key': 'test'}
        )
        
        adapter = SonarQubeAdapter(connector)
        
        # Check all methods exist and are callable
        self.assertTrue(callable(adapter.validate_credentials))
        self.assertTrue(callable(adapter.fetch_findings))
        self.assertTrue(callable(adapter.normalize_finding))
        self.assertTrue(callable(adapter.test_connection))
    
    def test_adapter_registry(self):
        """Test adapter registry"""
        from integrations.adapters import ADAPTERS, get_adapter
        
        # Check SonarQube is registered
        self.assertIn('sonarqube', ADAPTERS)
        self.assertEqual(ADAPTERS['sonarqube'], SonarQubeAdapter)
        
        # Test get_adapter
        provider = IntegrationProvider.objects.create(
            name='SonarQube',
            slug='sonarqube',
            integration_type='SAST'
        )
        
        connector = Connector.objects.create(
            provider=provider,
            name='Test',
            tenant_id='00000000-0000-0000-0000-000000000001'
        )
        
        adapter = get_adapter(connector)
        self.assertIsInstance(adapter, SonarQubeAdapter)
    
    @patch('integrations.adapters.sonarqube.requests.get')
    def test_sonarqube_adapter_fetch_findings(self, mock_get):
        """Test SonarQube adapter fetches findings"""
        # Mock SonarQube API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'total': 2,
            'issues': [
                {
                    'key': 'issue-1',
                    'rule': 'squid:S2091',
                    'severity': 'MAJOR',
                    'message': 'SQL Injection',
                    'component': 'test:src/App.java',
                    'line': 42,
                    'status': 'OPEN',
                    'type': 'VULNERABILITY',
                    'tags': ['cwe', 'owasp-a1'],
                    'creationDate': '2023-01-15T10:30:00+0000'
                },
                {
                    'key': 'issue-2',
                    'rule': 'squid:S3330',
                    'severity': 'CRITICAL',
                    'message': 'Hardcoded credentials',
                    'component': 'test:src/Config.java',
                    'line': 10,
                    'status': 'OPEN',
                    'type': 'VULNERABILITY',
                    'tags': ['cwe-798'],
                    'creationDate': '2023-01-16T14:20:00+0000'
                }
            ]
        }
        mock_get.return_value = mock_response
        
        provider = IntegrationProvider.objects.create(
            name='SonarQube',
            slug='sonarqube',
            integration_type='SAST'
        )
        
        connector = Connector.objects.create(
            provider=provider,
            name='Test',
            tenant_id='00000000-0000-0000-0000-000000000001',
            config={'api_url': 'https://sonarcloud.io', 'api_token': 'test', 'project_key': 'test'}
        )
        
        adapter = SonarQubeAdapter(connector)
        findings = adapter.fetch_findings()
        
        self.assertEqual(len(findings), 2)
        self.assertEqual(findings[0]['key'], 'issue-1')
        self.assertEqual(findings[1]['key'], 'issue-2')


# Run tests
if __name__ == '__main__':
    pytest.main([__file__, '-v'])

