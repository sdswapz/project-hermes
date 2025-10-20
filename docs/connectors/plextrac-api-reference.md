# Plextrac Connector API Reference

## Overview

This document provides a quick reference for all Plextrac connector API endpoints available in the ASPM platform.

## Base URL

All endpoints are prefixed with:
```
/api/v1/connector-orchestration/plextrac/
```

## Authentication

All requests require authentication via the ASPM platform's standard authentication mechanism (JWT tokens).

## Endpoints

### 1. Test Connection

**Purpose:** Verify credentials and API access to Plextrac instance.

**Endpoint:** `POST /api/v1/connector-orchestration/plextrac/test-connection`

**Request Body:**
```json
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password"
}
```

**Response (Success):**
```json
{
  "status": "success",
  "data": {
    "connection_status": "✓ Connected",
    "tenant_id": "abc123def456",
    "credentials_valid": true,
    "api_access": true,
    "custom_fields": {
      "risk_score": "✓ Found",
      "aspm_severity": "✓ Found",
      "remediation_deadline": "✓ Found"
    },
    "ready_to_proceed": true
  }
}
```

**Response (Error):**
```json
{
  "status": "error",
  "data": {
    "connection_status": "✗ Failed",
    "error_code": "AUTH_FAILED",
    "error_message": "Invalid credentials",
    "ready_to_proceed": false
  }
}
```

### 2. Discover Data

**Purpose:** Fetch all clients, reports, and users from Plextrac for mapping.

**Endpoint:** `POST /api/v1/connector-orchestration/plextrac/discover`

**Request Body:**
```json
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password"
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "clients": [
      {
        "id": "1001",
        "name": "Acme Corp",
        "user_count": 5,
        "report_count": 12,
        "suggestion": "workspace",
        "action": "create"
      }
    ],
    "reports": [
      {
        "id": "5001",
        "client_id": "1001",
        "client_name": "Acme Corp",
        "name": "Q4 2025 Penetration Test",
        "status": "Published",
        "finding_count": 42,
        "suggestion": "project",
        "action": "create"
      }
    ],
    "users": [
      {
        "id": "usr_12345",
        "email": "john.doe@acme.com",
        "name": "John Doe",
        "role": "Admin"
      }
    ],
    "summary": {
      "total_clients": 1,
      "total_reports": 1,
      "total_users": 1,
      "total_findings": 42
    }
  }
}
```

### 3. Fetch Reports

**Purpose:** Get detailed information about reports for a specific client.

**Endpoint:** `POST /api/v1/connector-orchestration/plextrac/fetch-reports`

**Request Body:**
```json
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password",
  "client_id": "1001"
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "client_id": "1001",
    "client_name": "Acme Corp",
    "reports": [
      {
        "id": "5001",
        "name": "Q4 2025 Penetration Test",
        "status": "Published",
        "classification": "Confidential",
        "finding_count": 42,
        "created_at": "2025-10-01T00:00:00Z",
        "updated_at": "2025-10-15T00:00:00Z"
      }
    ]
  }
}
```

### 4. Apply Mappings

**Purpose:** Create workspaces and projects based on user mapping decisions.

**Endpoint:** `POST /api/v1/connector-orchestration/plextrac/apply-mappings`

**Request Body:**
```json
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password",
  "clients_mapping": [
    {
      "plextrac_client_id": "1001",
      "action": "create_workspace",
      "workspace_name": "Acme Corp",
      "workspace_description": "Acme Corporation workspace"
    }
  ],
  "reports_mapping": [
    {
      "plextrac_report_id": "5001",
      "plextrac_client_id": "1001",
      "action": "create_project",
      "project_name": "Q4 2025 Penetration Test",
      "target_workspace_id": "ws_xyz123"
    }
  ]
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "mappings_created": 2,
    "workspaces_created": 1,
    "projects_created": 1,
    "mapping_ids": ["map_123", "map_456"],
    "ready_for_sync": true
  }
}
```

### 5. Sync Data

**Purpose:** Begin data synchronization for mapped workspaces and projects.

**Endpoint:** `POST /api/v1/connector-orchestration/plextrac/sync-data`

**Request Body:**
```json
{
  "instance_url": "https://reporting.certuscyber.com",
  "username": "api_connector@company.com",
  "password": "secure-password",
  "mapping_ids": ["map_123", "map_456"],
  "sync_options": {
    "include_findings": true,
    "include_assets": true,
    "include_users": true,
    "batch_size": 100
  }
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "sync_job_id": "sync_789",
    "status": "INITIATED",
    "total_mappings": 2,
    "estimated_duration": "5-10 minutes",
    "progress_url": "/api/v1/connector-orchestration/plextrac/sync-status?job_id=sync_789"
  }
}
```

### 6. Sync Status

**Purpose:** Get real-time status of data synchronization.

**Endpoint:** `GET /api/v1/connector-orchestration/plextrac/sync-status`

**Query Parameters:**
- `job_id` (required): The sync job ID returned from sync-data endpoint

**Example Request:**
```
GET /api/v1/connector-orchestration/plextrac/sync-status?job_id=sync_789
```

**Response (In Progress):**
```json
{
  "status": "success",
  "data": {
    "sync_job_id": "sync_789",
    "status": "IN_PROGRESS",
    "progress": {
      "percentage": 65,
      "completed_mappings": 1,
      "total_mappings": 2,
      "findings_synced": 28,
      "findings_stored": 28,
      "duplicates_detected": 3
    },
    "current_operation": "Syncing findings for Acme Corp - Q4 2025 Penetration Test",
    "estimated_completion": "2025-10-19T15:30:00Z"
  }
}
```

**Response (Completed):**
```json
{
  "status": "success",
  "data": {
    "sync_job_id": "sync_789",
    "status": "COMPLETED",
    "progress": {
      "percentage": 100,
      "completed_mappings": 2,
      "total_mappings": 2,
      "findings_synced": 42,
      "findings_stored": 39,
      "duplicates_detected": 3
    },
    "summary": {
      "workspaces_created": 1,
      "projects_created": 1,
      "findings_imported": 39,
      "assets_imported": 15,
      "users_imported": 5,
      "duration_seconds": 287
    },
    "completed_at": "2025-10-19T15:25:00Z"
  }
}
```

**Response (Failed):**
```json
{
  "status": "error",
  "data": {
    "sync_job_id": "sync_789",
    "status": "FAILED",
    "error_code": "SYNC_ERROR",
    "error_message": "Failed to sync findings for report 5001",
    "error_details": {
      "failed_mapping": "map_456",
      "last_successful_operation": "Synced findings for Acme Corp - Q4 2025 Penetration Test",
      "retry_count": 3
    },
    "failed_at": "2025-10-19T15:20:00Z"
  }
}
```

## Error Responses

### Common Error Codes

| Error Code | HTTP Status | Description |
|------------|-------------|-------------|
| `INVALID_CREDENTIALS` | 401 | Authentication failed |
| `CONNECTION_FAILED` | 400 | Cannot connect to Plextrac instance |
| `CUSTOM_FIELD_MISSING` | 400 | Required custom field not found |
| `RATE_LIMITED` | 429 | API rate limit exceeded |
| `MAPPING_ERROR` | 400 | Workspace/project mapping failed |
| `SYNC_ERROR` | 500 | Data synchronization failed |
| `INVALID_REQUEST` | 400 | Invalid request parameters |

### Error Response Format

```json
{
  "status": "error",
  "data": {
    "error_code": "INVALID_CREDENTIALS",
    "error_message": "Authentication failed with Plextrac",
    "error_details": {
      "plextrac_response": "Invalid username or password",
      "timestamp": "2025-10-19T15:00:00Z"
    },
    "remediation": "Please verify your credentials and try again"
  }
}
```

## Rate Limiting

The connector implements automatic rate limiting to respect Plextrac API limits:

- **Default delay:** 200ms between requests
- **Batch size:** 100 items per request
- **Retry logic:** Exponential backoff with jitter
- **Max retries:** 3 attempts per request

## Webhooks (Future)

Future versions will support webhooks for real-time updates:

```json
{
  "webhook_url": "https://your-aspm-instance.com/api/v1/webhooks/plextrac",
  "events": ["finding.updated", "finding.created", "asset.updated"],
  "secret": "webhook-secret-key"
}
```

## SDK Examples

### JavaScript/TypeScript

```typescript
import { PlextracConnector } from '@aspm/connectors';

const connector = new PlextracConnector({
  instanceUrl: 'https://reporting.certuscyber.com',
  username: 'api_connector@company.com',
  password: 'secure-password'
});

// Test connection
const connectionTest = await connector.testConnection();

// Discover data
const discovery = await connector.discover();

// Apply mappings
const mappings = await connector.applyMappings({
  clients_mapping: [/* ... */],
  reports_mapping: [/* ... */]
});

// Start sync
const syncJob = await connector.syncData({
  mapping_ids: mappings.mapping_ids
});

// Monitor progress
const status = await connector.getSyncStatus(syncJob.sync_job_id);
```

### Python

```python
from aspm_connectors import PlextracConnector

connector = PlextracConnector(
    instance_url='https://reporting.certuscyber.com',
    username='api_connector@company.com',
    password='secure-password'
)

# Test connection
connection_test = connector.test_connection()

# Discover data
discovery = connector.discover()

# Apply mappings
mappings = connector.apply_mappings({
    'clients_mapping': [/* ... */],
    'reports_mapping': [/* ... */]
})

# Start sync
sync_job = connector.sync_data({
    'mapping_ids': mappings['mapping_ids']
})

# Monitor progress
status = connector.get_sync_status(sync_job['sync_job_id'])
```

## Changelog

### Version 1.0.0 (October 2025)
- Initial release
- Basic connection testing
- Data discovery and mapping
- Workspace and project creation
- Findings and assets synchronization
- Real-time sync status monitoring

---

**Last Updated:** October 2025  
**API Version:** 1.0  
**Connector Version:** 1.0.0
