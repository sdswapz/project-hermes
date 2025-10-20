# Project Hermes - Integration Lifecycle Management

A production-ready Django microservice for managing security tool integrations with comprehensive authentication, authorization, and observability.

## Overview

Project Hermes provides a complete integration lifecycle management system for 14+ security tool types including SAST, DAST, SCA, Cloud Security, Penetration Testing, Bug Bounty/VDP, and more.

## Key Features

- **Separate Database**: PostgreSQL with UUID references (no Foreign Keys to Aegis)
- **JWKS-based Auth**: RS256 JWT validation with 5-minute caching (no round-trip to Aegis)
- **HMAC Service Auth**: Signed requests with mTLS enforcement via Kong Gateway
- **Permission Caching**: LRU cache (10K entries) with permissions_etag for cache busting
- **Health Endpoints**: `/healthz` (liveness), `/readyz` (readiness with dependency checks)
- **Celery Reliability**: autoretry, exponential backoff, jitter, idempotency
- **OpenAPI Documentation**: Interactive Swagger UI at `/api/docs/`

## Architecture

### Service Communication

```
Client → Kong Gateway → Hermes (Port 8001)
                     ↓
                   Aegis (Port 8000) [Auth/Authz]
```

### Authentication Flow

1. **User requests** with `Bearer <JWT>` token
2. **Hermes** validates JWT locally using JWKS from Aegis (cached 5min)
3. **Embedded permissions** checked first (hot path, zero RTT)
4. **API fallback** to Aegis if permission not embedded (cached with LRU)

### Service-to-Service Auth

Hermes → Aegis internal APIs use:
- HMAC-SHA256 signature on request body
- `X-Service-Id: hermes` header
- `X-Signature` header with HMAC
- mTLS enforced by Kong Gateway

## API Endpoints

### Base Path: `/api/v1/integrations`

#### Connector Management
- `GET /connectors` - List all connectors
- `POST /connectors` - Create connector
- `GET /connectors/{id}` - Get connector details
- `PUT /connectors/{id}` - Update connector
- `DELETE /connectors/{id}` - Delete connector

#### Connector Actions
- `POST /connectors/{id}/validate` - Trigger validation workflow
- `POST /connectors/{id}/sync` - Manually trigger data sync
- `GET /connectors/{id}/sync-logs` - Get sync history

#### Providers & Findings
- `GET /integration-providers` - List available providers
- `GET /findings` - List findings with filtering (`?connector_id=&asset=&since=`)

#### Health
- `GET /healthz` - Liveness probe
- `GET /readyz` - Readiness probe (checks DB, Redis, Aegis)

## Setup

### Prerequisites

- Python 3.9+
- PostgreSQL 15+
- Redis 7+
- Running Project Aegis instance

### Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver 8001
```

### Celery Workers

```bash
# Start Celery worker
celery -A hermes_service worker -l info

# Start Celery Beat (scheduled tasks)
celery -A hermes_service beat -l info
```

## Configuration

### Environment Variables

```bash
# Django
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=localhost,hermes,127.0.0.1

# Database
DB_NAME=hermes_db
DB_USER=hermes_user
DB_PASSWORD=your-db-password
DB_HOST=localhost
DB_PORT=5432

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# Aegis Integration
AEGIS_API_URL=http://localhost:8000
AEGIS_SERVICE_SECRET=shared-secret-with-aegis
AEGIS_JWT_AUDIENCE=gosentrix-api

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3003

# Logging
LOG_LEVEL=INFO
```

## Integration Types Supported

### Security Testing & Scanning
1. **SAST** - Static Application Security Testing
2. **DAST** - Dynamic Application Security Testing
3. **SCA** - Software Composition Analysis
4. **Container** - Container Security
5. **API Security** - API Security Testing
6. **IaC** - Infrastructure as Code Scanning
7. **Secrets** - Secret Scanning
8. **Cloud** - Cloud Security Posture Management

### Security Program Management
9. **Threat Modeling** - Threat Model Management
10. **Code Review** - Code Review Integration

### Offensive Security
11. **Pen Test** - Penetration Testing
12. **PTaaS** - Penetration Testing as a Service
13. **Red Team** - Red Team Exercises
14. **Bug Bounty/VDP** - Bug Bounty and Vulnerability Disclosure Programs

### Operations & Compliance ✨ NEW
15. **Communication** - ChatOps, Incident Management, Ticketing, Notifications
16. **Compliance** - GRC, Policy Management, Audit Evidence Automation
17. **SIEM** - Security Information & Event Management, Detection Systems

## Models

### Connector

Integration connector instance with FSM lifecycle:

- **States**: draft → validating → active → syncing → healthy/degraded/error
- **Provider Modes**: automated, manual, hybrid
- **Sync Configuration**: interval, last sync, next sync
- **Health Tracking**: status, last check, consecutive failures

### Finding

Normalized security findings with:

- **Idempotent deduplication** via `vuln_signature`
- **Source tracking**: artifact_uri, report_id, evidence_refs
- **Asset mapping**: asset_type, asset_identifier
- **Severity & status** tracking

### Artifact

Raw artifacts downloaded from providers:

- **Storage**: S3/GCS URI with checksum
- **MIME type** detection
- **Provider artifact ID** for deduplication

### ConnectorSyncLog

Audit trail for sync operations:

- **Status**: running, success, partial, failed
- **Metrics**: records fetched/created/updated/failed
- **Error tracking**: message and timestamp

## Development

### Run Tests

```bash
python manage.py test
```

### Admin Interface

Access Django admin at `http://localhost:8001/admin/`

### API Documentation

Interactive Swagger UI at `http://localhost:8001/api/docs/`

## Production Deployment

See docker-compose.yml for container orchestration with:

- Hermes Django service
- Celery worker
- Celery beat scheduler
- PostgreSQL database
- Redis cache/broker
- Kong Gateway (mTLS, rate limiting, CORS)

## Aegis Integration

### Required Aegis Endpoints

Hermes requires these internal API endpoints in Aegis:

- `POST /api/v1/permissions/check` - Permission verification
- `POST /api/v1/audit/events` - Audit event ingestion
- `GET /api/v1/auth/.well-known/jwks.json` - JWT public keys

### HMAC Verification

Aegis verifies service-to-service requests using:

```python
from api.internal import verify_internal_signature

@verify_internal_signature
def post(self, request):
    # Request is authenticated and verified
    pass
```

## License

Proprietary - GoSentrix Engineering

## Support

For issues or questions, contact the GoSentrix Engineering team.

