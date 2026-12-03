# CASTGUARD Deployment Guide — Render (FastAPI) + Vercel (Frontend & API Proxy)

> **Governance Reminder:** Deployment of CASTGUARD requires explicit project-owner authorization. While `C4` and `C5` gates remain `OPEN`, live scoring remains **fail-closed (`ABSTAIN`, `p_bust: null`)** on synthetic replay data only, with no live NWP ingestion or IMD restricted data.

## Architecture

1. **Backend (`castguard-api` on Render):** Runs `backend.app.main:app` in Docker (`Dockerfile`, `render.yaml`) with `CASTGUARD_AUTH_ENABLED=true` and `CASTGUARD_ENVIRONMENT=production`.
2. **Frontend & Server-Side Proxy (`frontend/` on Vercel):**
   - `frontend/` builds the static Vite UI (`npm run build` → `dist/`).
   - `frontend/vercel.json` rewrites `/api/(.*)` to the serverless function `frontend/api/proxy.mjs`.
   - `frontend/api/proxy.mjs` injects `Authorization: Bearer <CASTGUARD_API_KEY>` **server-side** using Vercel environment variables so **no API key is ever bundled into browser JavaScript**.

---

## Step 1: Generate API Keys & SHA-256 Digests

Generate strong random keys and compute their SHA-256 digests locally (never commit raw keys):

```powershell
python -c "import hashlib, json, secrets; k_read=secrets.token_urlsafe(32); k_score=secrets.token_urlsafe(32); h=lambda s: hashlib.sha256(s.encode()).hexdigest(); print('READER_KEY (optional):', k_read); print('SCORER_KEY (for Vercel CASTGUARD_API_KEY):', k_score); print('CASTGUARD_API_KEY_HASHES (for Render):', json.dumps({h(k_read):'reader', h(k_score):'scorer'}))"
```

---

## Step 2: Deploy FastAPI Backend on Render

1. Create a new **Blueprint** or **Web Service** in Render pointing to this repository (`render.yaml` / `Dockerfile`).
2. Set the two `sync: false` environment variables in Render:
   - `CASTGUARD_API_KEY_HASHES`: the JSON `{"<sha256>": "reader", "<sha256>": "scorer"}` generated in Step 1.
   - `CASTGUARD_CORS_ORIGINS`: JSON array of your Vercel origin(s), e.g.:
     `["https://frontend-kcf6th06x-aaam.vercel.app"]`
3. Deploy and note the Render service URL (e.g. `https://castguard-api.onrender.com`).
4. Verify backend health:
   ```bash
   curl -s https://castguard-api.onrender.com/api/v1/health
   ```
   Verify protected endpoints reject unauthenticated requests (`401`):
   ```bash
   curl -i https://castguard-api.onrender.com/api/v1/cases
   ```

---

## Step 3: Configure & Deploy Frontend + Proxy on Vercel

1. In the Vercel project settings (`aaam/frontend`, Root Directory `frontend`), add **server-side** environment variables (**do NOT prefix with `VITE_`**):
   - `CASTGUARD_BACKEND_URL`: `https://castguard-api.onrender.com` (no trailing slash)
   - `CASTGUARD_API_KEY`: the raw `SCORER_KEY` (or `READER_KEY` for read-only demo) generated in Step 1.
2. Deploy from the repository root:
   ```bash
   vercel --yes --prod
   ```
   *(Or `vercel --yes` for a preview deployment.)*

---

## Step 4: Verify End-to-End Connection & Security

1. **Verify no API key leaked in the frontend bundle:**
   ```powershell
   npm --prefix frontend run build
   Select-String -Path frontend/dist/assets/*.js -Pattern "CASTGUARD_API_KEY|Bearer"
   ```
   *(Must return zero matches for any secret.)*
2. **Verify proxy health and cases through Vercel:**
   ```bash
   curl -s https://<your-vercel-domain>/api/v1/health
   curl -s https://<your-vercel-domain>/api/v1/cases
   ```
3. **Verify proxy scoring (`ABSTAIN`, `p_bust: null`):**
   ```bash
   curl -s -X POST https://<your-vercel-domain>/api/v1/reliability/score \
     -H "Content-Type: application/json" \
     -d '{"case_id":"CASE-TEESTA-DEMO-001"}'
   ```
4. **Verify proxy rejects disallowed paths (`404`):**
   ```bash
   curl -i https://<your-vercel-domain>/api/v1/../../etc/passwd
   ```
