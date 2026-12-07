import unittest,tempfile,shutil,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from collect_public import activity_table,extract_embed,payroll_cells,paid_expense,expense_url,merge_candidates,record,period_ok,csv_rows,safe
from build import assemble,ROOT
SRC='https://e.infogram.com/teste'
PAY='https://cmcuritiba.eloweb.net/portaltransparencia/1/servidores'
NAMES={f'vereador {i}':f'v{i}' for i in range(6)}
class TestCollector(unittest.TestCase):
 def test_activity(self):
  rows=[['Vereador','Projetos apresentados']]+[[f'Vereador {i}',i+2] for i in range(6)]
  got=activity_table(rows,('Balanço de 2025',),'2025',SRC,NAMES)
  self.assertEqual(len(got),6);self.assertEqual(got[0]['value'],2);self.assertEqual(got[0]['coverage'],'parcial')
  self.assertFalse(activity_table(rows,('2026',),'2026-S1',SRC,NAMES));self.assertFalse(activity_table(rows,('Janeiro de 2025',),'2025',SRC,NAMES))
  self.assertEqual(len(activity_table(rows,('Primeiro semestre de 2026',),'2026-S1',SRC,NAMES)),6)
  rows.append(['Vereador 0',100]);self.assertFalse(any(r['id']=='v0' for r in activity_table(rows,('2025',),'2025',SRC,NAMES)))
 def test_embedded_json(self):self.assertEqual(extract_embed('<script>window.infographicData={"x":[1,2]};</script>'),{'x':[1,2]});self.assertIsNone(extract_embed('no data'))
 def test_payroll(self):
  table=[['Nome','Cargo','Competência','Valor líquido pago','Entidade','Vereador responsável'],['Vereador 1','Vereador','01/2025','R$ 10.000,10','Câmara Municipal de Curitiba',''],['Vereador 1','Vereador','02/2025','5.000,00','Câmara Municipal de Curitiba',''],['Pessoa teste','Assessor','01/2025','2.000,00','Câmara Municipal de Curitiba','Vereador 1'],['Vereador 1','Vereador','01/2025','123,00','Prefeitura Municipal de Curitiba',''],['Vereador 1','Vereador','07/2026','123,00','Câmara Municipal de Curitiba','']]
  got=payroll_cells([table,table],PAY,NAMES);self.assertEqual({r['field']:r['value'] for r in got},{'salary':15000.10,'staff':2000.0});self.assertNotIn('Pessoa teste',json.dumps(got));self.assertIn('01, 02',next(r['criterion'] for r in got if r['field']=='salary'))
  table[0][3]='Salário base';self.assertFalse(payroll_cells([table],PAY,NAMES))
 def test_expense(self):
  trip={'empenho':'174/2025','periodo':'2025'};text='Extrato do empenho nº 174/2025 Câmara Municipal de Curitiba Diárias';tables=[[['Fornecedor:','Vereador 1']],[['Empenhado','Liquidado','Pago'],['2.000,00','1.000,00','1.000,00']],[['Data','Tipo','Valor'],['01/02/2025','Pagamento','1.000,00']]]
  self.assertEqual(paid_expense(text,tables,trip,'Vereador 1'),1000);self.assertIsNone(paid_expense(text,tables,trip,'Vereador 2'));self.assertIsNone(paid_expense(text,tables[:2],trip,'Vereador 1'));self.assertIn('empresa=1168',expense_url(trip['empenho']));tables[2].append(['02/02/2025','Estorno','100,00']);self.assertIsNone(paid_expense(text,tables,trip,'Vereador 1'))
 def test_conflict(self):
  a=record('v1','projects','2025',1,SRC,'teste');b=dict(a,value=2);self.assertFalse(merge_candidates([a,b]));self.assertEqual(len(merge_candidates([a,a])),1)
 def test_csv(self):self.assertEqual(csv_rows('Nome;Valor\nA;1,00\n'.encode()),[['Nome','Valor'],['A','1,00']])
 def test_url(self):self.assertFalse(safe('https://example.org'));self.assertFalse(safe('https://e.infogram.com@evil.test'))
 def test_build_auto(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);shutil.copytree(ROOT/'data',root/'data');p=assemble(root)['people'][0];a=record(p['id'],'salary','2025',500,PAY,'teste isolado');(root/'data/automatic.json').write_text(json.dumps([a]));d=assemble(root);self.assertTrue(any(r['field']=='salary' and r['id']==p['id'] and r['value']==500 for r in d['records']));a['coverage']='completa';(root/'data/automatic.json').write_text(json.dumps([a]));self.assertRaises(ValueError,assemble,root)
if __name__=='__main__':unittest.main()
