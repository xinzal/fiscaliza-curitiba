import sys, unittest, tempfile, zipfile, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from tce_finance import archive_payments,candidates_from_report
from build import ROOT
class RealSchema(unittest.TestCase):
 def setUp(self):
  self.base=json.loads((ROOT/'data/base.json').read_text());self.process=self.base['diarias_auditadas'][0]['processo']
  self.emp='<Empenho idEmpenho="99" nmCredor="LEONIDAS EDSON KUZMA" nmEntidade="CÂMARA MUNICIPAL DE CURITIBA" nmOrgao="LEGISLATIVO" nrAnoEmpenho="2025" nrEmpenho="174" dsDesdobramento="DIÁRIAS CIVIL" vlPagamento="1000.00"/>'
  self.pag='<EmpenhoPagamento idEmpenho="99" idLiquidacao="1" idPagamento="20" nrAnoPagamento="2025" dtOperacao="2025-02-14T00:00:00" vlPagamentoBruto="1000.00" vlOperacao="1000.00"/>'
 def runzip(self,emp=None,pag=None,est=''):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.zip'
   with zipfile.ZipFile(p,'w') as z:
    for name,rows in [('Empenho',self.emp if emp is None else emp),('EmpenhoPagamento_1',self.pag if pag is None else pag),('EmpenhoPagamentoEstorno',est)]:z.writestr('2025_410690_'+name+'.xml','<root>'+rows+'</root>')
   return archive_payments(p,2025,'Despesa',self.base)
 def test_actual_fields(self):
  r=self.runzip();self.assertEqual(r['payments'],{self.process:'1000.00'});self.assertEqual(candidates_from_report({'tce_download':{'direct_downloads':{'/Arquivos/2025/2025_410690_Despesa.zip':{'validated_payments':r}}}},self.base)[0]['value'],1000)
 def test_installments(self):
  a=self.pag.replace('1000.00','600.00'); b=self.pag.replace('1000.00','400.00').replace('idPagamento="20"','idPagamento="21"')
  self.assertEqual(self.runzip(pag=a+b)['payments'],{self.process:'1000.00'})
 def test_collision_outside_audit(self):
  other=self.emp.replace('nrEmpenho="174"','nrEmpenho="99999"').replace('LEONIDAS EDSON KUZMA','OUTRA PESSOA')
  self.assertFalse(self.runzip(emp=self.emp+other)['payments'])
 def test_duplicate_identical(self):self.assertEqual(self.runzip(pag=self.pag*2)['payments'],{self.process:'1000.00'})
 def test_estorno(self):
  r=self.runzip(est='<EmpenhoPagamentoEstorno idEmpenho="99" idPagamento="20" idEstornoPagamento="1" nrAnoEstorno="2025" dtEstorno="2025-02-15" vlEstorno="100.00"/>');self.assertEqual(r['payments'],{self.process:'900.00'})
 def test_wrong_chamber(self):self.assertFalse(self.runzip(emp=self.emp.replace('CÂMARA MUNICIPAL DE CURITIBA','PREFEITURA MUNICIPAL DE CURITIBA'))['payments'])
 def test_wrong_person(self):self.assertFalse(self.runzip(emp=self.emp.replace('LEONIDAS EDSON KUZMA','LEONIDAS NERY DIAS'))['payments'])
 def test_mismatch(self):self.assertFalse(self.runzip(pag=self.pag.replace('vlOperacao="1000.00"','vlOperacao="900.00"'))['payments'])
 def test_unreconciled(self):self.assertFalse(self.runzip(emp=self.emp.replace('vlPagamento="1000.00"','vlPagamento="2000.00"'))['payments'])
 def test_no_payment(self):self.assertFalse(self.runzip(pag='')['payments'])
 def test_real_2025_layout_with_reversal(self):
  emp=self.emp.replace('dsDesdobramento="DIÁRIAS CIVIL"','cdElemento="14" dsDesdobramento="AGENTES POLÍTICOS"')
  pag=self.pag.replace('vlPagamentoBruto="1000.00"','vlPagamentoBruto="BANCO" cdIBGE="1000.00" nrAnoLiquidacao="100.00"')
  est='<EmpenhoPagamentoEstorno idEmpenho="99" idPagamento="20" idEstornoPagamento="1" nrAnoEstorno="2025" dtEstorno="2025-02-15" vlEstorno="100.00"/>'
  self.assertEqual(self.runzip(emp=emp,pag=pag,est=est)['payments'],{self.process:'900.00'})
  self.assertFalse(self.runzip(emp=emp,pag=pag)['payments'])
 def test_grant_not_payment(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('2025_410690_Diarias.xml','<root><Diarias nmCredor="LEONIDAS EDSON KUZMA" nmEntidade="CÂMARA MUNICIPAL DE CURITIBA" vlTotalDiaria="1000.00" idLiquidacao="1"/></root>')
   r=archive_payments(p,2025,'Diarias',self.base);self.assertFalse(r['payments']);self.assertEqual(r['simam']['diarias_nominais'],1)
