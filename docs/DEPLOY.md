# Deploying VendoX

VendoX has two ways to run publicly. Use Render for a permanent URL; use the
local launcher + tunnel as a fallback or for quick demos from your own machine.

## 1. Render (permanent HTTPS URL)

The repo already has everything Render needs: `render.yaml` (Blueprint),
`Dockerfile`, and `backend/requirements.txt`.

**One-time setup:**

1. Push this repo to GitHub (see below if it isn't there yet).
2. Go to <https://dashboard.render.com> and sign in (or create a free account).
3. Click **New +** → **Blueprint**, then select this GitHub repo.
   Render reads `render.yaml` automatically and proposes one web service
   named `vendox`.
4. It will prompt for `ANTHROPIC_API_KEY` — paste one if you have it, or leave
   it blank; the app falls back to a heuristic scenario parser without it.
5. Click **Apply**. First deploy takes a few minutes (installs OR-Tools).

`JWT_SECRET` is generated and stored by Render automatically
(`generateValue: true` in `render.yaml`), so sessions survive restarts and the
secret is never in source control.

**Every subsequent push to the connected branch redeploys automatically.**

Data note: VendoX uses seeded in-memory demo data by design (see
`app/repositories/provider.py`). On Render's free tier the instance sleeps
after 15 minutes idle and reseeds on the next request — expected for a demo,
not a bug. If persistent data is ever needed, wire a Postgres/Supabase-backed
repository behind the same provider seam.

### Pushing to GitHub for the first time

```bash
# create an empty repo at https://github.com/new first, then:
git remote add origin https://github.com/<you>/<repo>.git
git branch -M main
git push -u origin main
```

## 2. Local launcher + tunnel (fallback / offline dev)

`launch_desktop_app.bat` starts the backend, starts the `localhost.run` tunnel
supervisor (`tunnel_service.py`), and opens VendoX in an app-style window. The
public URL changes each time the tunnel reconnects and is written to
`LIVE_URL.txt`. It depends on this machine staying on — use it for local
development or as a backup when Render is unavailable, not as the primary
deployment.
