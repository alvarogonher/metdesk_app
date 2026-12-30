import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from urllib.error import HTTPError
import metdesk_http
import request_cache

URL='https://api.metdesk.com/get/metdesk/powergen/v2/issues?model=eceps'
class WindTransportTests(unittest.TestCase):
    def setUp(self):
        store=request_cache.new_state()
        for p in (patch.object(request_cache,'state',return_value=store),patch.object(metdesk_http,'retry_pause')):
            p.start();self.addCleanup(p.stop)
    def test_diagnostics_survive_reloaded_exception_classes(self):
        error=type('ReloadedError',(RuntimeError,),{'endpoint':'/get/metdesk/powergen/v2/issues?private=hidden','code':500,'attempts':2})()
        text=metdesk_http.safe_error(error)
        self.assertIn('powergen/v2/issues',text);self.assertNotIn('private',text)
    def test_exact_transient_request_retried_once(self):
        reader=Mock(side_effect=[HTTPError(URL,500,'private body',{},None),'ok'])
        service=metdesk_http.install(SimpleNamespace(read_url=reader))
        self.assertEqual(service.read_url(URL,'private-auth'),'ok')
        self.assertEqual(reader.call_count,2);self.assertEqual(reader.call_args_list[0],reader.call_args_list[1])
    def test_persistent_and_auth_errors_safe_and_bounded(self):
        for code,count in [(500,2),(401,1),(403,1)]:
            reader=Mock(side_effect=HTTPError(URL,code,'private body',{},None))
            service=metdesk_http.install(SimpleNamespace(read_url=reader))
            with self.assertRaises(metdesk_http.MetDeskRequestError) as found:service.read_url(URL,'private-auth')
            self.assertEqual(reader.call_count,count)
            self.assertIn('powergen/v2/issues',str(found.exception));self.assertIn(str(code),str(found.exception))
            self.assertNotIn('private',str(found.exception));self.assertNotIn('model=',str(found.exception))
    def test_quota_stops_without_a_retry(self):
        reader=Mock(side_effect=HTTPError(URL,429,'private',{},None))
        service=metdesk_http.install(SimpleNamespace(read_url=reader))
        with self.assertRaises(request_cache.LocalBudgetExceeded):service.read_url(URL,'private-auth')
        self.assertEqual(reader.call_count,1)
        with self.assertRaises(request_cache.LocalBudgetExceeded):service.read_url(URL,'private-auth')
        self.assertEqual(reader.call_count,1)
    def test_cwg_not_double_retried_and_install_idempotent(self):
        reader=Mock(side_effect=HTTPError(URL,500,'private',{},None))
        service=metdesk_http.install(SimpleNamespace(read_url=reader));wrapped=service.read_url
        metdesk_http.install(service);self.assertIs(service.read_url,wrapped)
        with self.assertRaises(HTTPError):service.read_url('https://api.metdesk.com/get/metdesk/cwg/v2/issues','offline')
        self.assertEqual(reader.call_count,1)

if __name__=='__main__':unittest.main()
