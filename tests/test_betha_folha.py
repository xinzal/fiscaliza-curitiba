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

 def test_one_batch_prevents_page_overlap(self):
  h=copy.deepcopy(self.f['page']['hits']);t=[{'campo':f,'totalizar':'SOMA','valor':sum(cents(x['sourceAsMap'][f]) for x in h)/100} for f in FIELDS];calls=[]
  def get(path,body,params=None):
   if path.endswith('totalizadores'):return t
   calls.append(params);return {'totalHits':len(h),'hits':h if params['limit']>=len(h) else h[:10]}
  rows,_=fetch(360083,'11/2026',get);self.assertEqual(len(rows),20);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1000)
 def test_capped_batch_restarts_sorted(self):
  h=copy.deepcopy(self.f['page']['hits']);t=[{'campo':f,'totalizar':'SOMA','valor':sum(cents(x['sourceAsMap'][f]) for x in h)/100} for f in FIELDS];calls=[]
  def get(path,body,params=None):
   if path.endswith('totalizadores'):return t
   calls.append(params)
   if params['sortBy']=='null':return {'totalHits':len(h),'hits':h[:10]}
   self.assertEqual(params['sortBy'],'matriculaServidor');self.assertEqual(params['sortDirection'],'ASC');o=params['offset'];return {'totalHits':len(h),'hits':h[o:o+10]}
  rows,_=fetch(360083,'11/2026',get);self.assertEqual(len(rows),20);self.assertEqual([x['offset'] for x in calls],[0,0,10])
 def test_duplicate_id_diagnostic_no_personal_data(self):
  h=copy.deepcopy(self.f['page']['hits'][:2]);h[1]['id']=h[0]['id']
  with self.assertRaisesRegex(Invalid,'IDs repetidos=1, matrículas repetidas=0') as e:validate_rows(h,2,[])
  self.assertNotIn(str(h[0]['id']),str(e.exception))
 def test_duplicate_matricula_diagnostic(self):
  h=copy.deepcopy(self.f['page']['hits'][:2]);h[1]['sourceAsMap']['matriculaServidor']=h[0]['sourceAsMap']['matriculaServidor']
  with self.assertRaisesRegex(Invalid,'IDs repetidos=0, matrículas repetidas=1'):validate_rows(h,2,[])
 def test_missing_matricula(self):
  h=copy.deepcopy(self.f['page']['hits'][:1]);h[0]['sourceAsMap']['matriculaServidor']=None
  with self.assertRaisesRegex(Invalid,'matrículas ausentes=1'):validate_rows(h,1,[])
 def test_unstable_pages_remain_blocked(self):
  h=copy.deepcopy(self.f['page']['hits'][:10]);calls=[]
  def get(path,body,params=None):
   if path.endswith('totalizadores'):return []
   calls.append(params);return {'totalHits':20,'hits':h}
  with self.assertRaisesRegex(Invalid,'Consulta 360083.*IDs repetidos=10'):fetch(360083,'11/2026',get)
