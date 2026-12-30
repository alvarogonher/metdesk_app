"""One server-owned RAM resource shared by weather views and script reruns."""
from collections import OrderedDict
from threading import RLock
import streamlit as st

@st.cache_resource(show_spinner=False)
def get():
    # No disk cache, credentials, forecast serialization or external storage.
    # Resource survives UI module reloads; a server restart clears it.
    return {'wind':OrderedDict(),'published':[],'temperature':OrderedDict(),
            'wind_lock':RLock(),'refresh_lock':RLock(),'temperature_lock':RLock()}
