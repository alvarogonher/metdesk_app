import importlib
import comparison_app

# Upgrade the summary function without discarding either server-owned cache
# handle; reloading this adapter never collects weather or resets quota state.
import temperature
if getattr(temperature,'SUMMARY_EXPOSURE_VERSION',0)!=2:
    cached_temperatures,temperature_lock=temperature.CACHE,temperature.LOCK
    importlib.reload(temperature)
    temperature.CACHE,temperature.LOCK=cached_temperatures,temperature_lock
    importlib.reload(importlib.import_module('summary_copy'))

# One-time upgrade of the running server's download adapters, without clearing
# the server-owned RAM store or resetting the MetDesk safety counters. Do not
# reload backend, temperature or memory_store: they own the shared caches.
if (not all(getattr(comparison_app,flag,False) for flag in ('SCOPED_REFRESH_UI','LOCAL_RESTART_CACHE_UI','SEPARATE_FUELS_UI','WEATHER_ONLY_OVERVIEW'))
        or getattr(comparison_app,'QUANTILE_RISK_UI',0)!=10
        or getattr(comparison_app,'LAYOUT_POLISH_UI',0)!=2):
    for name in ('refresh_scope','request_cache','history','country_view','solar','startup_refresh','weather_refresh','weather_controls','member_matrix','overview_view','ensemble_risk','ensemble_risk_view','temperature_view','comparison_app'):
        importlib.reload(importlib.import_module(name))

import local_cache
local_cache.bootstrap_once()
import scheduled_refresh
scheduled_refresh.ensure_started()
comparison_app.run()
