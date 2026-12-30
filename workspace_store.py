"""Persistent Databricks workspace folder for forecast cache checkpoints.

Databricks Apps containers have ephemeral local storage. The app service
principal credentials injected at runtime (DATABRICKS_HOST, DATABRICKS_CLIENT_ID,
DATABRICKS_CLIENT_SECRET) authenticate workspace file operations through the
Databricks SDK. Only the app's validated JSON/gzip checkpoints and request
budget file are synchronised; credentials and HTTP responses are never stored.
"""
from pathlib import Path
from threading import RLock
import os,re

MAX_BYTES=8*1024*1024
OWNED=re.compile(r'^(?:wind|solar|temperature)_\d{4}-\d{2}-\d{2}\.json\.gz$|^(?:request_budget|schedule_state)\.json$')
LOCK=RLock()
_CLIENT=None

def configured_path():
    return os.environ.get('METDESK_WORKSPACE_CACHE_DIR','').strip().rstrip('/')

def owned(name):
    return bool(OWNED.fullmatch(str(name)))

def _is_not_found(error):
    if getattr(error,'error_code',None)=='RESOURCE_DOES_NOT_EXIST':return True
    return type(error).__name__ in ('NotFound','ResourceDoesNotExist')

def _client():
    global _CLIENT
    with LOCK:
        if _CLIENT is None:
            from databricks.sdk import WorkspaceClient
            _CLIENT=WorkspaceClient()
        return _CLIENT

def _path(root,name):
    return root.rstrip('/')+'/'+name

def list_files(root):
    root=root.rstrip('/')
    client=_client()
    try:items=list(client.workspace.list(root))
    except Exception as error:
        if _is_not_found(error):return []
        raise
    result=[]
    for item in items:
        kind=getattr(item,'object_type',None)
        kind=getattr(kind,'value',kind)
        if kind!='FILE':continue
        path=getattr(item,'path','') or ''
        name=path.rsplit('/',1)[-1]
        if not name:continue
        result.append((name,getattr(item,'size',None),getattr(item,'modified_at',None)))
    return result

def download(root,name):
    stream=_client().workspace.download(_path(root,name))
    try:raw=stream.read(MAX_BYTES+1)
    finally:
        close=getattr(stream,'close',None)
        if close:
            try:close()
            except Exception:pass
    if len(raw)>MAX_BYTES:raise ValueError('Workspace cache file too large')
    return raw

def upload(root,name,raw):
    if len(raw)>MAX_BYTES:raise ValueError('Workspace cache file too large')
    from databricks.sdk.service.workspace import ImportFormat
    client=_client()
    with LOCK:
        client.workspace.upload(_path(root,name),raw,format=ImportFormat.RAW,overwrite=True)

def delete(root,name):
    client=_client()
    try:client.workspace.delete(_path(root,name))
    except Exception as error:
        if not _is_not_found(error):raise
