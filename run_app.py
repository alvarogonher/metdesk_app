"""Start the shared cache and daily scheduler before Streamlit serves requests.

Streamlit executes app.py only after a browser session connects. Databricks Apps
can therefore be healthy with an empty session for hours. Bootstrapping and
starting the scheduler in this launcher guarantees the 07:00 Europe/London
all-model refresh also runs when nobody has the page open.
"""
import sys

import local_cache
import scheduled_refresh


def main():
    # memory_store uses st.cache_resource(scope='global'), so the cache and the
    # scheduler thread are the same objects later used by the Streamlit script.
    local_cache.bootstrap_once()
    scheduled_refresh.ensure_started()
    from streamlit.web import cli as stcli
    sys.argv = ['streamlit', 'run', 'app.py']
    return stcli.main()


if __name__ == '__main__':
    sys.exit(main())
