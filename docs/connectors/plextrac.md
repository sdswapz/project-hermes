# Plextrac Connector Setup Guide

## Overview

The Plextrac connector enables bidirectional synchronization between your Plextrac PTaaS platform and the ASPM system. This guide covers setup, configuration, and troubleshooting for the complete integration workflow.

## Prerequisites

### 1. Plextrac Instance Requirements

**Plextrac Setup Checklist:**
- [ ] **Active Plextrac Subscription** with API access enabled
- [ ] **Plextrac Version:** 2.0+ (recommended 2.5+)
- [ ] **Instance URL:** Unique URL in format `https://{instance-name}.plextrac.com` or custom domain
  - Example: `https://reporting.certuscyber.com`
- [ ] **Admin Access:** Required to create API users and configure webhooks
- [ ] **API User Created:** Dedicated service account for connector (not personal account)
  - Username: `api_connector@company.com` (recommended)
  - Role: Admin or Custom role with API permissions
- [ ] **No IP Restrictions:** Ensure API user isn't restricted by IP whitelist, OR add your connector's IP

### 2. API Credentials & Authentication

**Required Credentials:**
```
PLEXTRAC_INSTANCE_URL = https://reporting.certuscyber.com
PLEXTRAC_USERNAME = api_connector@company.com
PLEXTRAC_PASSWORD = {secure-password}
PLEXTRAC_TENANT_ID = {obtained-on-first-auth}
PLEXTRAC_API_TOKEN = {obtained-on-first-auth}
```

**Obtaining Credentials:**
1. **Create API User in Plextrac:**
   - Admin > Users > Add User
   - Set role to "Admin" or custom API role
   - Enable "Allow API Access"

2. **Get Initial Token:**
   ```bash
   curl -X POST https://reporting.certuscyber.com/api/v1/authenticate \
     -H "Content-Type: application/json" \
     -d '{
       "username": "api_connector@company.com",
       "password": "your-secure-password"
     }'
   ```
   Response will include `tenant_id` and `api_token`

3. **Store Securely:**
   - Use environment variables (not hardcoded)
   - Use secrets manager (AWS Secrets, HashiCorp Vault, etc.)
   - Rotate credentials every 90 days

**Token Expiration:**
- Plextrac tokens expire after ~24 hours
- Implement automatic token refresh before expiry
- Re-authenticate if 401 errors occur

### 3. Custom Fields Configuration in Plextrac

**Create Custom Fields for ASPM Data:**

Before pushing data from ASPM to Plextrac, create custom fields to store enriched data.

**In Plextrac Admin Panel:**
- Go to **Settings > Custom Fields**
- Create the following fields:

**For Findings:**
| Field Name | Type | Description | Required |
|-----------|------|-------------|----------|
| `risk_score` | Number | ASPM risk score (0-10) | No |
| `aspm_severity` | Dropdown | Severity from ASPM (CRITICAL, HIGH, MEDIUM, LOW, INFO) | No |
| `remediation_deadline` | Date | Target remediation date | No |
| `cvss_score` | Number | CVSS v3.1 score | No |
| `cwe_id` | Text | CWE identifier (e.g., CWE-89) | No |
| `external_ticket_id` | Text | JIRA ticket ID, GitHub issue, etc. | No |
| `aspm_dedup_hash` | Text | Internal dedup hash (for tracking) | No |
| `last_sync_timestamp` | DateTime | Last sync from ASPM | No |

**For Assets:**
| Field Name | Type | Description | Required |
|-----------|------|-------------|----------|
| `risk_score` | Number | Asset risk score (0-10) | No |
| `business_criticality` | Dropdown | Critical, High, Medium, Low | No |
| `environment` | Dropdown | Production, Staging, Development | No |
| `owner` | Text | Team/person responsible | No |
| `aspm_last_scan_date` | DateTime | Last security scan date | No |

### 4. ASPM Platform Readiness

**Your ASPM Platform Must Have:**
- [ ] **Ontology Store:** Database storing normalized findings (should already exist)
- [ ] **Change Tracking:** Ability to detect when findings change status/metadata
- [ ] **Mapping Layer:** Transformation code from Plextrac to your ontology (should already exist)
- [ ] **Audit Trail:** Store of all changes with timestamps (for reconciliation)
- [ ] **Sync State Store:** Ability to track `last_sync_timestamp` per connector
- [ ] **Deduplication Logic:** Ability to identify same finding across sources
- [ ] **Event Queue:** (Optional) Message queue (RabbitMQ, Kafka, SQS) for async updates

**Example Sync State Schema:**
```json
{
  "connector_id": "plextrac",
  "instance_url": "https://reporting.certuscyber.com",
  "last_pull_timestamp": "2025-10-19T10:00:00Z",
  "last_push_timestamp": "2025-10-19T10:15:00Z",
  "status": "SUCCESS|FAILED",
  "error_message": null,
  "findings_synced": 542,
  "findings_updated": 23,
  "findings_created": 5
}
```

### 5. Network & Firewall Requirements

**Connectivity Checklist:**
- [ ] **Outbound HTTPS (443):** Connector server can reach `*.plextrac.com`
- [ ] **DNS Resolution:** Can resolve Plextrac instance URL
- [ ] **No Proxy Issues:** If behind corporate proxy, configure proxy settings
- [ ] **TLS/SSL Verification:** Valid SSL certificates (don't disable cert verification)
- [ ] **Timeout Configuration:** 30-60 second timeout for API requests

**Firewall Rules (if applicable):**
```
Protocol: HTTPS (TCP 443)
Destination: {your-plextrac-instance}.plextrac.com
Source: {your-connector-server-ip}
Direction: Outbound
```

### 6. Rate Limiting & Quotas

**Plextrac API Rate Limits:**
Check with Plextrac support for your plan's limits. Typical limits:
- **Requests per minute:** 1000-2000 RPS
- **Burst limit:** 100 concurrent requests
- **Daily quota:** Typically unlimited for enterprise

**Recommended Connector Behavior:**
```
- Batch size: Max 100 findings per request
- Pagination: Use limit=100, offset=0
- Delay between requests: 100-200ms (to avoid rate limiting)
- Bulk operations: Batch up to 500 updates in single request
- Retry backoff: Exponential (1s, 2s, 4s, 8s with jitter)
- Max retries: 3 attempts before failure
```

### 7. Data Consistency & Conflict Resolution Strategy

**Define Before Implementation:**
- [ ] **Source of Truth:** Is Plextrac or ASPM authoritative?
  - Recommended: ASPM for status/enrichment, Plextrac for initial findings
- [ ] **Conflict Resolution:** What happens when both systems change same field?
  - Option A: ASPM wins (latest write)
  - Option B: Plextrac wins (original source)
  - Option C: Merge strategy (combine data, flag for manual review)
- [ ] **Sync Direction:**
  - Findings: Plextrac → ASPM (pull only)
  - Status: ASPM → Plextrac (push only)
  - Enrichment: ASPM → Plextrac (push only)
  - Assets: Bidirectional (with conflict resolution)

### 8. Monitoring & Logging Setup

**Before Deployment, Configure:**
- [ ] **Log Destination:** Centralized logging (CloudWatch, Splunk, ELK, etc.)
- [ ] **Metrics Collection:** Prometheus, DataDog, or CloudWatch
- [ ] **Alerts:** Alert on sync failures, rate limiting, auth errors
- [ ] **Audit Trail:** All API calls logged with timestamps and users

**Key Metrics to Track:**
```
- sync_duration_seconds
- findings_pulled
- findings_pushed
- findings_updated
- findings_created
- api_errors_count
- rate_limit_hits
- auth_failures
- connector_uptime
```

**Example Alert Rules:**
```
Alert if:
- Sync fails 3 times in a row
- 401 Unauthorized (token expired)
- Response time > 60 seconds
- 403 Forbidden (permissions)
- Error rate > 5%
- Rate limit exceeded
```

### 9. Ontology Store Requirements

**Your Ontology Store Must Support:**
- [ ] **Upsert Operations:** INSERT OR UPDATE based on finding_id
- [ ] **Custom Field Storage:** Flexible schema for custom Plextrac fields
- [ ] **Timestamp Tracking:** `created_at`, `updated_at`, `last_synced_at`
- [ ] **Dedup Hash Storage:** Store hash for dedup detection
- [ ] **Audit Table:** Track all changes (who, what, when)
- [ ] **Transactional Support:** Atomic updates for consistency
- [ ] **Batch Operations:** Bulk insert/update 100+ records

**Example Ontology Table Schema:**
```sql
CREATE TABLE findings (
  id UUID PRIMARY KEY,
  source_id VARCHAR(255),
  source VARCHAR(50), -- 'plextrac'
  source_instance_url VARCHAR(255),
  client_id VARCHAR(255),
  report_id VARCHAR(255),
  finding_id VARCHAR(255),
  title TEXT NOT NULL,
  description TEXT,
  severity INT,
  status VARCHAR(50),
  sub_status VARCHAR(100),
  assigned_owner VARCHAR(255),
  
  -- Custom fields from Plextrac
  risk_score DECIMAL(4,1),
  cvss_score DECIMAL(4,1),
  cwe_id VARCHAR(50),
  remediation_deadline DATE,
  external_ticket_id VARCHAR(255),
  
  -- Sync tracking
  dedup_hash VARCHAR(64),
  is_duplicate BOOLEAN,
  duplicate_of_finding_id UUID,
  last_synced_at TIMESTAMP,
  
  -- Audit
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  synced_at TIMESTAMP
);

CREATE TABLE sync_state (
  connector_id VARCHAR(50) PRIMARY KEY,
  instance_url VARCHAR(255),
  last_pull_timestamp TIMESTAMP,
  last_push_timestamp TIMESTAMP,
  status VARCHAR(50),
  error_message TEXT,
  updated_at TIMESTAMP
);
```

### 10. API User Permissions

**Minimum Required Permissions for Connector:**
In Plextrac, the API user needs:
- [ ] **Read Clients:** View all client data
- [ ] **Read Reports:** View all reports for all clients
- [ ] **Read Findings:** View all findings in all reports
- [ ] **Read Assets:** View all assets
- [ ] **Update Findings:** Modify finding status, metadata, custom fields
- [ ] **Update Assets:** Modify asset data and custom fields
- [ ] **API Access:** Enabled
- [ ] **Audit Trail:** Can view activity logs

**Recommended Role:** "Admin" or create custom "API Connector" role with above permissions

### 11. Testing & Validation Environment

Before production deployment:
- [ ] **Staging Plextrac:** Test against non-production instance
- [ ] **Test Data:** Create test findings and assets in staging
- [ ] **Test API User:** Separate credentials for testing
- [ ] **Test Sync:** Perform end-to-end sync test
- [ ] **Rollback Plan:** Document how to revert if issues occur

## Step-by-Step Setup Workflow

### Phase 1: Initial Setup

1. **Access ASPM Dashboard**
   - Navigate to Integration Providers
   - Find "Plextrac" in the list
   - Click "Configure" or "Add Integration"

2. **Enter Credentials**
   - Instance URL: `https://your-instance.plextrac.com`
   - Username: `api_connector@company.com`
   - Password: `your-secure-password`
   - Click "Test Connection"

3. **Verify Connection**
   - Green checkmark indicates successful authentication
   - Review any warnings about custom fields
   - Note the tenant_id and API token (stored automatically)

### Phase 2: Discovery & Mapping

4. **Discover Plextrac Data**
   - System fetches all clients and reports
   - Review the discovered structure
   - Note any clients or reports to exclude

5. **Map Workspaces**
   - For each Plextrac client:
     - **Option A:** Create new ASPM workspace (recommended)
     - **Option B:** Map to existing workspace
     - **Option C:** Skip this client
   - Customize workspace names as needed

6. **Map Projects**
   - For each Plextrac report:
     - **Option A:** Create new ASPM project (recommended)
     - **Option B:** Map to existing project
     - **Option C:** Skip this report
   - Customize project names as needed

### Phase 3: Review & Apply

7. **Review Mappings**
   - Verify workspace mappings are correct
   - Verify project mappings are correct
   - Check total findings count to be synced

8. **Apply Mappings**
   - Click "Apply Mappings & Start Sync"
   - System creates ASPM workspaces/projects
   - Initial sync job is initiated

### Phase 4: Monitor Sync

9. **Track Progress**
   - Monitor real-time sync progress
   - View findings synced per project
   - Check for any errors or warnings

10. **Verify Results**
    - Navigate to ASPM dashboard
    - Verify workspaces and projects created
    - Check that findings appear in correct locations
    - Verify finding details and metadata

## Troubleshooting

### Common Issues

#### 1. Connection Test Fails

**Symptoms:**
- "Connection test failed" error
- 401 Unauthorized
- 403 Forbidden

**Solutions:**
- Verify credentials are correct
- Check API user has proper permissions
- Ensure API access is enabled for the user
- Verify instance URL is correct (no trailing slash)
- Check if IP restrictions are blocking the connector

#### 2. Custom Fields Not Found

**Symptoms:**
- Warning: "Custom fields not configured"
- Sync proceeds but custom data not stored

**Solutions:**
- Create required custom fields in Plextrac
- Use exact field names from the prerequisites
- Ensure field types match the requirements
- Re-run connection test after creating fields

#### 3. Sync Job Fails

**Symptoms:**
- Sync job status shows "FAILED"
- Error messages in sync details
- No findings appear in ASPM

**Solutions:**
- Check Hermes logs for detailed error messages
- Verify Plextrac API is accessible
- Check for rate limiting (429 errors)
- Ensure token hasn't expired (401 errors)
- Verify mappings are correct

#### 4. Partial Sync Results

**Symptoms:**
- Some findings sync, others don't
- Sync completes but count is lower than expected

**Solutions:**
- Check for findings with invalid data
- Verify all reports are mapped correctly
- Check for findings in archived reports
- Review sync logs for specific errors

#### 5. Duplicate Findings

**Symptoms:**
- Same finding appears multiple times
- Deduplication not working

**Solutions:**
- Check dedup hash generation logic
- Verify finding signatures are unique
- Review source metadata mapping
- Check for changes in Plextrac finding IDs

### Error Codes Reference

| Code | Meaning | Solution |
|------|---------|----------|
| 400 | Bad Request | Check request format and required fields |
| 401 | Unauthorized | Refresh API token or re-authenticate |
| 403 | Forbidden | Check API user permissions |
| 404 | Not Found | Verify client/report IDs exist |
| 429 | Rate Limited | Wait and retry with backoff |
| 500 | Server Error | Check Plextrac instance health |

### Log Analysis

**Key Log Locations:**
- Hermes: `/var/log/hermes/connector-sync.log`
- Celery: `/var/log/celery/worker.log`
- ASPM: `/var/log/aspm/connector.log`

**Important Log Patterns:**
```
# Successful sync
INFO: Sync completed for connector plextrac: 150 findings processed

# Authentication failure
ERROR: Authentication failed for plextrac: 401 Unauthorized

# Rate limiting
WARNING: Rate limited by Plextrac, retrying in 60s

# Custom field validation
WARNING: Custom field 'risk_score' not found in Plextrac
```

## Best Practices

### 1. Workspace/Project Mapping

**Recommended Approach:**
- Create new ASPM workspaces for each Plextrac client
- Create new ASPM projects for each Plextrac report
- Use descriptive names that match your organization structure
- Avoid mapping multiple Plextrac entities to the same ASPM entity

**Naming Conventions:**
- Workspaces: `{Client Name} - Plextrac`
- Projects: `{Report Name} - {Client Name}`
- Include date for time-sensitive reports

### 2. Sync Scheduling

**Recommended Schedule:**
- Initial sync: Manual trigger after setup
- Incremental sync: Every 1-4 hours
- Push updates: Real-time or every 15 minutes
- Full refresh: Weekly or after major changes

### 3. Data Management

**Finding Lifecycle:**
- New findings: Automatically synced from Plextrac
- Status changes: Pushed from ASPM to Plextrac
- Metadata updates: Bidirectional sync
- Resolved findings: Marked as closed in both systems

**Data Retention:**
- Keep sync history for 90 days
- Archive old findings after 1 year
- Maintain audit trail for compliance

### 4. Security Considerations

**Credential Management:**
- Use dedicated API user (not personal account)
- Rotate credentials every 90 days
- Store credentials in secure vault
- Monitor API usage for anomalies

**Data Privacy:**
- Ensure PII is handled according to policy
- Use field-level encryption for sensitive data
- Implement data retention policies
- Regular security audits

### 5. Performance Optimization

**Sync Performance:**
- Use batch operations for bulk updates
- Implement pagination for large datasets
- Cache frequently accessed data
- Monitor and tune sync intervals

**System Resources:**
- Allocate sufficient memory for large syncs
- Use connection pooling for API calls
- Implement circuit breakers for resilience
- Monitor disk space for logs and temp data

## API Reference

### Connection Test
```bash
POST /api/v1/connector-orchestration/plextrac/test-connection
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password"
}
```

### Discovery
```bash
POST /api/v1/connector-orchestration/plextrac/discover
{
  "connector_id": "uuid-of-connector"
}
```

### Apply Mappings
```bash
POST /api/v1/connector-orchestration/plextrac/apply-mappings
{
  "connector_id": "uuid-of-connector",
  "workspace_mappings": [
    {
      "plextrac_client_id": "123",
      "action": "create",
      "workspace_data": {
        "name": "Acme Corp - Plextrac",
        "description": "Client workspace from Plextrac"
      }
    }
  ],
  "project_mappings": [
    {
      "plextrac_report_id": "456",
      "action": "create",
      "project_data": {
        "name": "Q4 2025 Pen Test - Acme Corp",
        "workspace_id": "uuid-of-workspace"
      }
    }
  ]
}
```

### Sync Status
```bash
GET /api/v1/connector-orchestration/plextrac/sync-status?job_id=uuid-of-sync-job
```

## Support & Resources

### Documentation Links
- [Plextrac API Documentation](https://docs.plextrac.com/api/)
- [ASPM Integration Guide](../integration-guide.md)
- [Troubleshooting Common Issues](../troubleshooting.md)

### Support Channels
- **Technical Issues:** Create ticket in ASPM support portal
- **Plextrac Issues:** Contact Plextrac support
- **Integration Questions:** Check community forum

### Version Compatibility
- **Plextrac:** 2.0+ (tested with 2.5+)
- **ASPM:** 1.0+ (current version)
- **API Version:** v1 (Plextrac), v1 (ASPM)

---

*Last updated: October 2025*
*Version: 1.0*