from datetime import date
from threading import RLock
from unittest.mock import patch
from urllib.error import HTTPError
import unittest
import bmrs

def payload(metric='surplus',values=(0,-1000,12345)):
    return {'metadata':{'datasets':[bmrs.SOURCES[metric]['dataset']]},'data':[
        {'forecastDate':'2026-12-'+str(17+i),'publishTime':'2026-12-15T12:13:00Z',metric:value} for i,value in enumerate(values)]}

class BmrsTests(unittest.TestCase):
    def setUp(self):
        self.store={'lock':RLock(),'series':{},'errors':{}}
        p=patch.object(bmrs,'state',return_value=self.store);p.start();self.addCleanup(p.stop)
    def test_native_daily_values_zero_negative_and_dates_preserved(self):
        result=bmrs.parse(payload(),'surplus')
        self.assertEqual(result['rows']['2026-12-17']['mw'],0)
        self.assertEqual(result['rows']['2026-12-18']['mw'],-1000)
        self.assertNotIn('2026-12-16',result['rows'])
    def test_latest_publication_selected_without_averaging(self):
        data=payload();data['data'].append({'forecastDate':'2026-12-17','publishTime':'2026-12-15T13:00:00Z','surplus':3000})
        self.assertEqual(bmrs.parse(data,'surplus')['rows']['2026-12-17']['mw'],3000)
        data['data'].append({'forecastDate':'2026-12-17','publishTime':'2026-12-15T13:00:00Z','surplus':4000})
        with self.assertRaises(ValueError):bmrs.parse(data,'surplus')
    def test_invalid_dataset_or_number_is_not_accepted(self):
        with self.assertRaises(ValueError):bmrs.parse(payload(),'margin')
        for value in (float('nan'),True,'1000'):
            with self.assertRaises(ValueError):bmrs.parse(payload(values=(value,)),'surplus')
    def test_independent_refresh_preserves_other_series_on_failure(self):
        old=bmrs.parse(payload('margin'),'margin');old['retrievedAt']='2026-12-15T11:00:00Z'
        self.store['series']['margin']=old
        new=bmrs.parse(payload(),'surplus');new['retrievedAt']='2026-12-15T13:15:00Z'
        with patch.object(bmrs,'fetch',side_effect=[new,HTTPError('public',500,'error',{},None)]) as fetch:
            result=bmrs.refresh()
        self.assertEqual([c.args[0] for c in fetch.call_args_list],['surplus','margin'])
        self.assertEqual(result['series']['margin'],old);self.assertEqual(result['errors'],{'margin':'HTTP 500'})
        self.assertEqual(bmrs.retrieved_at(),'2026-12-15T13:15:00Z')
    def test_chart_gw_conversion_missing_values_and_separate_publications(self):
        a=bmrs.parse(payload('surplus',values=(0,None,12345)),'surplus');a['retrievedAt']='2026-12-15T13:15:00Z'
        b=bmrs.parse(payload('margin',values=(1000,2000,3000)),'margin');b['retrievedAt']='2026-12-15T13:16:00Z'
        card=bmrs.make_card(date(2026,12,15),{'series':{'surplus':a,'margin':b},'errors':{}})
        self.assertEqual(card['figure']['data'][0]['y'],[0.,None,12.345])
        self.assertFalse(card['figure']['data'][0]['connectgaps'])
        self.assertIn('Published:',card['figure']['data'][0]['hovertemplate'])
        self.assertEqual(card['unit'],'GW');self.assertNotIn('xaxis2',card['figure']['layout'])
        self.assertEqual(card['notes'],[]) # informational caption is not a warning
    def test_snapshot_and_placeholder_do_not_fetch(self):
        with patch.object(bmrs,'fetch',side_effect=AssertionError('Explicit load only')):
            self.assertEqual(bmrs.snapshot()['series'],{})
            card=bmrs.make_card(date(2026,12,15))
        self.assertEqual(card['metric'],'bmrs');self.assertFalse(card['figure']['data'])

if __name__=='__main__':unittest.main()
