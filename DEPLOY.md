# Deploying the MetDesk weather app

GitHub stores and versions the code, but it does not run a Streamlit Python
server (GitHub Pages only serves static files). The app can run either as a
**Databricks App** inside the OctoEnergy workspace (token kept in a Databricks
secret scope, nothing secret in GitHub) or on **Streamlit Community Cloud**.

## What is in this repository

- `app.py` — Streamlit entry point (`streamlit run app.py` from this folder).
- `app.yaml` — Databricks Apps runtime config: starts `streamlit run app.py`
  on the runtime-provided port/address (`STREAMLIT_SERVER_PORT` and
  `STREAMLIT_SERVER_ADDRESS=0.0.0.0` are set automatically by Databricks Apps),
  injects `METDESK_TOKEN` from the Databricks app resource `metdesk-token`,
  and disables Streamlit CORS/XSRF checks for the Databricks Apps reverse
  proxy.
- `requirements.txt` — Python dependencies installed by the host.
- `metdesk_engine/` — the subset of the MetDesk collector engine the app uses
  plus the capacity reference JSON. `backend.engine_directory()` prefers the
  bundled copy, then `METDESK_ENGINE_DIR`, then the old local `~/.claude/...`
  location.
- `data/`, local cache files, `.env` and `.streamlit/secrets.toml` — ignored by
  Git and never part of the deployed source.

## Credentials

`backend.auth_header()` resolves the MetDesk token in this order:

1. Environment variable `METDESK_TOKEN` (bare token or `jwt ...`).
2. Streamlit secret `METDESK_TOKEN` (`st.secrets`).
3. Windows DPAPI store (`~/.config/opencode/secrets/metdesk.dpapi`), local
   Windows fallback only.

### Databricks secret (used by the Databricks App)

- Secret scope: `alvaro-metdesk-weather`
- Secret key: `metdesk-token`
- App resource key: `metdesk-token` with `READ` permission on the scope
- App name: `alvaro-metdesk-weather`

`app.yaml` maps the resource to `METDESK_TOKEN` with `valueFrom`, so the token
never appears in this repository. The current MetDesk token expires on
2027-02-23; update it later with:

```powershell
# reads the token from stdin; never pass it on the command line
... | databricks secrets put-secret alvaro-metdesk-weather metdesk-token
databricks apps deploy alvaro-metdesk-weather --git-branch main
```

### Streamlit Community Cloud (alternative)

If deploying on Streamlit Community Cloud instead, paste this into the app's
**Settings → Secrets** box (never commit it):

```toml
METDESK_TOKEN = "eyJ..."
```

Do not commit a live token to a public repository: anyone who can read the
repository can use the MetDesk API quota. Use a private repository and/or the
host's secret settings instead.

## Deploy as a Databricks App

1. The app source lives in GitHub `alvarogonher/mettest` (branch `main`) and
   includes `app.yaml` and `requirements.txt`.
2. Create/configure the app (once):

   ```powershell
   databricks apps create alvaro-metdesk-weather `
     --git-url https://github.com/alvarogonher/mettest --git-provider gitHub `
     --git-branch main --description "MetDesk weather dashboard (Streamlit)"
   ```

3. Attach the secret resource (once, after the app exists):

   ```powershell
   databricks apps create-update alvaro-metdesk-weather resources --json @resources.json
   ```

   where `resources.json` is:

   ```json
   {
     "update_mask": "resources",
     "app": {
       "resources": [
         {
           "name": "metdesk-token",
           "secret": {
             "scope": "alvaro-metdesk-weather",
             "key": "metdesk-token",
             "permission": "READ"
           }
         }
       ]
     }
   }
   ```

4. Deploy the latest `main` commit:

   ```powershell
   databricks apps deploy alvaro-metdesk-weather --git-branch main
   ```

5. Open the app from the Databricks workspace (Apps → `alvaro-metdesk-weather`)
   or its `*.databricksapps.com` URL. The first load starts with an empty
   in-memory cache because forecast data are never stored in Git: choose the
   report date in the sidebar and click **Refresh EC ENS only** or **Refresh all
   models**. Databricks Apps restarts/redeploys clear RAM data; click Refresh
   again after a restart. Local cache checkpoints are disabled by default on
   the cloud.

No Linux system packages are needed; `tzdata` is already in `requirements.txt`.
Databricks Apps runs Python 3.11 with up to 2 vCPU / 6 GB by default, which
fits this app.

## Deploy on Streamlit Community Cloud (alternative)

1. Push this folder to GitHub (repository `alvarogonher/mettest`, branch `main`).
2. Go to <https://share.streamlit.io>, sign in with GitHub, **Create app**.
3. Repository `alvarogonher/mettest`, branch `main`, main file `app.py`.
4. Add `METDESK_TOKEN` in **Advanced settings → Secrets**.
5. Deploy and click **Refresh EC ENS only** / **Refresh all models**.

## Running locally

```powershell
..\.venv\Scripts\python.exe -m streamlit run app.py
```

or `./start.ps1` (which binds `127.0.0.1:8501` explicitly; `config.toml` no
longer pins a loopback address so cloud hosts can bind their own interface).
For local runs without `METDESK_TOKEN`, keep `.streamlit/secrets.toml` locally
(it is ignored by Git) or rely on the Windows DPAPI fallback.
