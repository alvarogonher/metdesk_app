from pathlib import Path
from unittest.mock import patch
import importlib.util,unittest

SCRIPT=Path.home()/'.claude/skills/metdesk-weather/scripts/prepare_temperature_alert.py'
spec=importlib.util.spec_from_file_location('temperature_alert_exposure_test',SCRIPT)
alert=importlib.util.module_from_spec(spec);spec.loader.exec_module(alert)

class TemperatureAlertExposureTests(unittest.TestCase):
    def test_same_unrounded_mean_delta_signed_once_per_tenor_and_qualified(self):
        data={'date':'2026-12-16','deliveryCycle':'06'}
        entries=[]
        for name,delta,covered,earlier in [('Bal-Wk',.25625,True,False),('Wk+1',-.1375,False,True),('WE',0.,False,False)]:
            entries.append({'tenor':name,'start':'2026-12-18','end':'2026-12-21','covered':covered,'earlier0z':earlier,
                'referenceDays':{'2026-12-15T00:00:00Z':4},'values':{'GB':{'level':7.,'delta':delta},'NWE':{'level':5.,'delta':delta}}})
        with patch.object(alert,'rows',return_value=entries):text=alert.message(data)
        self.assertIn(':up-arrow: *+64.1 kth/d*',text)
        self.assertIn(':down-red: *-34.4 kth/d*',text)
        self.assertIn('*0.0 kth/d*',text)
        self.assertIn('*Bal-Wk covered*, 18–21 Dec',text)
        self.assertIn('not a 6z update',text)
        self.assertNotIn('Exposure proxy:',text)
        self.assertNotIn('Overlapping tenors are not additive.',text)
        self.assertNotIn('1.03m therms',text)

if __name__=='__main__':unittest.main()
