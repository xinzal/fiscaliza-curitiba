import sys, unittest, json, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from servidores_view import load,panel
class ServidoresTest(unittest.TestCase):
    def setUp(self):self.s=load(ROOT/'data/servidores_snapshot.json');self.g={x['id']:x for x in self.s['gabinetes']}
    def test_snapshot_totals(self):
        self.assertEqual(len(self.g),38);self.assertEqual(sum(x['equipe'] for x in self.g.values()),314);self.assertEqual(sum(x['equipe_centavos'] for x in self.g.values()),405076953)
    def test_zero_and_president(self):
        self.assertEqual(self.g['angelo-vanhoni']['remuneracao_centavos'],0);self.assertEqual(self.g['tico-kuzma']['remuneracao_centavos'],2608098)
    def test_roster_delta(self):
        self.assertIn('alexandre-leprevost',self.g);self.assertIn('luciano-carvalho',self.g);self.assertNotIn('da-costa',self.g);self.assertNotIn('lorens-nogueira',self.g)
    def test_panel(self):
        p=panel(self.s,json.loads((ROOT/'data/base.json').read_text())['people']);self.assertEqual(p.count('<tr>'),39);self.assertIn('4.050.769,53',p);self.assertIn('Não extrapolados',p)
