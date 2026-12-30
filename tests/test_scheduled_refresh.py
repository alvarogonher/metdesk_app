from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock, RLock
from unittest.mock import patch
import json
import os
import unittest

import memory_store
import local_cache
import scheduled_refresh
import workspace_store


class ScheduledRefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.uploads = {}
        env = {
            'METDESK_LOCAL_CACHE': '1',
            'METDESK_LOCAL_CACHE_DIR': self.temp.name,
            'METDESK_WORKSPACE_CACHE_DIR': '/Workspace/test/cache',
            'METDESK_SCHEDULE_ENABLED': '1',
            'METDESK_SCHEDULE_TIME': '07:00',
            'METDESK_SCHEDULE_TZ': 'Europe/London',
            'METDESK_SCHEDULE_CATCHUP_MINUTES': '120',
        }
        patcher = patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.lock = RLock()
        self.workspace_upload = patch.object(
            workspace_store, 'upload', side_effect=lambda root, name, raw: self.uploads.__setitem__(name, bytes(raw)))
        self.workspace_upload.start()
        self.addCleanup(self.workspace_upload.stop)

    def fake_store(self, lock=None):
        return {'refresh_lock': lock or self.lock}

    def test_config_reads_schedule_and_falls_back_safely(self):
        cfg = scheduled_refresh.config()
        self.assertEqual((cfg['enabled'], cfg['time'], cfg['hour'], cfg['minute'], cfg['timezone'], cfg['catchupMinutes']),
                         (True, '07:00', 7, 0, 'Europe/London', 120))
        with patch.dict(os.environ, {'METDESK_SCHEDULE_TIME': 'bad', 'METDESK_SCHEDULE_TZ': 'Not/AZone',
                                     'METDESK_SCHEDULE_CATCHUP_MINUTES': 'nope'}):
            cfg = scheduled_refresh.config()
        self.assertEqual((cfg['time'], cfg['timezone'], cfg['catchupMinutes']), ('07:00', 'Europe/London', 120))
        with patch.dict(os.environ, {'METDESK_SCHEDULE_ENABLED': '0'}):
            self.assertFalse(scheduled_refresh.config()['enabled'])

    def test_due_date_uses_london_local_time_and_catchup_window(self):
        cfg = scheduled_refresh.config()
        before = datetime(2026, 12, 30, 6, 59, tzinfo=timezone.utc)
        on_time = datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc)
        last_catchup = datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc)
        too_late = datetime(2026, 12, 30, 9, 1, tzinfo=timezone.utc)
        self.assertIsNone(scheduled_refresh.due_date(before, cfg))
        self.assertEqual(scheduled_refresh.due_date(on_time, cfg), '2026-12-30')
        self.assertEqual(scheduled_refresh.due_date(last_catchup, cfg), '2026-12-30')
        self.assertIsNone(scheduled_refresh.due_date(too_late, cfg))
        self.assertIsNone(scheduled_refresh.due_date(on_time, {**cfg, 'enabled': False}))

    def test_due_date_tracks_british_summer_time(self):
        cfg = scheduled_refresh.config()
        # 2026-07-01 is BST (UTC+1), so 07:00 Europe/London is 06:00 UTC.
        self.assertIsNone(scheduled_refresh.due_date(datetime(2026, 7, 1, 5, 59, tzinfo=timezone.utc), cfg))
        self.assertEqual(scheduled_refresh.due_date(datetime(2026, 7, 1, 6, 0, tzinfo=timezone.utc), cfg), '2026-07-01')
        self.assertEqual(scheduled_refresh.due_date(datetime(2026, 7, 1, 7, 59, tzinfo=timezone.utc), cfg), '2026-07-01')
        self.assertIsNone(scheduled_refresh.due_date(datetime(2026, 7, 1, 8, 1, tzinfo=timezone.utc), cfg))

    def test_tick_runs_all_models_once_per_day_and_syncs_state(self):
        calls = []
        def runner(day):
            calls.append(day)
            return {'date': day.isoformat(), 'results': {
                'wind': {'ok': True, 'warnings': []},
                'solar': {'ok': True, 'warnings': ['one note']},
                'temperature': {'ok': True, 'warnings': []}}}
        morning = datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc)
        with patch.object(memory_store, 'get', return_value=self.fake_store()):
            self.assertEqual(scheduled_refresh.tick(morning, runner), 'ok')
            self.assertIsNone(scheduled_refresh.tick(datetime(2026, 12, 30, 7, 10, tzinfo=timezone.utc), runner))
        self.assertEqual(calls, [date(2026, 12, 30)])
        state = scheduled_refresh.load_state()
        self.assertEqual(state['lastAttemptDate'], '2026-12-30')
        self.assertEqual(state['lastSuccessDate'], '2026-12-30')
        self.assertEqual(state['lastStatus'], 'ok')
        self.assertEqual(state['lastResults']['solar'], {'ok': True, 'warnings': 1})
        self.assertEqual(state['lastReportDate'], '2026-12-30')
        self.assertIn('schedule_state.json', self.uploads)
        self.assertEqual(json.loads(self.uploads['schedule_state.json']), {**state, 'version': scheduled_refresh.VERSION})
        with patch.object(memory_store, 'get', return_value=self.fake_store()):
            self.assertEqual(scheduled_refresh.tick(datetime(2026, 12, 31, 7, 0, tzinfo=timezone.utc), runner), 'ok')
        self.assertEqual(calls, [date(2026, 12, 30), date(2026, 12, 31)])

    def test_tick_ignores_disabled_and_early_checks(self):
        calls = []
        def runner(day):
            calls.append(day); return {'results': {}}
        with patch.object(memory_store, 'get', return_value=self.fake_store()):
            self.assertIsNone(scheduled_refresh.tick(datetime(2026, 12, 30, 6, 0, tzinfo=timezone.utc), runner))
            with patch.dict(os.environ, {'METDESK_SCHEDULE_ENABLED': '0'}):
                self.assertIsNone(scheduled_refresh.tick(datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc), runner))
        self.assertEqual(calls, [])
        self.assertFalse((self.root / scheduled_refresh.STATE_NAME).exists())

    def test_tick_reports_partial_and_safe_failure_without_leaking_error_text(self):
        partial = lambda day: {'date': day.isoformat(), 'results': {
            'wind': {'ok': True}, 'solar': {'ok': False}, 'temperature': {'ok': False}}}
        with patch.object(memory_store, 'get', return_value=self.fake_store()):
            self.assertEqual(scheduled_refresh.tick(datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc), partial), 'partial')
        state = scheduled_refresh.load_state()
        self.assertEqual(state['lastStatus'], 'partial')
        self.assertEqual(state['lastSuccessDate'], '2026-12-30')

        (self.root / scheduled_refresh.STATE_NAME).unlink()
        def failing(day):
            raise RuntimeError('private token detail')
        with patch.object(memory_store, 'get', return_value=self.fake_store()):
            self.assertEqual(scheduled_refresh.tick(datetime(2026, 12, 31, 7, 0, tzinfo=timezone.utc), failing), 'failed')
        state = scheduled_refresh.load_state()
        self.assertEqual(state['lastStatus'], 'failed')
        self.assertEqual(state['lastErrorType'], 'RuntimeError')
        self.assertNotIn('private', (self.root / scheduled_refresh.STATE_NAME).read_text(encoding='utf-8'))
        self.assertNotIn('lastSuccessDate', state)

    def test_tick_skips_while_another_refresh_holds_the_lock(self):
        lock = Lock(); lock.acquire()
        calls = []
        try:
            with patch.object(memory_store, 'get', return_value=self.fake_store(lock)):
                self.assertEqual(scheduled_refresh.tick(datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc),
                                                       lambda day: calls.append(day)), 'busy')
        finally:
            lock.release()
        self.assertEqual(calls, [])
        self.assertFalse((self.root / scheduled_refresh.STATE_NAME).exists())

    def test_workspace_state_sync_failure_does_not_block_local_schedule(self):
        with patch.object(workspace_store, 'upload', side_effect=PermissionError('private path')):
            with patch.object(memory_store, 'get', return_value=self.fake_store()):
                self.assertEqual(scheduled_refresh.tick(datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc),
                                                       lambda day: {'results': {'wind': {'ok': True}}}), 'ok')
        self.assertEqual(scheduled_refresh.load_state()['lastStatus'], 'ok')

    def test_ensure_started_is_single_thread_and_disabled_is_noop(self):
        started = []
        class FakeThread:
            def __init__(self, target=None, name=None, daemon=None):
                self.target = target; self.name = name; self.daemon = daemon; self.alive = False
            def start(self): self.alive = True; started.append(self)
            def is_alive(self): return self.alive
        store = {'wind_lock': RLock()}
        with patch.object(memory_store, 'get', return_value=store), patch.object(scheduled_refresh, 'Thread', FakeThread):
            self.assertTrue(scheduled_refresh.ensure_started())
            self.assertFalse(scheduled_refresh.ensure_started())
            self.assertEqual(len(started), 1)
            self.assertEqual(started[0].name, 'metdesk-scheduled-refresh')
            self.assertTrue(started[0].daemon)
        with patch.dict(os.environ, {'METDESK_SCHEDULE_ENABLED': '0'}):
            with patch.object(memory_store, 'get', return_value={'wind_lock': RLock()}):
                self.assertFalse(scheduled_refresh.ensure_started())

    def test_manual_refresh_helper_yields_to_scheduled_refresh_and_runs_when_free(self):
        import comparison_app
        lock = Lock(); lock.acquire(); calls = []
        try:
            with patch.object(memory_store, 'get', return_value={'refresh_lock': lock}), \
                 patch.object(comparison_app.st, 'warning') as warning:
                self.assertIsNone(comparison_app.run_refresh(lambda: calls.append('ran') or 'ok'))
            warning.assert_called_once()
        finally:
            lock.release()
        self.assertEqual(calls, [])
        with patch.object(memory_store, 'get', return_value={'refresh_lock': RLock()}):
            self.assertEqual(comparison_app.run_refresh(lambda: 'ok'), 'ok')

    def test_production_launcher_starts_cache_and_scheduler_before_streamlit(self):
        app_yaml = (Path(__file__).resolve().parents[1] / 'app.yaml').read_text(encoding='utf-8')
        launcher = (Path(__file__).resolve().parents[1] / 'run_app.py').read_text(encoding='utf-8')
        self.assertIn('- run_app.py', app_yaml)
        self.assertIn('METDESK_SCHEDULE_TIME', app_yaml)
        self.assertIn('"07:00"', app_yaml)
        self.assertIn('METDESK_SCHEDULE_TZ', app_yaml)
        self.assertIn('Europe/London', app_yaml)
        self.assertLess(launcher.index('local_cache.bootstrap_once()'), launcher.index('streamlit.web'))
        self.assertLess(launcher.index('scheduled_refresh.ensure_started()'), launcher.index('streamlit.web'))


if __name__ == '__main__':
    unittest.main()
