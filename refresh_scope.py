"""Explicit download scope, independent of chart selections and thread-safe."""
from contextlib import contextmanager
from contextvars import ContextVar

# Streamlit can reload adapters while another session is refreshing. Preserve
# identity so active tokens and EC-only scope survive that reload.
if '_MODELS' not in globals():
    _MODELS=ContextVar('weather_download_models',default=None)

def includes(model):
    selected=_MODELS.get()
    return selected is None or model in selected

@contextmanager
def selected(models=None):
    if models is not None and tuple(models)!=('eceps',):
        raise ValueError('Supported download scopes: all models or EC ENS only')
    variable=_MODELS
    token=variable.set(None if models is None else ('eceps',))
    try:yield
    finally:variable.reset(token)
