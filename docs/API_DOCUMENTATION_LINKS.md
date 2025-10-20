# Project Hermes API Documentation Links

Hermes exposes APIs for managing integrations, scheduling syncs, and exporting normalized findings. Use the references below for development and automation.

## Primary Documentation
- **OpenAPI (Swagger UI)**: `https://hermes.<env>.gosentrix.io/api/docs/`
- **Static Schema**: `docs/README.md#api-surface` (commit-aligned description)
- **Postman Collection**: `/docs/postman/Hermes.postman_collection.json`
- **Connector Matrix**: `docs/INTEGRATION_TYPES.md`
- **Voyager Integration Guide**: `docs/HERMES_VOYAGER_INTEGRATION.md`

## Key Endpoints
| Domain | Endpoint | Purpose | Notes |
| --- | --- | --- | --- |
| Connectors | `GET /api/v1/connectors` | List connectors with auth status | Filter by `category`, `state` |
| Connectors | `POST /api/v1/connectors/{id}/authorize` | Complete OAuth/device flows | Accepts `redirect_uri`, `auth_code` |
| Jobs | `POST /api/v1/jobs` | Launch ad-hoc sync job | Requires internal token (Aegis exchange) |
| Jobs | `GET /api/v1/jobs/{id}` | Track job progress | Includes step-level metrics, error payload |
| Findings | `GET /api/v1/findings` | Query normalized findings | Supports cursor pagination |
| Exports | `POST /api/v1/exports/pioneer` | Push Core Records to Pioneer | HMAC signed with `X-Hermes-Signature` |
| Health | `/health/live`, `/health/ready`, `/health/tasks` | Application, database, Celery beat checks | `tasks` ensures scheduler heartbeats |
| Audit | `POST /api/v1/audit/events` | Emit audit events to Aegis | Use for integration lifecycle events |

## Environment Base URLs
| Environment | Base URL | Notes |
| --- | --- | --- |
| Development | `https://hermes.dev.gosentrix.io` | Backed by shared Postgres, mock connectors enabled |
| Staging | `https://hermes.stg.gosentrix.io` | Full connector catalog with sandbox credentials |
| Production | `https://hermes.gosentrix.io` | Whitelisted IP ranges only, compliance logging enabled |

## SDKs & Tools
- **Python Client**: `pip install gosentrix-hermes` (`sdk/python`)
- **Node Client**: `npm install @gosentrix/hermes-client`
- **CLI**: `./scripts/hermesctl.sh` (wraps API calls)

## Webhooks & Callbacks
- Outgoing webhooks documented in `docs/IMPLEMENTATION_SUMMARY.md#webhooks`
- Verify inbound requests with `X-Hermes-Signature` using HMAC SHA-256 (see `plugins/hermes-hmac-validator`)

Report documentation updates via Jira component **Hermes :: API**.
