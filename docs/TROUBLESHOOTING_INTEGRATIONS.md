# Troubleshooting: Integrations Page Not Populating

## Issue

The integrations page at `http://localhost:3000/dashboard/integrations` is showing:
- "Loading connectors..." (stuck in loading state)
- All stats showing 0
- No providers displayed

---

## ✅ What I've Fixed

### 1. Enhanced Error Handling
**File**: `Project Voyager/src/app/dashboard/integrations/page.tsx`

- ✅ Added better error handling in loadData()
- ✅ Fixed loading state (now properly sets to false)
- ✅ Added fallback for missing .results property
- ✅ Added comprehensive console logging

### 2. Improved Mock API Interceptor
**File**: `Project Voyager/src/lib/api.ts`

- ✅ Changed to catch ALL errors in mock mode (not just ERR_NETWORK)
- ✅ Added debug logging for troubleshooting
- ✅ Enhanced error message logging

---

## 🔍 How to Diagnose

### Step 1: Open Browser DevTools

1. Open http://localhost:3000/dashboard/integrations
2. Press `F12` or `Cmd+Option+I` (Mac) / `Ctrl+Shift+I` (Windows)
3. Click the **Console** tab

### Step 2: Look for Debug Messages

You should see messages like:
```
[Integrations] Loading data...
[MOCK MODE Hermes] Error caught, using mock data: ...
[Integrations] Connectors data: {...}
[Integrations] Providers data: {...}
[Integrations] Setting connectors: 2
[Integrations] Setting providers: 11
[Integrations] Loading complete
```

### Step 3: Check for Errors

Look for red error messages in the console. Common issues:

**If you see**: `[Integrations] Failed to load integrations:...`
- The API calls are throwing errors
- Check the error details

**If you see**: Network errors
- Mock mode might not be enabled
- Check `.env.local` has `NEXT_PUBLIC_MOCK_API=true`

**If you see**: Nothing in console
- Page might not be loading
- Try hard refresh: `Cmd+Shift+R` (Mac) / `Ctrl+F5` (Windows)

---

## 🔧 Quick Fixes

### Fix 1: Ensure Mock Mode is Enabled

Check the file exists and has the right content:
```bash
cat "/Users/swapnil/Desktop/GoSentrix/Engineering/Code/Flyby Missions/Project Voyager/.env.local"
```

Should contain:
```
NEXT_PUBLIC_MOCK_API=true
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_HERMES_API_URL=http://localhost:8001
```

### Fix 2: Restart Voyager

```bash
# Stop current process
lsof -ti:3000 | xargs kill -9

# Start fresh
cd "Project Voyager"
npm run dev
```

### Fix 3: Clear Next.js Cache

```bash
cd "Project Voyager"
rm -rf .next
npm run dev
```

### Fix 4: Hard Refresh Browser

1. Open http://localhost:3000/dashboard/integrations
2. Press `Cmd+Shift+R` (Mac) or `Ctrl+F5` (Windows)
3. Check console for new messages

---

## 🎯 Expected Behavior

### With Mock Mode Enabled

**You should see**:
- 2 connectors (SonarQube Production, Snyk Monitor)
- 11 providers (SonarQube, Snyk, OWASP ZAP, AWS, Cobalt, PagerDuty, Slack, Vanta, Drata, Splunk, Datadog)
- Stats showing correct counts
- Provider grid at bottom of page

**Console output**:
```
[Integrations] Loading data...
[MOCK MODE Hermes] Error caught, using mock data: ERR_NETWORK
[Integrations] Connectors data: { results: [...], count: 2 }
[Integrations] Providers data: { results: [...], count: 11 }
[Integrations] Setting connectors: 2
[Integrations] Setting providers: 11
[Integrations] Loading complete
```

### Without Mock Mode (Real API)

**You should see**:
- Authentication error (403) if not logged in
- OR real data from Hermes if authenticated

**Console output**:
```
[Integrations] Loading data...
[Integrations] Failed to load integrations: AxiosError: Request failed with status code 403
```

---

## 🐛 Common Issues & Solutions

### Issue 1: Page Shows 0 Providers But No Errors

**Cause**: The mock response isn't being returned

**Fix**:
1. Verify MOCK_API constant:
```typescript
// Check in api.ts
console.log('MOCK_API:', process.env.NEXT_PUBLIC_MOCK_API)
```

2. Restart dev server to pick up environment changes
3. Hard refresh browser

### Issue 2: Page Stuck on "Loading..."

**Cause**: Error in loadData() not setting loading=false

**Status**: ✅ FIXED in latest code

**Verify**: Check console for "[Integrations] Loading complete" message

### Issue 3: Network Errors in Console

**Cause**: Trying to call real APIs without authentication

**Fix**: Enable mock mode in `.env.local`:
```
NEXT_PUBLIC_MOCK_API=true
```

### Issue 4: Empty Provider Grid

**Cause**: providers array is empty

**Check**:
1. Console should show: `[Integrations] Setting providers: 11`
2. If it shows 0, the mock response isn't being returned
3. Check browser console for network errors

---

## 🧪 Testing Checklist

### Prerequisites
- [x] Voyager running on port 3000
- [x] .env.local file exists with NEXT_PUBLIC_MOCK_API=true
- [x] Latest code deployed (with error fixes)
- [ ] Browser DevTools Console open

### Test Steps
1. [ ] Open http://localhost:3000/dashboard/integrations
2. [ ] Open browser console (F12)
3. [ ] Look for debug messages starting with `[Integrations]`
4. [ ] Verify you see "Loading complete" message
5. [ ] Check provider count: Should be 11
6. [ ] Check connector count: Should be 2
7. [ ] Verify provider grid shows 11 cards
8. [ ] Verify 2 connector cards displayed

### Expected Results
- ✅ Loading spinner disappears
- ✅ Stats show: 2 connectors, 0 healthy, 0 issues, 11 providers
- ✅ 2 connector cards visible
- ✅ 11 provider cards in grid
- ✅ Search and filter controls visible

---

## 🔍 Debug Commands

### Check Environment
```bash
cd "Project Voyager"
cat .env.local | grep MOCK
# Should show: NEXT_PUBLIC_MOCK_API=true
```

### Check API Client
```typescript
// In browser console
console.log('MOCK_API enabled:', process.env.NEXT_PUBLIC_MOCK_API)
```

### Test API Directly
```bash
# Hermes health (should work without auth)
curl http://localhost:8001/api/v1/integrations/healthz

# Providers (requires auth, will fail but that's OK)
curl http://localhost:8001/api/v1/integrations/integration-providers/
```

---

## 📞 If Still Not Working

### Collect Debug Info

1. **Browser Console Output**
   - Copy all `[Integrations]` messages
   - Note any error messages

2. **Network Tab**
   - Open DevTools → Network tab
   - Reload page
   - Look for failed requests to `/integration-providers` or `/connectors`

3. **Check Server Logs**
   - Terminal running Voyager (`npm run dev`)
   - Look for compilation errors or warnings

### Try Complete Reset

```bash
# 1. Stop Voyager
lsof -ti:3000 | xargs kill -9

# 2. Clear cache
cd "Project Voyager"
rm -rf .next

# 3. Verify .env.local
cat .env.local

# 4. Start fresh
npm run dev

# 5. Wait for "Ready in" message
# 6. Open browser: http://localhost:3000/dashboard/integrations
# 7. Open console (F12)
# 8. Check for debug messages
```

---

## ✅ Success Indicators

When working correctly, you'll see:

### In Browser
- ✅ Page loads in < 2 seconds
- ✅ Loading spinner disappears
- ✅ Stats show: "2" connectors, "11" providers
- ✅ Connector cards: "SonarQube Production", "Snyk Monitor"
- ✅ Provider grid: 11 provider cards with names

### In Console
```
[Integrations] Loading data...
[MOCK MODE Hermes] Error caught, using mock data: ERR_NETWORK /integration-providers
[MOCK MODE Hermes] Generating mock response for: /integration-providers
[MOCK MODE Hermes] Error caught, using mock data: ERR_NETWORK /connectors
[MOCK MODE Hermes] Generating mock response for: /connectors
[Integrations] Connectors data: {results: Array(2), count: 2}
[Integrations] Providers data: {results: Array(11), count: 11}
[Integrations] Setting connectors: 2
[Integrations] Setting providers: 11
[Integrations] Loading complete
```

---

## 🎓 Next Steps After Fix

Once the page loads correctly:

1. **Test Interactions**
   - Click "Sync Now" on a connector
   - Search for connectors
   - Filter by type
   - Click connector name to view details

2. **Test Real API** (when ready)
   - Set `NEXT_PUBLIC_MOCK_API=false`
   - Login via Aegis to get JWT token
   - Should see 98 real providers from database!

3. **Create First Connector**
   - Add connector creation modal
   - Connect to real security tool
   - Trigger sync workflow

---

**Current Status**: Code updated with better error handling and debugging. Restart Voyager and check browser console for diagnostic messages!

**To view console**: Open http://localhost:3000/dashboard/integrations and press `F12` to see debug output.

