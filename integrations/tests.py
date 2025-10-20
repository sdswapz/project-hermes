"""Integration tests for Hermes"""
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from unittest.mock import patch, Mock
from .models import IntegrationProvider, Connector, Finding, IntegrationType
from django.contrib.auth.models import User
import uuid


class IntegrationProviderModelTests(TestCase):
    """Tests for IntegrationProvider model"""
    
    def test_create_provider(self):
        """Test creating an integration provider"""
        provider = IntegrationProvider.objects.create(
            type=IntegrationType.SAST,
            name="SonarQube",
            slug="sonarqube",
            api_base_url="https://sonarqube.example.com",
            supported_auth_methods=["api_key"],
            default_sync_interval_minutes=60,
            is_active=True
        )
        
        self.assertEqual(provider.name, "SonarQube")
        self.assertEqual(provider.type, IntegrationType.SAST)
        self.assertTrue(provider.is_active)
    
    def test_provider_str_representation(self):
        """Test string representation of provider"""
        provider = IntegrationProvider.objects.create(
            type=IntegrationType.DAST,
            name="OWASP ZAP",
            slug="owasp-zap"
        )
        
        self.assertIn("OWASP ZAP", str(provider))


class ConnectorModelTests(TestCase):
    """Tests for Connector model with FSM"""
    
    def setUp(self):
        """Set up test provider"""
        self.provider = IntegrationProvider.objects.create(
            type=IntegrationType.SAST,
            name="Test Provider",
            slug="test-provider"
        )
        self.tenant_id = uuid.uuid4()
        self.user_id = uuid.uuid4()
    
    def test_create_connector_in_draft_state(self):
        """Test connector is created in draft state"""
        connector = Connector.objects.create(
            tenant_id=self.tenant_id,
            created_by_user_id=self.user_id,
            provider=self.provider,
            name="Test Connector",
            slug="test-connector",
            auth_method="api_key",
            encrypted_credentials="encrypted_data"
        )
        
        self.assertEqual(connector.status, 'draft')
        self.assertEqual(connector.name, "Test Connector")
    
    def test_connector_fsm_validation_transition(self):
        """Test FSM transition from draft to validating"""
        connector = Connector.objects.create(
            tenant_id=self.tenant_id,
            created_by_user_id=self.user_id,
            provider=self.provider,
            name="Test Connector",
            slug="test-connector",
            auth_method="api_key",
            encrypted_credentials="encrypted_data"
        )
        
        # Mock the Celery task
        with patch('integrations.tasks.validate_connector.delay'):
            connector.validate()
            connector.save()
        
        self.assertEqual(connector.status, 'validating')
    
    def test_connector_unique_slug_per_tenant(self):
        """Test slug uniqueness is enforced per tenant"""
        Connector.objects.create(
            tenant_id=self.tenant_id,
            created_by_user_id=self.user_id,
            provider=self.provider,
            name="Test Connector 1",
            slug="test-connector",
            auth_method="api_key",
            encrypted_credentials="encrypted_data"
        )
        
        # Same slug, same tenant should fail
        with self.assertRaises(Exception):
            Connector.objects.create(
                tenant_id=self.tenant_id,
                created_by_user_id=self.user_id,
                provider=self.provider,
                name="Test Connector 2",
                slug="test-connector",
                auth_method="api_key",
                encrypted_credentials="encrypted_data"
            )


class FindingModelTests(TestCase):
    """Tests for Finding model with idempotency"""
    
    def setUp(self):
        """Set up test data"""
        self.provider = IntegrationProvider.objects.create(
            type=IntegrationType.SAST,
            name="Test Provider",
            slug="test-provider"
        )
        self.connector = Connector.objects.create(
            tenant_id=uuid.uuid4(),
            created_by_user_id=uuid.uuid4(),
            provider=self.provider,
            name="Test Connector",
            slug="test-connector",
            auth_method="api_key",
            encrypted_credentials="encrypted_data"
        )
    
    def test_finding_generates_vuln_signature(self):
        """Test vuln_signature is auto-generated on save"""
        finding = Finding.objects.create(
            connector=self.connector,
            title="SQL Injection",
            description="SQL injection vulnerability found",
            severity="high",
            status="open",
            source_type="sast",
            asset_type="repo",
            asset_identifier="myapp/api/users.py",
            discovered_at=timezone.now()
        )
        
        self.assertIsNotNone(finding.vuln_signature)
        self.assertEqual(len(finding.vuln_signature), 64)  # SHA256 hex length
    
    def test_finding_idempotency(self):
        """Test same finding creates same signature"""
        finding1 = Finding.objects.create(
            connector=self.connector,
            title="SQL Injection",
            description="SQL injection vulnerability found",
            severity="high",
            status="open",
            source_type="sast",
            asset_type="repo",
            asset_identifier="myapp/api/users.py",
            discovered_at=timezone.now()
        )
        
        # Attempt to create duplicate (should fail due to unique_together)
        with self.assertRaises(Exception):
            Finding.objects.create(
                connector=self.connector,
                title="SQL Injection",
                description="Different description",
                severity="high",
                status="open",
                source_type="sast",
                asset_type="repo",
                asset_identifier="myapp/api/users.py",
                discovered_at=timezone.now()
            )


@override_settings(AEGIS_API_URL='http://testserver', AEGIS_SERVICE_SECRET='test-secret')
class ConnectorAPITests(APITestCase):
    """API tests for connector endpoints"""
    
    def setUp(self):
        """Set up test client and mock user"""
        self.client = APIClient()
        self.tenant_id = uuid.uuid4()
        self.user_id = uuid.uuid4()
        
        # Create test provider
        self.provider = IntegrationProvider.objects.create(
            type=IntegrationType.SAST,
            name="Test Provider",
            slug="test-provider"
        )
        
        # Mock authenticated user
        self.mock_user = type('MockUser', (), {
            'id': self.user_id,
            'tenant_id': self.tenant_id,
            'workspace_id': None,
            'email': "test@example.com",
            'features': ['integration_connector_list'],
            'permissions': {'integration_connector_list': 'write'},
            'permissions_etag': 'v1',
            'is_authenticated': True,
            '__str__': lambda self: f"MockUser({self.id})"
        })()
    
    def test_list_connectors_requires_authentication(self):
        """Test listing connectors requires authentication"""
        response = self.client.get('/api/v1/integrations/connectors/')
        self.assertEqual(response.status_code, 401)
    
    @patch('integrations.authentication.AegisJWTAuthentication.authenticate')
    def test_list_connectors_returns_tenant_filtered(self, mock_auth):
        """Test listing connectors filters by tenant"""
        mock_auth.return_value = (self.mock_user, 'fake-token')
        
        # Create connectors for this tenant
        Connector.objects.create(
            tenant_id=self.tenant_id,
            created_by_user_id=self.user_id,
            provider=self.provider,
            name="Connector 1",
            slug="connector-1",
            auth_method="api_key",
            encrypted_credentials="encrypted"
        )
        
        # Create connector for different tenant
        Connector.objects.create(
            tenant_id=uuid.uuid4(),
            created_by_user_id=uuid.uuid4(),
            provider=self.provider,
            name="Connector 2",
            slug="connector-2",
            auth_method="api_key",
            encrypted_credentials="encrypted"
        )
        
        response = self.client.get('/api/v1/integrations/connectors/')
        
        self.assertEqual(response.status_code, 200)
        # Should only see 1 connector (from our tenant)
        self.assertEqual(len(response.json()['results']), 1)
    
    def test_health_endpoints_are_public(self):
        """Test health endpoints don't require authentication"""
        response = self.client.get('/api/v1/integrations/healthz')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')
        
        response = self.client.get('/api/v1/integrations/readyz')
        self.assertIn(response.status_code, [200, 503])  # May fail if DB not available


class PermissionCachingTests(TestCase):
    """Tests for permission caching with LRU"""
    
    @patch('integrations.permissions.post_internal')
    def test_permission_cache_with_etag(self, mock_post):
        """Test permission caching uses etag in cache key"""
        from integrations.permissions import has_feature
        
        # Mock successful permission check
        mock_response = Mock()
        mock_response.ok = True
        mock_response.json.return_value = {'allowed': True}
        mock_post.return_value = mock_response
        
        user_id = str(uuid.uuid4())
        tenant_id = str(uuid.uuid4())
        
        # First call should hit API
        result1 = has_feature(user_id, tenant_id, 'test_feature', 'read', 'v1')
        self.assertTrue(result1)
        self.assertEqual(mock_post.call_count, 1)
        
        # Second call with same etag should use cache
        result2 = has_feature(user_id, tenant_id, 'test_feature', 'read', 'v1')
        self.assertTrue(result2)
        self.assertEqual(mock_post.call_count, 1)  # No additional call
        
        # Call with different etag should hit API again
        result3 = has_feature(user_id, tenant_id, 'test_feature', 'read', 'v2')
        self.assertTrue(result3)
        self.assertEqual(mock_post.call_count, 2)  # New API call


class ServiceToServiceAuthTests(TestCase):
    """Tests for HMAC service-to-service authentication"""
    
    @patch('integrations.ss_client.requests.post')
    def test_hmac_signature_generation(self, mock_post):
        """Test HMAC signature is correctly generated"""
        from integrations.ss_client import post_internal
        
        mock_response = Mock()
        mock_response.ok = True
        mock_response.json.return_value = {'status': 'ok'}
        mock_post.return_value = mock_response
        
        with override_settings(AEGIS_SERVICE_SECRET='test-secret'):
            post_internal('/test', {'key': 'value'})
        
        # Verify request was made with correct headers
        self.assertTrue(mock_post.called)
        call_kwargs = mock_post.call_args[1]
        self.assertIn('X-Service-Id', call_kwargs['headers'])
        self.assertIn('X-Signature', call_kwargs['headers'])
        self.assertEqual(call_kwargs['headers']['X-Service-Id'], 'hermes')
