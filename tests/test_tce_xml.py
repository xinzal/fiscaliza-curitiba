import sys, unittest, tempfile, zipfile,json
from pathlib import Path
from xml.sax.saxutils import escape
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from tce_finance import archive_payments
from build import ROOT
class XmlFinance(unittest.TestCase):
 def setUp(self):
  self.base=json.loads((ROOT/'data/base.json').read_text()); self.trip=self.base['diarias_auditadas'][0]; self.name=escape(next(p['name'] for p in self.base['people'] if p['id']==self.trip['vereador_id']));self.ref=self.trip['empenho'].split('/')[0]; self.row=f'nmCredor="{self.name}" nmEntidade="Câmara Municipal de Curitiba" nrAnoEmpenho="2025" nrEmpenho="{self.ref}" vlPagamento="1000.00" dtPagamento="2025-02-14T00:00:00"'
 def run_xml(self,files,topic='Diarias'):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.zip'
   with zipfile.ZipFile(p,'w') as z:
    for name,contents in files.items():z.writestr(name,contents)
   return archive_payments(p,2025,topic,self.base)
 def expected(self,r):self.assertEqual(r['payments'],{self.trip['processo']:'1000'})
 def test_attributes(self):self.expected(self.run_xml({'a.xml':f'<root><linha {self.row}/></root>'}))
 def test_child_nodes(self):
  row=f'<nmCredor>{self.name}</nmCredor><nmEntidade>Câmara Municipal de Curitiba</nmEntidade><nrAnoEmpenho>2025</nrAnoEmpenho><nrEmpenho>{self.ref}</nrEmpenho><vlPagamento>1000.00</vlPagamento><dtPagamento>2025-02-14</dtPagamento>'
  self.expected(self.run_xml({'a.xml':f'<root><linha>{row}</linha></root>'}))
 def test_duplicate(self):self.assertFalse(self.run_xml({'a.xml':f'<root><linha {self.row}/><linha {self.row}/></root>'})['payments'])
 def test_wrong_entity(self):self.assertFalse(self.run_xml({'a.xml':f'<root><linha {self.row.replace("Câmara Municipal de Curitiba","Prefeitura Municipal de Curitiba")}/></root>'})['payments'])
 def test_committed_not_paid(self):self.assertFalse(self.run_xml({'a.xml':f'<root><linha {self.row.replace("vlPagamento","vlEmpenho")}/></root>'})['payments'])
 def test_schema(self):
  r=self.run_xml({'a.xml':'<root><linha foo="bar" other="baz"/></root>'},'Relacionamentos');self.assertEqual(r['files'][0]['schemas'][0]['fields'],['foo','other']);self.assertNotIn('bar',str(r))
 def test_join(self):
  emp=f'<root><Empenho idEmpenho="99" nmCredor="{self.name}" nmEntidade="Câmara Municipal de Curitiba" nrAnoEmpenho="2025" nrEmpenho="{self.ref}" dsDesdobramento="Diárias"/></root>'
  paid='<root><Pagamento idEmpenho="99" vlPagamento="1000.00" dtPagamento="2025-02-14"/></root>'
  self.expected(self.run_xml({'empenhos.xml':emp,'pagamentos.xml':paid},'Despesa'))
 def test_join_conflicting_id(self):
  emp=f'<root><Empenho idEmpenho="99" nmCredor="{self.name}" nmEntidade="Câmara Municipal de Curitiba" nrAnoEmpenho="2025" nrEmpenho="{self.ref}" dsDesdobramento="Diárias"/><Empenho idEmpenho="99" nmCredor="Outra pessoa" nmEntidade="Prefeitura Municipal de Curitiba" nrAnoEmpenho="2025" nrEmpenho="123" dsDesdobramento="Diárias"/></root>'
  paid='<root><Pagamento idEmpenho="99" vlPagamento="1000.00" dtPagamento="2025-02-14"/></root>'
  self.assertFalse(self.run_xml({'empenhos.xml':emp,'pagamentos.xml':paid},'Despesa')['payments'])
 def test_dtd(self):
  with self.assertRaises(ValueError):self.run_xml({'a.xml':'<!DOCTYPE root [<!ENTITY t "a">]><root><linha foo="&t;" other="b"/></root>'})
