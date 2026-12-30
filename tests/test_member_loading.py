from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history
import member_loading
from test_history import historical_fixture


def sample(model='gfsens',cached=False):
    data=historical_fixture();issue=data['issues']['eceps']['t00']
    source=data['runHistory']['runs'][issue]['models'][model]
    source['countryRuns']={c:{'issue':issue,'values':[5.]*14} for c in backend.DISPLAY_COUNTRIES}
    if model=='eceps':data.pop('ensembleMembers',None)
    if cached:
        key='ensembleMembers' if model=='eceps' else 'gfsEnsembleMembers'
        data[key]={'runs':{},'historyRuns':{issue:{'issue':issue,
            'countryMembers':{c:{'1':[5.]*14} for c in backend.DISPLAY_COUNTRIES},'scopes':{}}}}
    return data,issue


class MemberLoadingTests(unittest.TestCase):
    def test_missing_members_load_automatically_once_and_saved_cache_skips_fetch(self):
        original,issue=sample();cached,_=sample(cached=True);attempts={}
        with patch.object(backend,'load_snapshot',side_effect=[original,cached]),patch.object(history,'collect_members',return_value=Path('loaded.json')) as fetch:
            path,messages=member_loading.ensure(Path('original.json'),issue,['gfsens'],attempts)
        self.assertEqual(path,Path('loaded.json'));self.assertFalse(messages)
        fetch.assert_called_once_with(Path('original.json'),[issue],model='gfsens')
        with patch.object(backend,'load_snapshot',return_value=cached),patch.object(history,'collect_members') as fetch:
            member_loading.ensure(path,issue,['gfsens'],attempts)
        fetch.assert_not_called()

    def test_failure_is_sanitized_and_deduplicated_until_toggle_retry(self):
        data,issue=sample('eceps');attempts={}
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(history,'collect_members',side_effect=RuntimeError('sensitive backend details')) as fetch:
            _,messages=member_loading.ensure(Path('x.json'),issue,['eceps'],attempts)
            member_loading.ensure(Path('x.json'),issue,['eceps'],attempts)
            self.assertEqual(fetch.call_count,1)
            self.assertNotIn('sensitive',str(messages))
            member_loading.clear_reenabled_attempts(attempts,['eceps'],[])
            member_loading.ensure(Path('x.json'),issue,['eceps'],attempts)
            self.assertEqual(fetch.call_count,2)

    def test_independent_models_do_not_fetch_the_disabled_ensemble(self):
        data,issue=sample('gfsens');cached,_=sample('gfsens',cached=True)
        with patch.object(backend,'load_snapshot',side_effect=[data,cached]),patch.object(history,'collect_members',return_value=Path('new.json')) as fetch:
            member_loading.ensure(Path('x.json'),issue,['gfsens'],{})
        self.assertEqual(fetch.call_args.kwargs['model'],'gfsens')

    def test_new_selected_issue_has_its_own_attempt_key(self):
        data,issue=sample('eceps');attempts={}
        other=data['issues']['eceps']['t06']
        data['runHistory']['runs'][other]['models']['eceps']['countryRuns']=deepcopy(data['runHistory']['runs'][issue]['models']['eceps']['countryRuns'])
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(history,'collect_members',side_effect=RuntimeError('unavailable')) as fetch:
            member_loading.ensure(Path('x.json'),issue,['eceps'],attempts)
            member_loading.ensure(Path('x.json'),other,['eceps'],attempts)
        self.assertEqual(fetch.call_count,2)


if __name__=='__main__':unittest.main()
