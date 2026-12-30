from types import SimpleNamespace
from unittest.mock import patch
import unittest
import workspace_store

class FakeNotFound(Exception):
    error_code='RESOURCE_DOES_NOT_EXIST'

class FakeWorkspace:
    def __init__(self):
        self.files={};self.dirs=set();self.deleted=[]
    def mkdirs(self,path):self.dirs.add(path)
    def upload(self,path,content,*,format=None,overwrite=False):
        if path in self.files and not overwrite:raise RuntimeError('exists')
        self.files[path]=bytes(content)
    def list(self,path):
        if path not in self.dirs and not any(name.startswith(path+'/') for name in self.files):raise FakeNotFound()
        return [SimpleNamespace(object_type='FILE',path=name,size=len(raw),modified_at=1234) for name,raw in self.files.items() if name.rsplit('/',1)[0]==path]
    def download(self,path):
        if path not in self.files:raise FakeNotFound()
        raw=self.files[path]
        class Stream:
            def read(self,n=-1):return raw[:n] if n>=0 else raw
            def close(self):pass
        return Stream()
    def delete(self,path):
        self.deleted.append(path);self.files.pop(path,None)

class WorkspaceStoreTests(unittest.TestCase):
    def setUp(self):
        self.fake=FakeWorkspace();self.client=SimpleNamespace(workspace=self.fake)
        p=patch.object(workspace_store,'_client',return_value=self.client);p.start();self.addCleanup(p.stop)

    def test_roundtrip_list_download_overwrite_and_delete(self):
        root='/Workspace/test/cache'
        workspace_store.upload(root,'wind_2026-12-16.json.gz',b'first')
        workspace_store.upload(root,'wind_2026-12-16.json.gz',b'second')
        self.assertEqual(workspace_store.list_files(root), [('wind_2026-12-16.json.gz',6,1234)])
        self.assertEqual(workspace_store.download(root,'wind_2026-12-16.json.gz'),b'second')
        workspace_store.delete(root,'wind_2026-12-16.json.gz')
        self.assertEqual(workspace_store.list_files(root),[])

    def test_missing_directory_lists_empty_and_owned_names_are_strict(self):
        self.assertEqual(workspace_store.list_files('/Workspace/test/missing'),[])
        for name in ('wind_2026-12-16.json.gz','solar_2026-12-16.json.gz','temperature_2026-12-16.json.gz','request_budget.json','schedule_state.json'):
            self.assertTrue(workspace_store.owned(name))
        for name in ('personal.json.gz','wind_2026-12-16.json.gz.tmp','temperature_2026-12-16.json','../wind_2026-12-16.json.gz'):
            self.assertFalse(workspace_store.owned(name))

    def test_oversized_file_rejected_before_upload(self):
        with self.assertRaises(ValueError):
            workspace_store.upload('/Workspace/test/cache','wind_2026-12-16.json.gz',b'x'*(workspace_store.MAX_BYTES+1))

if __name__=='__main__':unittest.main()
