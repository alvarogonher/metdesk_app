# Deploying the MetDesk weather app

The app runs as a **Databricks App** in the **OctoEnergy data services prod**
workspace (`https://octoenergy-data-services-prod.cloud.databricks.com`,
workspace id `2397163036229818`). Its source lives in GitHub
(`https://github.com/alvarogonher/metdesk_app`, branch `main`) and deploys from
Git; the MetDesk token lives in a Databricks secret scope, never in source
code.

## Deployment layout

- **App:** `alvaro-metdesk-weather`
- **URL:** https://alvaro-metdesk-weather-2397163036229818.aws.databricksapps.com
- **Workspace:** `https://octoenergy-data-services-prod.cloud.databricks.com` (default CLI profile `octoenergy-data-services-prod`)
- **Source repository:** `https://github.com/alvarogonher/metdesk_app` (branch `main`)
- **Secret scope:** `alvaro-metdesk-weather`
- **Secret key:** `metdesk-token`
- **App resource key:** `metdesk-token` (`READ` on the scope)
- **Persistent restart cache:** `/Workspace/Users/alvaro.gonzalez@octoenergy.com/metdesk_cache`
  (workspace folder synced by the app service principal with `CAN_MANAGE`; set
  via `METDESK_WORKSPACE_CACHE_DIR` in `app.yaml`)

## Files in the app source

- `app.py` — Streamlit UI script (also runnable directly with
  `streamlit run app.py` for local development).
- `run_app.py` — production launcher used by `app.yaml`. It restores the shared
  cache and starts the daily refresh scheduler before launching the Streamlit
  server, so the schedule does not depend on a browser session being open.
- `app.yaml` — Databricks Apps runtime config: starts `python run_app.py`
  on the runtime-provided port/address (`STREAMLIT_SERVER_PORT` and
  `STREAMLIT_SERVER_ADDRESS=0.0.0.0` are set automatically by Databricks Apps),
  maps the `metdesk-token` resource to `METDESK_TOKEN` with `valueFrom`, and
  disables Streamlit CORS/XSRF checks behind the Databricks Apps proxy.
- `scheduled_refresh.py` — daily all-model refresh thread. `app.yaml` enables
  it at `07:00 Europe/London`; the last attempt state is stored in
  `schedule_state.json` in the cache directory and workspace cache folder.
- `requirements.txt` — Python dependencies installed by Databricks Apps.
- `metdesk_engine/` — the subset of the MetDesk collector engine the app uses
  plus the capacity reference JSON. `backend.engine_directory()` prefers the
  bundled copy, then `METDESK_ENGINE_DIR`, then the old local `~/.claude/...`
  location.
- `data/`, local cache files, `.env` and `.streamlit/secrets.toml` — ignored by
  Git and never part of the deployed source.

## Credentials

`backend.auth_header()` resolves the MetDesk token in this order:

1. Environment variable `METDESK_TOKEN` (bare token or `jwt ...`). On the
   Databricks App this is injected from the `metdesk-token` secret resource.
2. Streamlit secret `METDESK_TOKEN` (`st.secrets`).
3. Windows DPAPI store (`~/.config/opencode/secrets/metdesk.dpapi`), local
   Windows fallback only.

The current MetDesk token expires on 2027-02-23. To rotate it, store the new
value in the secret scope (it is read from stdin, never passed on the command
line) and redeploy:

```powershell
... | databricks secrets put-secret alvaro-metdesk-weather metdesk-token
databricks apps deploy alvaro-metdesk-weather --git-branch main
```

## Update and redeploy from this laptop

Push to GitHub `main`, then deploy that branch in Databricks:

```powershell
git add -A
git commit -m "Describe change"
git push origin main
databricks apps deploy alvaro-metdesk-weather --git-branch main
```

The app uses the default CLI profile `octoenergy-data-services-prod`, whose
host is `https://octoenergy-data-services-prod.cloud.databricks.com`, and
pulls `https://github.com/alvarogonher/metdesk_app` branch `main` into a
deployment snapshot. Never commit `data/`, local caches, `.env` or
`.streamlit/secrets.toml`; credentials live only in the Databricks secret
scope.

To configure the app from scratch (already done once):

```powershell
databricks secrets create-scope alvaro-metdesk-weather
# store token via stdin into alvaro-metdesk-weather / metdesk-token
databricks apps create alvaro-metdesk-weather `
  --git-url https://github.com/alvarogonher/metdesk_app --git-provider gitHub `
  --git-branch main --description "MetDesk weather dashboard (Streamlit)"
```

Then attach the secret resource (`metdesk-token`, scope
`alvaro-metdesk-weather`, key `metdesk-token`, `READ`) and deploy with
`databricks apps deploy alvaro-metdesk-weather --git-branch main`. A full
replacement of the app config must include the resource list; otherwise the
resource is cleared.

## Using the app

Open the app from the Databricks workspace (Apps → `alvaro-metdesk-weather`)
or its `*.databricksapps.com` URL and sign in with your Databricks account.
Forecast checkpoints are written to the container's `/tmp/metdesk-cache` and
mirrored to the Databricks workspace folder
`/Workspace/Users/alvaro.gonzalez@octoenergy.com/metdesk_cache`, so a page
refresh, app restart or redeploy restores the last validated forecasts
automatically without contacting MetDesk. Restored forecasts keep their
original retrieval timestamps; use **Refresh EC ENS only** or **Refresh all
models** when you want newer data. The sidebar has no report-date selector:
the newest cached report date is shown automatically, and manual refresh uses
the current Europe/London report date. Default member loading covers the
report-day 0z and previous working-day 0z runs without auto-selecting them in
Advanced.

While the app is running, `scheduled_refresh.py` automatically runs the same
pipeline as **Refresh all models** once per local calendar day at
`07:00 Europe/London` (configured by `METDESK_SCHEDULE_ENABLED`,
`METDESK_SCHEDULE_TIME`, `METDESK_SCHEDULE_TZ` and optional
`METDESK_SCHEDULE_CATCHUP_MINUTES`, default 120). The completed snapshots are
published to the shared server cache for all users and mirrored to the
workspace cache folder. The schedule state is saved in `schedule_state.json`
so a restart does not repeat the same day's refresh; if the app restarts
shortly after 07:00, the catch-up window still runs the missed refresh.

No Linux system packages are needed; `tzdata` is already in `requirements.txt`.
Databricks Apps runs Python 3.11 with up to 2 vCPU / 6 GB by default, which
fits this app.

## Running locally

```powershell
..\.venv\Scripts\python.exe -m streamlit run app.py
```

or `./start.ps1` (which binds `127.0.0.1:8501` explicitly; `config.toml` no
longer pins a loopback address so cloud hosts can bind their own interface).
For local runs without `METDESK_TOKEN`, rely on the Windows DPAPI fallback
(or keep `.streamlit/secrets.toml` locally; it is ignored by Git).
