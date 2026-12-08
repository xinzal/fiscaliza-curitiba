import json,sys,unittest
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import ROOT,assemble
from tce_camara import zero_candidates,classify
class Camara(unittest.TestCase):
 def setUp(self):
  self.base=json.loads((ROOT/'data/base.json').read_text()); self.s=json.loads((ROOT/'tests/fixtures/tce_camara_2025_real.json').read_text())['2025']
 def test_real_snapshot(self):
  # Fotografia extraída dos XMLs originais enviados, não uma base sintética.
  self.assertTrue(self.s['diarias_universo_conciliado']);self.assertEqual(self.s['diarias_empenhos'],26); self.assertEqual(len(self.s['pagamentos_conciliados']),25)
  self.assertEqual(sum(map(Decimal,self.s['pagamentos_conciliados'].values())),Decimal('21160.00'))
  self.assertEqual(self.s['totals']['subsidio']['valor'],'8882599.81');self.assertEqual(self.s['totals']['comissionados']['valor'],'42726368.88')
 def test_absence_scope(self):
  rows=zero_candidates(self.s,self.base,self.s['pagamentos_conciliados']);self.assertEqual(len(rows),29);self.assertTrue(all(r['value']==0 and r['coverage']=='parcial' and 'outros gastos' in r['criterion'] for r in rows))
  self.assertFalse(zero_candidates(self.s,self.base,{}));self.assertFalse(zero_candidates({**self.s,'diarias_universo_conciliado':False},self.base,self.s['pagamentos_conciliados']))
 def test_published(self):
  d=assemble(); rows=[r for r in d['records'] if r['field']=='travel' and r['period']=='2025']; self.assertEqual(len({r['id'] for r in rows}),len(rows)); snap=d.get('tce_camara',{}).get('2025',{}); expected=zero_candidates(snap,self.base,snap.get('pagamentos_conciliados',{})) if snap else []; self.assertTrue({r['id'] for r in expected}<={r['id'] for r in rows})
 def test_classification(self):
  self.assertEqual(classify({'cdElemento':'11','dsDesdobramento':'13º SALÁRIO - VEREADORES E PRESIDENTE DA CÂMARA'}),'decimo');self.assertIsNone(classify({'cdElemento':'14','dsDesdobramento':'SERVIDORES EFETIVOS'}))
