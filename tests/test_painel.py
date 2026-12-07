import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import assemble
class TestPainel(unittest.TestCase):
 def test_painel(self):
  d=assemble(); r={(x['id'],x['field'],x['period']):x for x in d['records']}
  self.assertGreaterEqual(r['angelo-vanhoni','projects','2025']['value'],6)
  for k,v in [('information',21),('city',56),('other',4)]: self.assertEqual(r['angelo-vanhoni',k,'2025']['value'],v)
  self.assertEqual(r['bruno-secco','city','2025']['value'],9177)
  self.assertEqual(r['eder-borges','other','2025']['value'],1256)
  self.assertGreaterEqual(r['angelo-vanhoni','projects','2026-JAN-NOV']['value'],6)
  self.assertEqual(r['angelo-vanhoni','projects','2026-S1']['value'],3)
  self.assertNotIn(('angelo-vanhoni','salary','2025'),r)
