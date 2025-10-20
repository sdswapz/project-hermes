import json
from unittest.mock import patch
from django.test import TestCase
from django.conf import settings
from django.urls import reverse
from rest_framework.test import APIClient


def _make_debug_token(payload):
    import jwt
    return jwt.encode(payload, settings.INTERNAL_CONTEXT_SIGNING_KEY, algorithm="HS256")


class TestComplianceWorkflowAPI(TestCase):
    def setUp(self):
        self.client = APIClient()
        token = _make_debug_token(
            {
                "user_id": "00000000-0000-0000-0000-000000000999",
                "tenant_id": "00000000-0000-0000-0000-000000001000",
                "features": ["magellan.compliance:read"],
            }
        )
        self.client.credentials(HTTP_X_INTERNAL_CONTEXT=token)

    @patch("integrations.workflow_engine.ComplianceWorkflowEngine.execute_compliance_workflow")
    def test_compliance_workflow_success(self, mock_execute):
        mock_execute.return_value = {"status": "ok", "events": []}
        response = self.client.post(
            reverse("compliance-workflow"),
            data=json.dumps({"framework": "iso27001", "tenantId": "tenant-123"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        mock_execute.assert_called_once()

    def test_compliance_workflow_requires_auth(self):
        unauthenticated_client = APIClient()
        response = unauthenticated_client.post(
            reverse("compliance-workflow"),
            data=json.dumps({"framework": "iso27001", "tenantId": "tenant-123"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
