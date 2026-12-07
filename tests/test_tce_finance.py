import sys,unittest,tempfile,zipfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from tce_finance import archive_payments,candidates_from_report
from build import ROOT
class TestTCE(unittest.TestCase):
 def setUp(self):
  self.base=json.loads((ROOT/'data/base.json').read_text()); self.trip=self.base['diarias_auditadas'][0]; self.person=next(p['name'] for p in self.base['people'] if p['id']==self.trip['vereador_id']);self.header='NomeCredor;NomeEntidade;nrExercicio;nrEmpenho;vlPago;dtPagamento\n';self.row=f'{self.person};Câmara Municipal de Curitiba;2025;174;1000,00;14/02/2025\n'
 def read(self,header,row):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('diarias.csv',header+row)
   return archive_payments(p,2025,'Diarias',self.base)
 def test_payment(self):
  r=self.read(self.header,self.row);self.assertEqual(r['payments'],{self.trip['processo']:'1000'}); self.assertEqual(candidates_from_report({'tce_download':{'direct_downloads':{'/Arquivos/2025/2025_410690_Diarias.zip':{'validated_payments':r}}}},self.base)[0]['value'],1000)
 def test_not_paid(self):self.assertFalse(self.read(self.header.replace('vlPago','vlEmpenhado'),self.row)['payments'])
 def test_duplicate(self):self.assertFalse(self.read(self.header,self.row*2)['payments'])
 def test_wrong_entity(self):self.assertFalse(self.read(self.header,self.row.replace('Câmara Municipal de Curitiba','Prefeitura Municipal de Curitiba'))['payments'])
 def test_wrong_period(self):self.assertFalse(self.read(self.header,self.row.replace('14/02/2025','14/02/2026'))['payments'])
 def test_wrong_name(self):self.assertFalse(self.read(self.header,self.row.replace(self.person,'Nome incorreto'))['payments'])
