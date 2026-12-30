from collections import OrderedDict
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import startup_refresh
from test_backend import fixture

class MemoryCacheTests(unittest.TestCase):
    def setUp(self):
        for name,value in [('_snapshots',OrderedDict()),('_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
    def test_storage_uses_no_files_and_returns_independent_data(self):
        with patch.object(Path,'mkdir',side_effect=AssertionError('No disk writes')),patch.object(Path,'open',side_effect=AssertionError('No disk access')):
            handle=backend.save_snapshot(fixture());data=backend.load_snapshot(handle)
            data['wind']['eceps']['t00'][0]=999
            self.assertEqual(backend.load_snapshot(handle)['wind']['eceps']['t00'][0],5)
            self.assertEqual(backend.snapshots(),[handle])
    def test_existing_files_are_not_discovered(self):
        with patch.object(Path,'glob',side_effect=AssertionError('No disk discovery')):self.assertEqual(backend.snapshots(),[])
        with self.assertRaises(ValueError):backend.load_snapshot('old-desktop-file.json')
    def test_cache_is_bounded_and_expired_handle_is_explicit(self):
        with patch.object(backend,'CACHE_LIMIT',2):
            a=backend.save_snapshot(fixture());b=backend.save_snapshot(fixture());c=backend.save_snapshot(fixture())
        self.assertEqual(backend.snapshots(),[c,b])
        with self.assertRaisesRegex(ValueError,'expired'):backend.load_snapshot(a)
    def test_failed_transaction_retains_previous_data(self):
        old=backend.save_snapshot(fixture())
        with self.assertRaises(RuntimeError):
            with backend.refresh_transaction():
                partial=backend.save_snapshot(fixture())
                self.assertEqual(backend.snapshots(),[old])
                raise RuntimeError('supplier unavailable')
        self.assertEqual(backend.snapshots(),[old])
        with self.assertRaises(ValueError):backend.load_snapshot(partial)
    def test_success_publishes_only_completed_pipeline(self):
        with backend.refresh_transaction():
            first=backend.save_snapshot(fixture());final=backend.save_snapshot(fixture())
            self.assertEqual(backend.snapshots(),[])
        self.assertEqual(backend.snapshots(),[final])
        with self.assertRaises(ValueError):backend.load_snapshot(first)
    def test_empty_app_offers_manual_refresh_without_disk_or_network(self):
        from streamlit.testing.v1 import AppTest
        with patch.object(startup_refresh,'collect',side_effect=AssertionError('No automatic fetch')),patch.object(Path,'glob',side_effect=AssertionError('No saved forecasts')):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.button(key='refresh_wind').label,'Refresh all models')
        self.assertEqual(app.button(key='refresh_ec_ens').label,'Refresh EC ENS only')
        self.assertTrue(any('No saved files or S3' in m.value for m in app.info))

if __name__=='__main__':unittest.main()
