"""Event definitions for Hermes compliance workflows."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid


def _timestamp() -> str:
    return datetime.utcnow().isoformat() + "Z"


@dataclass
class WorkflowEvent:
    """Base event envelope for workflow orchestration."""

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    occurred_at: str = field(default_factory=_timestamp)
    tenant_id: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["event_type"] = self.__class__.__name__
        return data


@dataclass
class ComplianceVerificationStarted(WorkflowEvent):
    framework: str = ""
    assets: List[str] = field(default_factory=list)


@dataclass
class ComplianceRulesResolved(WorkflowEvent):
    framework: str = ""
    control_count: int = 0


@dataclass
class ScanTriggered(WorkflowEvent):
    framework: str = ""
    controls: List[str] = field(default_factory=list)
    assets: List[str] = field(default_factory=list)


@dataclass
class FindingsExportedToPioneer(WorkflowEvent):
    batch_id: Optional[str] = None
    finding_count: int = 0


@dataclass
class ComplianceStatusUpdated(WorkflowEvent):
    framework: str = ""
    compliance_percentage: float = 0.0


@dataclass
class ComplianceWorkflowCompleted(WorkflowEvent):
    framework: str = ""
    report_reference: Optional[str] = None
