# Deploying the MetDesk weather app

The app runs as a **Databricks App** in the **OEUK** workspace
(`https://octoenergy-oeuk.cloud.databricks.com`, workspace id
`337210421809158`). Its source lives in a workspace folder — no GitHub
repository is required — and the MetDesk token lives in a Databricks secret
scope, never in source code.

## Deployment layout

- **App:** `alvaro-metdesk-weather`
- **URL:** https://alvaro-metdesk-weather-337210421809158.aws.databricksapps.com
- **Workspace:** `https://octoenergy-oeuk.cloud.databricks.com` (CLI profile `oeuk`)
- **Workspace source folder:** `/Workspace/Users/alvaro.gonzalez@octoenergy.com/mettest`
- **Secret scope:** `alvaro-metdesk-weather` (OEUK workspace)
- **Secret key:** `metdesk-token`
- **App resource key:** `metdesk-token` (`READ` on the scope)

## Files in the app source

- `app.py` — Streamlit entry point (`streamlit run app.py` from this folder).
- `app.yaml` — Databricks Apps runtime config: starts `streamlit run app.py`
  on the runtime-provided port/address (`STREAMLIT_SERVER_PORT` and
  `STREAMLIT_SERVER_ADDRESS=0.0.0.0` are set automatically by Databricks Apps),
  maps the `metdesk-token` resource to `METDESK_TOKEN` with `valueFrom`, and
  disables Streamlit CORS/XSRF checks behind the Databricks Apps proxy.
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
... | databricks secrets put-secret alvaro-metdesk-weather metdesk-token --profile oeuk
databricks apps deploy alvaro-metdesk-weather --profile oeuk
```

## Update and redeploy from this laptop

The Databricks workspace folder in OEUK is the deployment source. From this
folder:

```powershell
# Upload the app source (tracked files only if using a clean export)
databricks sync --full . /Workspace/Users/alvaro.gonzalez@octoenergy.com/mettest --profile oeuk

# Build a snapshot and switch traffic
databricks apps deploy alvaro-metdesk-weather --profile oeuk
```

`databricks apps deploy alvaro-metdesk-weather --profile oeuk` uses the app's
configured `default_source_code_path` (`/Workspace/Users/alvaro.gonzalez@octoenergy.com/mettest`).
A full sync from this folder respects `.gitignore`, so `data/` and local
secret/cache files are not uploaded; use a `git archive` export if you want to
guarantee only tracked files are uploaded.

`--profile oeuk` is required because the CLI's default profile still points at
the `octoenergy-data-services-prod` workspace.

To configure the app from scratch (already done once):

```powershell
databricks secrets create-scope alvaro-metdesk-weather --profile oeuk
# store token via stdin into alvaro-metdesk-weather / metdesk-token
databricks apps create alvaro-metdesk-weather --profile oeuk `
  --description "MetDesk weather dashboard (Streamlit)"
databricks sync --full . /Workspace/Users/alvaro.gonzalez@octoenergy.com/mettest --profile oeuk
```

Then attach the secret resource (`metdesk-token`, scope
`alvaro-metdesk-weather`, key `metdesk-token`, `READ`) and set the app's
`source_code_path` to `/Workspace/Users/alvaro.gonzalez@octoenergy.com/mettest`
before deploying. A full replacement of the app config must include the
resource list; otherwise the resource is cleared.

## Using the app

Open the app from the Databricks workspace (Apps → `alvaro-metdesk-weather`)
or its `*.databricksapps.com` URL and sign in with your Databricks account.
The first load starts with an empty in-memory cache because forecast data are
never stored in the source folder: choose the report date in the sidebar and
click **Refresh EC ENS only** or **Refresh all models**. Databricks Apps
restarts/redeploys clear RAM data; click Refresh again after a restart. Local
cache checkpoints are disabled by default on the cloud.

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
