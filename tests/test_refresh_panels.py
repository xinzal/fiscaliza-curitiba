import copy,json,shutil,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh_panels import refresh, ROOT, checked_chart
from build import assemble
FIX=Path(__file__).parent/'fixtures/painel_run4.json'
class TestRefresh(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); shutil.copytree(ROOT/'data',self.root/'data'); (self.root/'data/painel_automatico.json').unlink(missing_ok=True); self.report=json.loads(FIX.read_text());self.ids={p['id'] for p in assemble(self.root)['people']}
 def tearDown(self):self.temp.cleanup()
 def monthly(self,year='2026'):
  return next(c for e in self.report['painel_'+year]['legislative_evidence'] for c in e['charts_with_roster'] if 'JAN' in c['headers'][0])
 def test_real_replay(self):
  out=refresh(self.report,self.root,True);self.assertEqual(out['panels']['2025']['recognized'],37);self.assertEqual(out['panels']['2026']['recognized'],38);self.assertEqual(out['new'],0);self.assertEqual(out['updated'],0);self.assertFalse((self.root/'data/painel_automatico.json').exists())
 def test_same_period_change(self):
  r=next(r for r in self.monthly()['rows'] if r['id']=='angelo-vanhoni')['values_by_column'];r['11']=r.get('11',0)+1;r['13']+=1
  out=refresh(self.report,self.root,True);self.assertEqual(out['updated'],1);self.assertEqual(next(r['value'] for r in assemble(self.root)['records'] if (r['id'],r['field'],r['period'])==('angelo-vanhoni','projects','2026-JAN-NOV')),7);self.assertEqual(refresh(self.report,self.root,True)['updated'],0)
 def test_annual(self):
  for e in self.report['painel_2026']['legislative_evidence']:e['public_context_labels']=[s.replace('30/11/2026','31/12/2026') for s in e['public_context_labels']]
  r=self.monthly()['rows'][0]['values_by_column'];r['12']=1;r['13']+=1
  out=refresh(self.report,self.root,True);self.assertEqual(out['new'],38);self.assertEqual(sum(r['period']=='2026' for r in assemble(self.root)['records']),38)
 def test_no_write_dry(self):
  r=self.monthly()['rows'][0]['values_by_column'];r['11']=1+r.get('11',0);r['13']+=1;self.assertEqual(refresh(self.report,self.root,False)['updated'],1);self.assertFalse((self.root/'data/painel_automatico.json').exists())
 def test_incorrect_total(self):
  self.monthly()['rows'][0]['values_by_column']['13']+=1;self.assertNotEqual(refresh(self.report,self.root,True)['panels']['2026']['state'],'validado')
 def test_missing_id(self):
  self.monthly()['rows'].pop();self.assertNotEqual(refresh(self.report,self.root,True)['panels']['2026']['state'],'validado')
 def test_ambiguous(self):
  chart=copy.deepcopy(self.monthly());chart['rows'][0]['values_by_column']['13']+=1;self.report['painel_2026']['legislative_evidence'][0]['charts_with_roster'].append(chart);self.assertNotEqual(refresh(self.report,self.root,True)['panels']['2026']['state'],'validado')
 def test_no_mislabel(self):
  for e in self.report['painel_2026']['legislative_evidence']:e['public_context_labels']=[s.replace('30/11/2026','30/06/2026') for s in e['public_context_labels']]
  self.assertNotEqual(refresh(self.report,self.root,True)['panels']['2026']['state'],'validado')
 def test_decrease_preserved(self):
  r=next(r for r in self.monthly()['rows'] if r['id']=='angelo-vanhoni')['values_by_column'];r['3']-=1;r['13']-=1;self.assertNotEqual(refresh(self.report,self.root,True)['panels']['2026']['state'],'validado');self.assertFalse((self.root/'data/painel_automatico.json').exists())
if __name__=='__main__':unittest.main()
