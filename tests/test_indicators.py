import tempfile,unittest
from pathlib import Path
from collector.__main__ import db
from collector.indicators import parse_csv,refresh,listing
class IndicatorTests(unittest.TestCase):
 def test_missing_values_and_units(self):
  result=parse_csv(b'observation_date,DCOILWTICO\n2025-01-01,.\n2025-01-02,73.12\n','DCOILWTICO');self.assertEqual(result,[('2025-01-02',73.12)])
  with self.assertRaises(ValueError):parse_csv(b'observation_date,DCOILWTICO\n2025-01-01,NaN\n','DCOILWTICO')
 def test_failure_preserves_last_value_and_freight_unavailable(self):
  with tempfile.TemporaryDirectory() as temp:
   c=db(str(Path(temp)/'data.db'))
   def transport(url):
    series='DCOILBRENTEU' if 'DCOILBRENTEU' in url else 'DCOILWTICO'
    return f'observation_date,{series}\n2025-01-02,73.12\n'.encode()
   self.assertTrue(all(r['status']=='success' for r in refresh(c,transport)))
   def failed(url):raise OSError('Outage')
   refresh(c,failed);items=listing(c);brent=next(i for i in items if i['id']=='brent');freight=next(i for i in items if i['id']=='wci');self.assertEqual(brent['value'],73.12);self.assertEqual(brent['status'],'last_fetch_failed');self.assertIsNone(freight['value']);self.assertEqual(freight['status'],'connection_required');c.close()
