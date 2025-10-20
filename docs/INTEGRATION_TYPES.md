# Project Hermes - Integration Types Catalog

## Overview

Project Hermes now supports **17 different security and compliance integration types**, covering the entire security lifecycle from code analysis to incident response.

---

## 🔒 Security Testing & Scanning

### 1. SAST - Static Application Security Testing
**Description**: Analyze source code for security vulnerabilities without executing the program.

**Example Providers**:
- SonarQube
- Checkmarx
- Veracode
- Fortify
- Semgrep

**Use Cases**:
- Detect code vulnerabilities in CI/CD
- Find hardcoded secrets and credentials
- Enforce secure coding standards
- Track technical debt

### 2. DAST - Dynamic Application Security Testing
**Description**: Test running applications for vulnerabilities by simulating attacks.

**Example Providers**:
- OWASP ZAP
- Burp Suite
- Acunetix
- Netsparker
- StackHawk

**Use Cases**:
- API security testing
- Web application vulnerability scanning
- Authentication/authorization testing
- Configuration testing

### 3. SCA - Software Composition Analysis
**Description**: Identify vulnerabilities and license issues in open-source dependencies.

**Example Providers**:
- Snyk
- WhiteSource (Mend)
- Black Duck
- Sonatype Nexus
- Dependabot

**Use Cases**:
- Track vulnerable dependencies
- License compliance
- Supply chain security
- Dependency update monitoring

### 4. Container Security
**Description**: Scan container images and runtime environments for vulnerabilities.

**Example Providers**:
- Aqua Security
- Twistlock (Prisma Cloud)
- Anchore
- Trivy
- Docker Scout

**Use Cases**:
- Image vulnerability scanning
- Runtime protection
- Kubernetes security
- Registry scanning

### 5. API Security
**Description**: Specialized testing for API endpoints and integrations.

**Example Providers**:
- Salt Security
- Noname Security
- 42Crunch
- Traceable AI
- Wallarm

**Use Cases**:
- API discovery and inventory
- Authentication testing
- Rate limiting validation
- Data exposure detection

### 6. IaC - Infrastructure as Code
**Description**: Scan infrastructure configurations for security misconfigurations.

**Example Providers**:
- Checkov
- Terraform Cloud
- Bridgecrew
- CloudSploit
- Terrascan

**Use Cases**:
- Terraform/CloudFormation scanning
- Kubernetes manifest validation
- Policy as code enforcement
- Compliance drift detection

### 7. Secrets Scanning
**Description**: Detect exposed credentials, API keys, and sensitive data.

**Example Providers**:
- GitGuardian
- TruffleHog
- GitHub Secret Scanning
- SpectralOps
- git-secrets

**Use Cases**:
- Prevent credential leaks
- Scan commit history
- Monitor public repositories
- Rotate exposed secrets

---

## ☁️ Cloud & Infrastructure

### 8. Cloud Security (CSPM)
**Description**: Cloud Security Posture Management for cloud infrastructure.

**Example Providers**:
- AWS Security Hub
- Google Security Command Center
- Azure Security Center
- Prisma Cloud
- Wiz

**Use Cases**:
- Multi-cloud visibility
- Misconfiguration detection
- Compliance monitoring
- Asset inventory

---

## 🎯 Security Program Management

### 9. Threat Modeling
**Description**: Structured threat analysis and risk assessment tools.

**Example Providers**:
- IriusRisk
- ThreatModeler
- Microsoft Threat Modeling Tool
- OWASP Threat Dragon
- PyTM

**Use Cases**:
- Design-phase security review
- Attack surface mapping
- Control gap analysis
- Risk prioritization

### 10. Code Review
**Description**: Peer review and security gate enforcement in pull requests.

**Example Providers**:
- GitHub PR Reviews
- GitLab Code Review
- Gerrit
- Crucible
- ReviewBoard

**Use Cases**:
- Security-focused code review
- Policy enforcement (Checkov in PR)
- Automated approval gates
- Security champion workflows

---

## 🔴 Offensive Security

### 11. Penetration Testing
**Description**: Manual or automated penetration testing engagements.

**Example Providers**:
- Manual consultant reports (PDF/CSV import)
- Metasploit exports
- Core Impact
- Custom scripts

**Use Cases**:
- Periodic security assessments
- Compliance requirements (PCI, SOC2)
- Validate defenses
- Retest vulnerabilities

### 12. PTaaS - Penetration Testing as a Service
**Description**: Continuous pentesting platforms with API integrations.

**Example Providers**:
- Cobalt
- Synack
- Bishop Fox
- NetSPI
- HackerOne PTaaS

**Use Cases**:
- Continuous security validation
- On-demand testing
- Retest workflows
- Evidence and report tracking

### 13. Red Team / Purple Teaming
**Description**: Advanced adversary simulation and defensive exercises.

**Example Providers**:
- Caldera
- Prelude Operator
- Atomic Red Team
- Custom frameworks
- RT engagement dashboards

**Use Cases**:
- Attack path testing
- Detection capability validation
- Team training exercises
- Security control effectiveness

### 14. Bug Bounty / VDP
**Description**: Crowdsourced security testing and vulnerability disclosure programs.

**Example Providers**:
- HackerOne
- Bugcrowd
- Synack
- YesWeHack
- Intigriti

**Use Cases**:
- Continuous crowd testing
- Triage automation
- Bounty payment tracking
- Disclosure management
- Duplicate detection

---

## 🔔 Communication & Incident Response

### 15. COMMUNICATION - ChatOps & Incident Management ✨ NEW
**Description**: ChatOps, incident management, ticketing, and notification tools for security operations.

**Example Providers**:
- **Incident Management**: PagerDuty, Opsgenie, VictorOps
- **ChatOps**: Slack, Microsoft Teams, Discord
- **Ticketing**: Jira, ServiceNow, Linear, Asana
- **Notifications**: Twilio, SendGrid, PushOver

**Use Cases**:
- Alert routing and escalation
- Security incident coordination
- Automated ticket creation for findings
- Team notifications on critical issues
- Runbook automation
- Post-mortem tracking

**Integration Patterns**:
- **Outbound**: Send findings/alerts to channels
- **Inbound**: Receive incident webhooks
- **Bidirectional**: Update finding status from chat commands
- **Automation**: Create tickets automatically for high-severity findings

**Example Workflows**:
1. Critical finding detected → Create PagerDuty incident → Alert on-call engineer
2. High-severity finding → Post to Slack security channel → Create Jira ticket
3. Pentest complete → Notify team in Teams → Update project status
4. SLA breach → Escalate via Opsgenie → Page security lead

---

## 📋 Governance, Risk & Compliance

### 16. COMPLIANCE - GRC & Policy Management ✨ NEW
**Description**: Policy management, GRC platforms, and audit evidence automation.

**Example Providers**:
- **GRC Platforms**: Vanta, Drata, Secureframe, OneTrust
- **Policy Management**: Orca Policy, OPA (Open Policy Agent)
- **Audit Tools**: AuditBoard, LogicGate, ZenGRC
- **Compliance**: Compliance.ai, ComplyAdvantage

**Use Cases**:
- SOC 2 / ISO 27001 evidence collection
- Policy violation tracking
- Compliance dashboard updates
- Audit trail aggregation
- Control effectiveness measurement
- Risk register integration

**Integration Patterns**:
- **Evidence Export**: Push findings/artifacts to GRC platform
- **Control Mapping**: Link findings to compliance controls
- **Policy Sync**: Import policies and check against findings
- **Audit Trail**: Export logs and evidence for auditors

**Example Workflows**:
1. Sync findings to Vanta → Map to SOC 2 controls → Update compliance status
2. Sync pentest reports to Drata → Generate audit evidence → Track remediation
3. Policy violation detected → Create risk entry → Assign to owner → Track mitigation
4. Quarterly audit → Export all findings → Generate compliance report

---

## 🛡️ Detection & Monitoring

### 17. SIEM - Security Information & Event Management ✨ NEW
**Description**: Centralized logging, correlation, detection systems, and security analytics.

**Example Providers**:
- **SIEM**: Splunk, Datadog Security, Elastic Security, IBM QRadar
- **Log Management**: Sumo Logic, LogRhythm, Graylog
- **Detection**: Chronicle, Panther, Securonix
- **Analytics**: Azure Sentinel, Google Chronicle

**Use Cases**:
- Security event correlation
- Alert enrichment with finding context
- Detection rule validation
- Threat hunting data feeds
- Incident investigation
- Security metrics dashboards

**Integration Patterns**:
- **Inbound**: Ingest SIEM alerts as findings
- **Outbound**: Send findings for correlation
- **Bidirectional**: Enrich SIEM events with asset context
- **Query**: Run searches against historical data

**Example Workflows**:
1. SAST finding → Send to Splunk → Correlate with runtime alerts → Create incident
2. SIEM alert → Check for related findings → Enrich with vulnerability context
3. Pentest IOCs → Feed to detection rules → Validate detection capability
4. Security dashboard → Query findings → Display trends → Generate executive report

---

## 📊 Integration Type Matrix

| Type | Count | Phase | Primary Use | Automation Level |
|------|-------|-------|-------------|------------------|
| **SAST** | 5+ providers | Build | Code security | High |
| **DAST** | 5+ providers | Verify | Runtime testing | Medium |
| **SCA** | 5+ providers | Build | Dependency security | High |
| **Container** | 4+ providers | Build/Operate | Image security | High |
| **API Security** | 4+ providers | Verify | API testing | Medium |
| **IaC** | 5+ providers | Design/Build | Config security | High |
| **Secrets** | 4+ providers | All phases | Credential leaks | High |
| **Cloud** | 4+ providers | Operate | Infrastructure | High |
| **Threat Modeling** | 4+ providers | Design | Risk analysis | Manual/Hybrid |
| **Code Review** | 3+ providers | Build | Peer review | Manual/Hybrid |
| **Pen Test** | N/A | Verify | Manual testing | Manual |
| **PTaaS** | 5+ providers | Verify | Continuous testing | Medium |
| **Red Team** | Custom | Verify | Adversary sim | Manual |
| **Bug Bounty** | 5+ providers | All phases | Crowd testing | Medium |
| **Communication** ✨ | 10+ providers | All phases | Notifications | High |
| **Compliance** ✨ | 8+ providers | All phases | GRC/Audit | Medium |
| **SIEM** ✨ | 8+ providers | Operate | Detection/Analytics | High |

---

## 🎯 Phase Mapping

### Design Phase
- Threat Modeling
- Compliance (policy definition)

### Build Phase
- SAST
- SCA
- Container Security
- IaC Scanning
- Secrets Scanning
- Code Review

### Verify Phase
- DAST
- API Security
- Penetration Testing
- PTaaS
- Red Team

### Operate Phase
- Cloud Security (CSPM)
- SIEM
- Communication (incident response)
- Compliance (evidence collection)
- Bug Bounty (continuous)

---

## 🔧 Example Provider Configurations

### Communication - PagerDuty

```json
{
  "type": "communication",
  "name": "PagerDuty Security Incidents",
  "slug": "pagerduty-security",
  "auth_method": "api_key",
  "configuration": {
    "api_key": "encrypted",
    "service_id": "PXXXXXX",
    "severity_mapping": {
      "critical": "critical",
      "high": "error",
      "medium": "warning",
      "low": "info"
    },
    "auto_create_incident": true
  }
}
```

### Compliance - Vanta

```json
{
  "type": "compliance",
  "name": "Vanta SOC 2",
  "slug": "vanta-soc2",
  "auth_method": "oauth2",
  "configuration": {
    "client_id": "encrypted",
    "client_secret": "encrypted",
    "framework": "soc2",
    "control_mapping": {
      "CC6.1": ["sast", "code_review"],
      "CC6.6": ["secrets", "access_control"],
      "CC7.2": ["dast", "pen_test"]
    },
    "evidence_auto_export": true
  }
}
```

### SIEM - Splunk

```json
{
  "type": "siem",
  "name": "Splunk Enterprise Security",
  "slug": "splunk-es",
  "auth_method": "api_key",
  "configuration": {
    "host": "splunk.company.com",
    "port": 8089,
    "api_key": "encrypted",
    "index": "security_findings",
    "sourcetype": "hermes:finding",
    "correlation_enabled": true,
    "alert_threshold": "high"
  }
}
```

---

## 📦 Updated Integration Count

**Total Integration Types**: 17

### By Category
- **Security Testing**: 8 types (SAST, DAST, SCA, Container, API, IaC, Secrets, Cloud)
- **Offensive Security**: 4 types (Pentest, PTaaS, Red Team, Bug Bounty)
- **Security Program**: 2 types (Threat Modeling, Code Review)
- **Operations**: 3 types (Communication, Compliance, SIEM) ✨ NEW

### By Automation Level
- **High Automation**: 11 types
- **Medium Automation**: 4 types  
- **Manual/Hybrid**: 2 types

---

## 🔄 Cross-Domain Use Cases

### Use Case 1: Critical Finding Response Chain
```
SAST detects SQL injection (Critical)
  ↓
Communication connector → Create PagerDuty incident
  ↓
Communication connector → Post to Slack #security
  ↓
Communication connector → Create Jira ticket
  ↓
SIEM connector → Send to Splunk for correlation
  ↓
Compliance connector → Log as audit evidence
```

### Use Case 2: Compliance Evidence Collection
```
Quarterly audit required
  ↓
Compliance connector → Query Vanta for required evidence
  ↓
Export findings from: SAST, DAST, Pentest
  ↓
Link to compliance controls (CC6.1, CC7.2, etc.)
  ↓
Generate evidence package
  ↓
Submit to auditor via Compliance platform
```

### Use Case 3: Detection Validation
```
Red Team exercise completed
  ↓
Import attack paths and IOCs
  ↓
SIEM connector → Check if alerts fired
  ↓
Communication connector → Notify detection team
  ↓
Findings → Compare expected vs actual detections
  ↓
Compliance connector → Document detection gaps
```

---

## 🎨 UI Categorization

### Security Findings View
**Primary types**: SAST, DAST, SCA, Container, API, IaC, Secrets, Cloud

### Offensive Security View
**Primary types**: Pentest, PTaaS, Red Team, Bug Bounty

### Compliance Dashboard
**Primary types**: Compliance, Threat Modeling, Code Review

### Operations Center
**Primary types**: Communication, SIEM, Cloud

---

## 🚀 Provider Examples by Type

### Communication Providers

| Provider | Type | Primary Use | Integration Method |
|----------|------|-------------|-------------------|
| **PagerDuty** | Incident Mgmt | Alert routing | API + Webhooks |
| **Opsgenie** | Incident Mgmt | On-call escalation | API |
| **Slack** | ChatOps | Team notifications | Webhooks + Bot API |
| **Microsoft Teams** | ChatOps | Enterprise comms | Graph API |
| **Jira** | Ticketing | Issue tracking | REST API |
| **ServiceNow** | Ticketing | Enterprise ITSM | REST API |
| **Linear** | Ticketing | Modern issue tracking | GraphQL API |
| **Discord** | ChatOps | Developer comms | Webhooks |

### Compliance Providers

| Provider | Type | Primary Use | Integration Method |
|----------|------|-------------|-------------------|
| **Vanta** | GRC | SOC 2 automation | API |
| **Drata** | GRC | Compliance automation | API |
| **Secureframe** | GRC | Multi-framework | API |
| **OneTrust** | Policy Mgmt | Privacy/security | API |
| **AuditBoard** | Audit | Audit workflows | API |
| **ZenGRC** | GRC | Risk management | API |
| **LogicGate** | Risk | Risk quantification | API |

### SIEM Providers

| Provider | Type | Primary Use | Integration Method |
|----------|------|-------------|-------------------|
| **Splunk** | SIEM | Enterprise security | REST API + HEC |
| **Datadog Security** | SIEM | Cloud-native | API |
| **Elastic Security** | SIEM | Open-source SIEM | Elasticsearch API |
| **Azure Sentinel** | SIEM | Cloud SIEM | Azure API |
| **Google Chronicle** | SIEM | Cloud detection | API |
| **Sumo Logic** | Log Mgmt | Log analytics | Collector API |
| **Panther** | Detection | Cloud SIEM | GraphQL API |
| **IBM QRadar** | SIEM | Enterprise SIEM | REST API |

---

## 📝 Configuration Examples

### ChatOps Integration (Slack)

```python
from integrations.models import IntegrationProvider, IntegrationType

IntegrationProvider.objects.create(
    type=IntegrationType.COMMUNICATION,
    name="Slack Security Alerts",
    slug="slack-security",
    api_base_url="https://slack.com/api",
    supported_auth_methods=["oauth2", "webhook"],
    field_mappings={
        "severity_to_color": {
            "critical": "#8B00FF",  # Purple
            "high": "#DC2626",      # Red
            "medium": "#F59E0B",    # Orange
            "low": "#FCD34D"        # Yellow
        },
        "channel_mapping": {
            "critical": "#security-critical",
            "high": "#security-high",
            "default": "#security"
        }
    },
    default_sync_interval_minutes=0,  # Push-only
    is_active=True
)
```

### GRC Integration (Vanta)

```python
IntegrationProvider.objects.create(
    type=IntegrationType.COMPLIANCE,
    name="Vanta",
    slug="vanta",
    api_base_url="https://api.vanta.com",
    supported_auth_methods=["api_key"],
    field_mappings={
        "framework": "soc2",
        "control_mapping": {
            "CC6.1": ["sast", "code_review"],
            "CC6.6": ["secrets", "iac"],
            "CC7.2": ["dast", "pen_test"],
            "CC8.1": ["bug_bounty", "ptaas"]
        },
        "evidence_types": ["findings", "artifacts", "sync_logs"]
    },
    default_sync_interval_minutes=1440,  # Daily
    is_active=True
)
```

### SIEM Integration (Splunk)

```python
IntegrationProvider.objects.create(
    type=IntegrationType.SIEM,
    name="Splunk Enterprise Security",
    slug="splunk-es",
    api_base_url="https://splunk.company.com:8089",
    supported_auth_methods=["api_key", "token"],
    field_mappings={
        "index": "security_findings",
        "sourcetype": "hermes:finding",
        "field_mapping": {
            "title": "event_title",
            "severity": "severity",
            "asset_identifier": "dest",
            "connector_name": "source_tool"
        },
        "correlation_fields": ["asset_identifier", "vuln_signature"]
    },
    default_sync_interval_minutes=5,  # Real-time
    is_active=True
)
```

---

## 🔄 Normalized Finding Schema Extensions

For the new integration types:

### Communication Findings
```json
{
  "source_type": "communication",
  "title": "Incident Response Time SLA Breach",
  "severity": "medium",
  "asset_type": "incident",
  "asset_identifier": "INC-2025-001",
  "metadata": {
    "incident_id": "PXXXXXX",
    "response_time_minutes": 45,
    "sla_minutes": 30,
    "escalated_to": "security-lead@company.com"
  }
}
```

### Compliance Findings
```json
{
  "source_type": "compliance",
  "title": "SOC 2 CC6.1 - Missing SAST Evidence",
  "severity": "high",
  "asset_type": "control",
  "asset_identifier": "CC6.1",
  "metadata": {
    "framework": "soc2",
    "control_id": "CC6.1",
    "gap_type": "missing_evidence",
    "required_evidence": ["sast_results", "code_review_logs"],
    "due_date": "2025-03-31"
  }
}
```

### SIEM Findings
```json
{
  "source_type": "siem",
  "title": "Suspicious Authentication Pattern Detected",
  "severity": "high",
  "asset_type": "user_account",
  "asset_identifier": "user@company.com",
  "metadata": {
    "alert_id": "SPLUNK-12345",
    "correlation_search": "brute_force_detection",
    "event_count": 150,
    "time_window_minutes": 5,
    "source_ips": ["203.0.113.1", "203.0.113.2"]
  }
}
```

---

## 🎯 Total Ecosystem

**Project Hermes now supports 17 integration types** covering:

✅ **Code Security** (SAST, SCA, Secrets, Code Review)  
✅ **Application Security** (DAST, API Security)  
✅ **Infrastructure Security** (Cloud, Container, IaC)  
✅ **Offensive Security** (Pentest, PTaaS, Red Team, Bug Bounty)  
✅ **Security Program** (Threat Modeling)  
✅ **Operations** (Communication, SIEM) ✨  
✅ **Governance** (Compliance) ✨  

### Complete Security Lifecycle Coverage

```
Design → Build → Verify → Operate → Govern
   ↓       ↓       ↓        ↓         ↓
  TMT    SAST    DAST    Cloud    Compl.
         SCA     PTaaS    SIEM     Comms
         IaC     Red
         Secrets Team
```

---

## 📚 Documentation References

- **All Types**: See this document
- **API Endpoints**: http://localhost:8001/api/docs/
- **Provider Setup**: Project Hermes/README.md
- **Integration Guide**: HERMES_VOYAGER_INTEGRATION.md

---

**🎉 17 integration types ready for production use!**

*From code analysis to incident response - complete security tool ecosystem integration.*

