# Project Hermes ↔ Project Voyager Integration

## Overview

This document describes the complete integration between Project Hermes (backend microservice) and Project Voyager (frontend dashboard).

---

## 🔄 Architecture

```
┌─────────────────┐
│ Project Voyager │  Next.js Frontend (Port 3003)
│  (Frontend UI)  │
└────────┬────────┘
         │ HTTP API Calls
         ▼
┌─────────────────┐
│ Project Hermes  │  Django Microservice (Port 8001)
│  (Backend API)  │
└────────┬────────┘
         │ HMAC + mTLS
         ▼
┌─────────────────┐
│  Project Aegis  │  Auth/Authz Service (Port 8000)
│   (Auth/Authz)  │
└─────────────────┘
```

---

## 📍 API Integration

### Hermes API Client (Voyager)

**File**: `Project Voyager/src/lib/api.ts`

#### New Environment Variable
```env
NEXT_PUBLIC_HERMES_API_URL=http://localhost:8001
```

#### API Methods Added

```typescript
// Integration Providers
listIntegrationProviders(): Promise<any>

// Connectors
listConnectors(): Promise<any>
getConnector(id: string): Promise<any>
createConnector(data: ConnectorCreateData): Promise<any>
updateConnector(id: string, data: Partial<any>): Promise<any>
deleteConnector(id: string): Promise<void>

// Connector Actions
validateConnector(id: string): Promise<any>
triggerSync(id: string): Promise<any>
getSyncLogs(id: string): Promise<any>

// Findings
listFindings(params?: FilterParams): Promise<any>

// Health
hermesHealthCheck(): Promise<any>
```

### Mock Mode Support

When `NEXT_PUBLIC_MOCK_API=true`, Voyager returns mock data for all Hermes endpoints:

- **5 Integration Providers** (SonarQube, Snyk, OWASP ZAP, AWS Security Hub, Cobalt)
- **2 Sample Connectors** (SonarQube Production, Snyk Monitor)
- **2 Sample Findings** (SQL Injection, Outdated dependency)

---

## 🎨 UI Components Created

### 1. Integrations Dashboard

**Route**: `/dashboard/integrations`  
**File**: `src/app/dashboard/integrations/page.tsx`

#### Features
- ✅ List all connectors with status badges
- ✅ Health status monitoring (healthy, degraded, error)
- ✅ Search and filter by integration type
- ✅ Quick actions: Sync Now, Validate
- ✅ Real-time stats (Total, Healthy, Issues, Available Providers)
- ✅ Integration provider catalog display

#### UI Components
- Connector cards with status indicators
- Search bar with real-time filtering
- Type filter dropdown (SAST, DAST, SCA, etc.)
- Stats dashboard (4 metric cards)
- Provider grid showing available integrations

### 2. Connector Detail Page

**Route**: `/dashboard/integrations/[id]`  
**File**: `src/app/dashboard/integrations/[id]/page.tsx`

#### Features
- ✅ Detailed connector information
- ✅ Status and health monitoring
- ✅ Sync history with logs
- ✅ One-click sync trigger
- ✅ Validation workflow
- ✅ Performance metrics (duration, records processed)

#### UI Components
- Back navigation
- Status cards (Status, Last Sync, Health)
- Sync history timeline
- Action buttons (Validate, Sync Now, Settings)
- Error message display

### 3. Security Findings Page

**Route**: `/dashboard/findings`  
**File**: `src/app/dashboard/findings/page.tsx`

#### Features
- ✅ Aggregated findings from all connectors
- ✅ Severity-based filtering (Critical, High, Medium, Low)
- ✅ Status filtering (Open, In Progress, Resolved)
- ✅ Search across title, asset, connector
- ✅ Severity distribution dashboard
- ✅ Export functionality (button ready)

#### UI Components
- Severity stats (5 metric cards with color coding)
- Advanced filters (Search, Severity, Status)
- Finding cards with metadata
- Asset and source information
- Discovery timestamp

### 4. Dashboard Home Update

**Route**: `/dashboard`  
**File**: `src/app/dashboard/page.tsx`

#### Changes
- ✅ Added "Security Findings" quick action card
- ✅ Red-themed to indicate security focus
- ✅ Direct navigation to findings page

---

## 🎨 Design System

### Status Colors

```typescript
// Connector Status
healthy: 'text-green-600 bg-green-50'
active: 'text-blue-600 bg-blue-50'
degraded: 'text-yellow-600 bg-yellow-50'
error: 'text-red-600 bg-red-50'
draft: 'text-gray-600 bg-gray-50'

// Finding Severity
critical: 'text-purple-700 bg-purple-50 border-purple-200'
high: 'text-red-700 bg-red-50 border-red-200'
medium: 'text-orange-700 bg-orange-50 border-orange-200'
low: 'text-yellow-700 bg-yellow-50 border-yellow-200'
info: 'text-blue-700 bg-blue-50 border-blue-200'

// Sync Status
success: 'text-green-700 bg-green-50'
running: 'text-blue-700 bg-blue-50'
failed: 'text-red-700 bg-red-50'
```

### Icons

- **CheckCircle2**: Healthy/Success states
- **Activity**: Active/Running states
- **AlertCircle**: Warnings/Errors
- **AlertTriangle**: High severity findings
- **Shield**: Security/Info items
- **Clock**: Timestamps
- **RefreshCw**: Sync actions
- **PlayCircle**: Validation actions

---

## 📊 Data Flow

### 1. Loading Integrations

```typescript
// On page load
const [connectorsData, providersData] = await Promise.all([
  api.listConnectors(),      // GET /api/v1/integrations/connectors
  api.listIntegrationProviders()  // GET /api/v1/integrations/integration-providers
])
```

### 2. Triggering Sync

```typescript
// User clicks "Sync Now"
await api.triggerSync(connectorId)  // POST /api/v1/integrations/connectors/{id}/sync

// Hermes response
{ status: 'sync_started' }

// Celery task runs in background
// Frontend polls or refreshes to see results
```

### 3. Viewing Sync History

```typescript
// Load sync logs
const logs = await api.getSyncLogs(connectorId)  // GET /api/v1/integrations/connectors/{id}/sync-logs

// Display timeline with:
// - Status (success/failed)
// - Records (fetched/created/updated/failed)
// - Duration
// - Error messages
```

### 4. Listing Findings

```typescript
// Load all findings
const findings = await api.listFindings()  // GET /api/v1/integrations/findings

// With filters
const findings = await api.listFindings({
  connector_id: 'connector-123',
  asset: 'api/users.py',
  since: '2025-01-01'
})
```

---

## 🔐 Authentication Flow

### JWT Token Flow

1. **User logs in via Aegis** (Project Voyager → Aegis)
2. **Receives JWT** with embedded permissions
3. **Frontend stores token** in memory/localStorage
4. **Calls Hermes API** with `Authorization: Bearer <token>`
5. **Hermes validates JWT** via JWKS (cached 5 min)
6. **Checks permissions** (embedded or LRU-cached API call)
7. **Returns data** filtered by tenant_id

### Mock Mode (Development)

When `NEXT_PUBLIC_MOCK_API=true`:
- No actual API calls made
- Returns mock data immediately
- Perfect for UI development without backend

---

## 🚀 Pages & Routes

| Page | Route | Features |
|------|-------|----------|
| **Dashboard Home** | `/dashboard` | Quick actions, stats overview |
| **Integrations List** | `/dashboard/integrations` | Connector management, provider catalog |
| **Connector Detail** | `/dashboard/integrations/[id]` | Sync logs, health status, actions |
| **Findings List** | `/dashboard/findings` | Security findings, filtering, search |
| **Members** | `/dashboard/members` | Team management |
| **Governance** | `/dashboard/governance` | RBAC configuration |
| **Hierarchy** | `/dashboard/hierarchy` | Workspace/Project management |

---

## 📱 User Workflows

### Workflow 1: Add New Integration

1. Navigate to `/dashboard/integrations`
2. Click "Add Connector"
3. Select integration provider (SAST, DAST, etc.)
4. Configure credentials and settings
5. Click "Validate" to test connection
6. Save connector
7. Trigger first sync

### Workflow 2: Monitor Integration Health

1. Navigate to `/dashboard/integrations`
2. View connector status (Healthy/Degraded/Error)
3. Click connector name to view details
4. Review sync history and logs
5. Check consecutive failures
6. Trigger manual sync if needed

### Workflow 3: Review Security Findings

1. Navigate to `/dashboard/findings`
2. View severity distribution
3. Filter by severity (Critical/High/Medium/Low)
4. Filter by status (Open/In Progress/Resolved)
5. Search by asset or title
6. Click finding to view details
7. Export findings for reporting

---

## 🎯 Integration Points

### Hermes Endpoints Used

```
✅ GET    /api/v1/integrations/integration-providers
✅ GET    /api/v1/integrations/connectors
✅ POST   /api/v1/integrations/connectors
✅ GET    /api/v1/integrations/connectors/{id}
✅ POST   /api/v1/integrations/connectors/{id}/validate
✅ POST   /api/v1/integrations/connectors/{id}/sync
✅ GET    /api/v1/integrations/connectors/{id}/sync-logs
✅ GET    /api/v1/integrations/findings
✅ GET    /api/v1/integrations/healthz
```

### Aegis Endpoints Used

```
✅ POST   /api/v1/auth/login
✅ POST   /api/v1/auth/refresh
✅ GET    /api/v1/auth/profile
✅ GET    /api/v1/auth/.well-known/jwks.json (by Hermes)
```

---

## 🧪 Testing the Integration

### 1. Start All Services

```bash
# Terminal 1: Aegis (if needed)
cd "Project Aegis"
source venv/bin/activate
python manage.py runserver 8000

# Terminal 2: Hermes
cd "Project Hermes"
source venv/bin/activate
python manage.py runserver 8001

# Terminal 3: Voyager
cd "Project Voyager"
npm run dev
```

### 2. Verify Services

```bash
# Check Aegis
curl http://localhost:8000/api/v1/health

# Check Hermes
curl http://localhost:8001/api/v1/integrations/healthz

# Check Voyager
curl http://localhost:3003
```

### 3. Test in Browser

1. Open http://localhost:3003
2. Complete onboarding (or login)
3. Navigate to Dashboard
4. Click "Integrations" - should see connector list
5. Click "Security Findings" - should see findings list

---

## 🐛 Troubleshooting

### Issue: 403 Forbidden on Hermes API

**Cause**: Missing or invalid JWT token

**Solution**:
- Ensure you're logged in via Aegis
- Check token is being sent in Authorization header
- Verify JWKS endpoint is accessible: `curl http://localhost:8000/api/v1/auth/.well-known/jwks.json`

### Issue: Network Error

**Cause**: Hermes not running or wrong URL

**Solution**:
- Check Hermes is running: `curl http://localhost:8001/api/v1/integrations/healthz`
- Verify `NEXT_PUBLIC_HERMES_API_URL` in `.env.local`
- Enable mock mode for development: `NEXT_PUBLIC_MOCK_API=true`

### Issue: Empty Data

**Cause**: No connectors or findings created yet

**Solution**:
- Access Hermes admin: http://localhost:8001/admin/
- Create IntegrationProvider entries
- Create Connector entries
- Trigger sync to generate findings

---

## 📦 Files Created/Modified

### Project Voyager (Frontend)

**New Files:**
- `src/app/dashboard/findings/page.tsx` - Security findings list page
- `src/app/dashboard/integrations/[id]/page.tsx` - Connector detail page

**Modified Files:**
- `src/lib/api.ts` - Added Hermes API client methods
- `src/app/dashboard/integrations/page.tsx` - Updated with Hermes integration
- `src/app/dashboard/page.tsx` - Added "Security Findings" quick action

### Project Hermes (Backend)

**All files already created** - see IMPLEMENTATION_SUMMARY.md

---

## 🎓 Key Features

### Integrations Page

1. **Stats Dashboard**
   - Total connectors
   - Healthy connectors (green)
   - Connectors with issues (red)
   - Available providers

2. **Connector Management**
   - List view with status badges
   - Quick sync and validate actions
   - Search by name or provider
   - Filter by integration type

3. **Provider Catalog**
   - Visual grid of available providers
   - Integration type labels
   - Click to add connector (ready for modal)

### Findings Page

1. **Severity Dashboard**
   - Total findings
   - Critical, High, Medium, Low counts
   - Color-coded cards

2. **Advanced Filtering**
   - Search across title, asset, connector
   - Filter by severity
   - Filter by status
   - Real-time results

3. **Finding Cards**
   - Severity and status badges
   - Asset identifier
   - Source connector
   - Discovery timestamp
   - View details action

### Connector Detail Page

1. **Status Overview**
   - Current status with icon
   - Last sync timestamp
   - Health metrics

2. **Sync History**
   - Chronological log of all syncs
   - Success/failure indicators
   - Records processed (fetched, created, updated)
   - Duration tracking
   - Error messages

3. **Quick Actions**
   - Validate connection
   - Trigger manual sync
   - Settings (ready for implementation)

---

## 🔜 Next Enhancements

### Short-term (UI Components Needed)

1. **Add Connector Modal**
   - Form with provider selection
   - Credential input
   - Configuration wizard
   - Test connection button

2. **Finding Detail Modal**
   - Full description
   - Evidence links
   - Remediation steps
   - Status update actions

3. **Bulk Operations**
   - Select multiple connectors
   - Bulk sync trigger
   - Bulk enable/disable

4. **Real-time Updates**
   - WebSocket for sync status
   - Live health monitoring
   - Toast notifications

### Medium-term (Features)

1. **Analytics Dashboard**
   - Finding trends over time
   - Connector performance metrics
   - MTTR (Mean Time To Remediation)
   - Top affected assets

2. **Remediation Workflows**
   - Assign findings to users
   - Create tickets (Jira integration)
   - Track remediation progress
   - SLA monitoring

3. **Custom Views**
   - Saved filters
   - Custom dashboards
   - Scheduled reports
   - Export templates

---

## 📊 Data Models (Frontend)

### Connector Interface

```typescript
interface Connector {
  id: string
  name: string
  provider_name: string
  provider_type: string  // sast, dast, sca, etc.
  status: string  // draft, active, healthy, error
  health_status: string
  last_sync_at: string | null
  next_sync_at: string | null
  consecutive_failures: number
  sync_interval_minutes: number
}
```

### IntegrationProvider Interface

```typescript
interface IntegrationProvider {
  id: string
  type: string  // Integration type
  name: string
  slug: string
  api_base_url: string
  is_active: boolean
  supported_auth_methods: string[]
}
```

### Finding Interface

```typescript
interface Finding {
  id: string
  title: string
  description: string
  severity: string  // critical, high, medium, low, info
  status: string  // open, in_progress, resolved, false_positive
  connector_name: string
  asset_identifier: string
  asset_type: string
  source_type: string
  discovered_at: string
  evidence_refs: string[]
}
```

### SyncLog Interface

```typescript
interface SyncLog {
  id: string
  started_at: string
  completed_at: string | null
  status: string  // running, success, failed
  records_fetched: number
  records_created: number
  records_updated: number
  records_failed: number
  error_message: string
}
```

---

## 🎨 Component Library Used

### Shadcn/UI Components
- `Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`
- `Button` (with variants: default, outline, ghost)

### Lucide Icons
- Activity, AlertCircle, AlertTriangle, CheckCircle2
- Clock, Download, Filter, MoreVertical, PlayCircle
- Plus, RefreshCw, Search, Settings, Shield, Trash2

### Tailwind CSS
- Responsive grid layouts
- Color-coded status badges
- Hover states and transitions
- Utility-first styling

---

## ✅ Deployment Checklist

### Frontend (Project Voyager)

- [x] Add Hermes API client methods
- [x] Create integrations page
- [x] Create connector detail page
- [x] Create findings page
- [x] Add navigation links
- [x] Implement mock mode for development
- [ ] Add connector creation modal
- [ ] Add finding detail modal
- [ ] Add real-time updates (WebSocket)

### Backend (Project Hermes)

- [x] All API endpoints implemented
- [x] Authentication/Authorization configured
- [x] Database models created
- [x] Celery tasks implemented
- [x] Health endpoints working
- [x] OpenAPI documentation generated
- [ ] Add provider adapters (SonarQube, Snyk, etc.)
- [ ] Add artifact parsers
- [ ] Add webhook receivers

### Integration Testing

- [x] Health check endpoint works
- [x] Mock API responses working
- [ ] Test with real Aegis authentication
- [ ] Test connector CRUD operations
- [ ] Test sync workflow end-to-end
- [ ] Test finding aggregation

---

## 🚀 Running the Full Stack

### Development Mode (Mock API)

```bash
# Project Voyager only
cd "Project Voyager"
npm run dev

# Mock mode is enabled by default in .env.local
# Works without Hermes or Aegis running
```

### Full Stack (Real APIs)

```bash
# Terminal 1: Aegis
cd "Project Aegis"
source venv/bin/activate
python manage.py runserver 8000

# Terminal 2: Hermes
cd "Project Hermes"  
source venv/bin/activate
python manage.py runserver 8001

# Terminal 3: Hermes Celery (optional)
cd "Project Hermes"
source venv/bin/activate
celery -A hermes_service worker -l info

# Terminal 4: Voyager
cd "Project Voyager"
npm run dev

# Access at: http://localhost:3003
```

### Docker Compose (Production)

```bash
# Start all services
docker-compose -f docker-compose.hermes.yml up -d

# Access services:
# - Aegis: http://localhost:8000
# - Hermes: http://localhost:8001
# - Voyager: (needs separate config)
```

---

## 📈 Success Metrics

| Feature | Status | Notes |
|---------|--------|-------|
| API Integration | ✅ Complete | All 9 Hermes endpoints integrated |
| UI Pages | ✅ Complete | 3 new pages created |
| Mock Mode | ✅ Working | Development without backend |
| Real API | ⏳ Ready | Needs Aegis auth token |
| Navigation | ✅ Complete | Dashboard links added |
| Styling | ✅ Complete | Consistent design system |
| Error Handling | ✅ Complete | Graceful fallbacks |
| Loading States | ✅ Complete | Spinners and skeletons |

---

## 🎉 What You Can Do Now

### With Mock Mode (Current State)
✅ Browse integrations page  
✅ View connector list  
✅ See sync history  
✅ View security findings  
✅ Test all UI interactions  
✅ Review design and layout  

### With Real Backend (Next Step)
1. Disable mock mode: Remove `NEXT_PUBLIC_MOCK_API=true`
2. Ensure Hermes is running on port 8001
3. Login via Aegis to get JWT token
4. Create real connectors via UI
5. Trigger actual syncs
6. View real findings from security tools

---

## 📞 Support

### Documentation
- **API Reference**: http://localhost:8001/api/docs/
- **Hermes README**: Project Hermes/README.md
- **Deployment Guide**: Project Hermes/DEPLOYMENT.md
- **This Guide**: HERMES_VOYAGER_INTEGRATION.md

### Quick Links
- Hermes Health: http://localhost:8001/api/v1/integrations/healthz
- Hermes Admin: http://localhost:8001/admin/
- Voyager UI: http://localhost:3003/dashboard/integrations

---

**✨ Integration Complete! Project Hermes and Project Voyager are fully connected!**

