"""Hermes client for Magellan compliance APIs."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
import uuid

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class MagellanClient:
    """Lightweight HTTP client for Magellan compliance endpoints."""

    def __init__(self, base_url: Optional[str] = None, service_token: Optional[str] = None):
        self.base_url = base_url or settings.MAGELLAN_API_URL.rstrip("/")
        self.timeout = 30
        self.service_token = service_token or settings.MAGELLAN_SERVICE_TOKEN

    def _headers(self, tenant_id: str, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.service_token}",
            "X-Tenant-ID": str(tenant_id),
            "X-Service": "hermes",
            "X-Request-ID": str(uuid.uuid4()),
        }
        if extra:
            headers.update(extra)
        return headers

    def get_compliance_rules(
        self,
        tenant_id: str,
        framework: str,
        phase: Optional[str] = None,
        control_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"framework": framework}
        if phase:
            params["phase"] = phase
        if control_ids:
            params["control_ids"] = control_ids

        logger.debug("Requesting compliance rules", extra={"tenant_id": tenant_id, "params": params})

        response = requests.get(
            f"{self.base_url}/api/v1/ontology/compliance/rules",
            params=params,
            headers=self._headers(tenant_id),
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def get_compliance_context(
        self,
        tenant_id: str,
        identifiers: List[str],
    ) -> Dict[str, Any]:
        payload = {"identifiers": identifiers}
        logger.debug(
            "Requesting compliance context",
            extra={"tenant_id": tenant_id, "identifier_count": len(identifiers)},
        )

        response = requests.post(
            f"{self.base_url}/api/v1/ontology/compliance/context",
            json=payload,
            headers=self._headers(tenant_id, {"Content-Type": "application/json"}),
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def get_compliance_status(self, tenant_id: str, framework: str) -> Dict[str, Any]:
        logger.debug("Requesting compliance status", extra={"tenant_id": tenant_id, "framework": framework})
        response = requests.get(
            f"{self.base_url}/api/v1/ontology/compliance/status/{framework}",
            headers=self._headers(tenant_id),
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()
