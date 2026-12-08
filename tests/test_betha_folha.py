import sys,json,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from betha_folha import validate_rows,fetch,Invalid,FIELDS,cents
class Betha(unittest.TestCase):
 def setUp(self):self.f=json.loads((ROOT/'tests/fixtures/betha-novembro-parcial.json').read_text())
 def test_real_partial(self):
  p=self.f['page']; self.assertEqual(p['totalHits'],36);self.assertEqual(len(p['hits']),20)
  with self.assertRaises(Invalid):validate_rows(p['hits'],p['totalHits'],self.f['totals'])
 def test_real_totals(self):
  t={v['campo']:v.get('valor') for v in self.f['totals']};self.assertEqual(cents(t[FIELDS[0]]),76718444);self.assertEqual(cents(t[FIELDS[1]]),56166148)
 def test_pagination(self):
  h=copy.deepcopy(self.f['page']['hits']);t=[{'campo':f,'totalizar':'SOMA','valor':sum(cents(x['sourceAsMap'][f]) for x in h)/100} for f in FIELDS]
  def get(path,body,params=None):
   self.assertEqual(body,{'competencia':['11/2026']});return t if path.endswith('totalizadores') else {'totalHits':len(h),'hits':h[params['offset']:params['offset']+10]}
  rows,_=fetch(360083,'11/2026',get);self.assertEqual(len(rows),20)
 def test_reject_duplicate(self):
  h=self.f['page']['hits'];
  with self.assertRaises(Invalid):validate_rows([h[0],h[0]],2,[])
 def test_reject_wrong_totals(self):
  h=self.f['page']['hits'];
  with self.assertRaises(Invalid):validate_rows(h,len(h),self.f['totals'])
