import sys,unittest,tempfile,shutil,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh_requests import refresh_requests
from build import ROOT,assemble
class TestRequests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);shutil.copytree(ROOT/'data',self.root/'data');self.report=json.loads((ROOT/'tests/fixtures/painel_run4.json').read_text())
 def tearDown(self):self.tmp.cleanup()
 def test_replay_real(self):
  out=refresh_requests(self.report,self.root,True);self.assertEqual(out['states']['2025']['city']['recognized'],38);self.assertEqual(out['states']['2025']['information']['recognized'],32);self.assertEqual(out['states']['2025']['other']['recognized'],35);self.assertEqual(out['changes'],0);self.assertNotEqual(out['states']['2026']['city']['state'],'validado')
 def test_labeled_new(self):
  c=self.report['painel_2026']['legislative_evidence'][0]['charts_with_roster'][0];c['context'].append('Pedidos de informação à Prefeitura');out=refresh_requests(self.report,self.root,True);self.assertEqual(out['changes'],37);self.assertEqual(sum(r['field']=='information' and r['period']=='2026-JAN-NOV' for r in assemble(self.root)['records']),37)
 def test_ambiguous_not_published(self):
  c=self.report['painel_2026']['legislative_evidence'][0]['charts_with_roster'][0];c['context']+=['Pedidos de informação à Prefeitura','Requerimentos à Prefeitura'];out=refresh_requests(self.report,self.root,True);self.assertEqual(out['changes'],0)
