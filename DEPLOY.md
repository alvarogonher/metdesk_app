# Deploying the MetDesk weather app

GitHub stores and versions the code, but it does not run a Streamlit Python
server (GitHub Pages only serves static files). The usual way to run this app
from a GitHub repository without a local server is **Streamlit Community
Cloud**, which deploys directly from the repository.

## What is in this repository

- `app.py` — Streamlit entry point (`streamlit run app.py` from this folder).
- `requirements.txt` — Python dependencies installed by the host.
- `metdesk_engine/` — the subset of the MetDesk collector engine the app uses
  (`run_weather.py`, `compact_weather.py`, `latest_models.py`, `wind_charts.py`,
  `wind_reference.py`, `capacity_weights.py`, `gfs_crosscheck.py`,
  `ppa_report.py`, `ppa_context.py`, `credentials.py`) plus the capacity
  reference JSON. `backend.engine_directory()` prefers the bundled copy, then
  `METDESK_ENGINE_DIR`, then the old local `~/.claude/...` location.
- `data/`, local cache files and `.env` — ignored by Git (runtime checkpoints,
  not required for deployment).

## Credentials

`backend.auth_header()` resolves the MetDesk token in this order:

1. Environment variable `METDESK_TOKEN` (bare token or `jwt ...`).
2. Streamlit secret `METDESK_TOKEN` (`st.secrets`, set in the Streamlit Cloud
   app's **Settings → Secrets** or in a local `.streamlit/secrets.toml`).
3. Windows DPAPI store (`~/.config/opencode/secrets/metdesk.dpapi`), which is
   only available on the original Windows machine and is not used on Linux.

Example Streamlit Cloud secret:

```toml
METDESK_TOKEN = "eyJ..."
```

Do not commit a live token to a public repository if it can be avoided: anyone
who can read the repository can use the MetDesk API quota. Use a private
repository and/or the Streamlit Cloud secrets box instead. If the token is
committed to a public repo, rotate it at MetDesk when it expires or is abused;
the current token expires on 2027-02-23.

## Deploy on Streamlit Community Cloud

1. Push this folder to GitHub (repository `alvarogonher/<repo>`, branch `main`).
2. Go to <https://share.streamlit.io>, sign in with GitHub and choose
   **Create app → Deploy a public app from GitHub** (or pick the private repo
   if your plan supports it).
3. Fill in:
   - Repository: `alvarogonher/<repo>`
   - Branch: `main`
   - Main file path: `app.py`
4. Open **Advanced settings → Secrets** and paste `METDESK_TOKEN = "..."`, or
   keep a committed `.streamlit/secrets.toml` if you chose to upload it.
5. Click **Deploy**. The first load starts with an empty in-memory cache
   because forecast data are never stored in Git: choose the report date in the
   sidebar and click **Refresh EC ENS only** or **Refresh all models**.
6. Streamlit Cloud sleeps/restarts apps and loses RAM data on redeploy; click
   Refresh again after a restart. Local cache checkpoints are disabled by
   default on the cloud (`METDESK_LOCAL_CACHE` is unset and there is no
   `settings.json`).

No Linux system packages (`packages.txt`) are needed; `tzdata` is already in
`requirements.txt`.

## Running locally

```powershell
..\.venv\Scripts\python.exe -m streamlit run app.py
```

or `./start.ps1` (which binds `127.0.0.1:8501` explicitly; `config.toml` no
longer pins a loopback address so cloud hosts can bind their own interface).
