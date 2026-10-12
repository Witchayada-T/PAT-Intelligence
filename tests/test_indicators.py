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
   refresh(c,failed);items=listing(c);self.assertEqual(items[0]['value'],73.12);self.assertEqual(items[0]['status'],'last_fetch_failed');self.assertIsNone(items[2]['value']);self.assertEqual(items[2]['status'],'connection_required');c.close()
