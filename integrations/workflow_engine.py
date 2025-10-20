"""Workflow engine for orchestrating compliance verification."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
import uuid

from django.conf import settings

from integrations.events import (
    ComplianceRulesResolved,
    ComplianceStatusUpdated,
    ComplianceVerificationStarted,
    ComplianceWorkflowCompleted,
    FindingsExportedToPioneer,
    ScanTriggered,
    WorkflowEvent,
)
from integrations.magellan_client import MagellanClient
from integrations.pioneer_client import get_pioneer_client

logger = logging.getLogger(__name__)


class ComplianceWorkflowEngine:
    """
    Orchestrates compliance verification across Hermes, Pioneer, and Magellan.

    High-level steps:
        1. Query Magellan for control requirements.
        2. Trigger necessary scans via Hermes connectors.
        3. Await ingestion and export of findings to Pioneer.
        4. Request Pioneer normalization.
        5. Query Magellan for updated compliance status.
        6. Return consolidated report.
    """

    def __init__(self, magellan_client: Optional[MagellanClient] = None):
        self.magellan = magellan_client or MagellanClient()

    # === Public API =====================================================

    def execute_compliance_workflow(
        self,
        tenant_id: str,
        framework: str,
        assets: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        assets = assets or []
        events: List[WorkflowEvent] = []

        events.append(
            ComplianceVerificationStarted(tenant_id=tenant_id, framework=framework, assets=assets)
        )

        rules = self._get_compliance_rules(tenant_id, framework, events)
        scans = self._trigger_required_scans(tenant_id, rules, assets, events)
        findings_summary = self._monitor_and_export_findings(tenant_id, scans, events)
        report = self._generate_compliance_report(tenant_id, framework, events)

        events.append(
            ComplianceWorkflowCompleted(
                tenant_id=tenant_id,
                framework=framework,
                report_reference=report.get("report_reference"),
            )
        )

        return {
            "framework": framework,
            "assets": assets,
            "rules": rules,
            "scans": scans,
            "findings": findings_summary,
            "report": report,
            "events": [event.to_dict() for event in events],
        }

    # === Internal helpers ==============================================

    def _get_compliance_rules(
        self,
        tenant_id: str,
        framework: str,
        events: List[WorkflowEvent],
    ) -> Dict[str, Any]:
        if not settings.COMPLIANCE_WORKFLOW_ENABLED:
            logger.info("Compliance workflow disabled via feature flag")
            return {}

        try:
            rules = self.magellan.get_compliance_rules(tenant_id=tenant_id, framework=framework)
            control_count = len(rules.get("controls", []))
            events.append(
                ComplianceRulesResolved(
                    tenant_id=tenant_id,
                    framework=framework,
                    control_count=control_count,
                )
            )
            return rules
        except Exception as exc:
            logger.error(
                "Failed to retrieve compliance rules",
                extra={"tenant_id": tenant_id, "framework": framework},
                exc_info=True,
            )
            raise

    def _trigger_required_scans(
        self,
        tenant_id: str,
        rules: Dict[str, Any],
        assets: List[str],
        events: List[WorkflowEvent],
    ) -> Dict[str, Any]:
        controls = rules.get("controls", []) if rules else []
        required_tools = sorted(
            {
                tool
                for control in controls
                for tool in control.get("required_tools", [])
            }
        )

        if not required_tools:
            logger.info("No required tools defined in compliance rules")
            return {"required_tools": [], "jobs": []}

        logger.info(
            "Triggering scans for compliance workflow",
            extra={"tenant_id": tenant_id, "tools": required_tools, "assets": assets},
        )

        # Placeholder: In a full implementation this would enqueue connector-specific jobs.
        jobs = [
            {
                "tool": tool,
                "job_id": f"compliance-{tool}",
                "status": "queued",
            }
            for tool in required_tools
        ]

        events.append(
            ScanTriggered(
                tenant_id=tenant_id,
                framework=rules.get("framework", {}).get("slug", ""),
                controls=[c.get("id") for c in controls if c.get("id")],
                assets=assets,
                payload={"jobs": jobs},
            )
        )

        return {"required_tools": required_tools, "jobs": jobs}

    def _monitor_and_export_findings(
        self,
        tenant_id: str,
        scans: Dict[str, Any],
        events: List[WorkflowEvent],
    ) -> Dict[str, Any]:
        # Placeholder: In production this would check scan completion, fetch findings, etc.
        finding_count = len(scans.get("required_tools", [])) * 5  # heuristic
        batch_id = f"batch-{uuid.uuid4()}"

        logger.info(
            "Simulating findings export to Pioneer",
            extra={"tenant_id": tenant_id, "batch_id": batch_id, "count": finding_count},
        )

        events.append(
            FindingsExportedToPioneer(
                tenant_id=tenant_id,
                batch_id=batch_id,
                finding_count=finding_count,
            )
        )

        # Optional: notify Pioneer client (no-op here)
        pioneer_client = get_pioneer_client()
        pioneer_client.notify_export(batch_id=batch_id, tenant_id=tenant_id, finding_count=finding_count)

        return {"batch_id": batch_id, "finding_count": finding_count}

    def _generate_compliance_report(
        self,
        tenant_id: str,
        framework: str,
        events: List[WorkflowEvent],
    ) -> Dict[str, Any]:
        try:
            status = self.magellan.get_compliance_status(tenant_id=tenant_id, framework=framework)
        except Exception as exc:
            logger.error(
                "Failed to obtain compliance status from Magellan",
                extra={"tenant_id": tenant_id, "framework": framework},
                exc_info=True,
            )
            raise

        compliance_pct = status.get("compliance_percentage", 0.0)
        events.append(
            ComplianceStatusUpdated(
                tenant_id=tenant_id,
                framework=framework,
                compliance_percentage=compliance_pct,
                payload={"status": status},
            )
        )

        report_reference = f"compliance-report-{framework}-{uuid.uuid4()}"

        return {
            "status": status,
            "report_reference": report_reference,
        }
