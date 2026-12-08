import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from folha_view import load,panel
class Folha(unittest.TestCase):
    def setUp(self):self.s=load(ROOT/'tests/fixtures/folha-dezembro-verificada.json')['2026-12'];self.g=self.s['gabinetes']
    def test_coverage(self):
        self.assertEqual(len(self.g),38);self.assertEqual(sum(r['salario_bruto'] is not None for r in self.g),36);self.assertEqual({r['id'] for r in self.g if r['salario_bruto'] is None},{'angelo-vanhoni','delegada-tathiana-guzella'})
    def test_totals(self):
        self.assertEqual(sum(r['salario_bruto'] or 0 for r in self.g),71083490);self.assertEqual(sum(r['salario_liquido'] or 0 for r in self.g),32484256);self.assertEqual(sum(r['equipe_bruto'] for r in self.g),300361177);self.assertEqual(sum(r['equipe'] for r in self.g),315);self.assertEqual(sum(r['assessoria'] for r in self.g),311);self.assertEqual(self.s['registros'],586)
    def test_public(self):
        self.assertIn('id="folha-mensal"',(ROOT/'public/index.html').read_text());self.assertIn('Folha mensal oficial',(ROOT/'public/vereadores/tico-kuzma/index.html').read_text());self.assertGreaterEqual(len((ROOT/'public/folha-mensal.csv').read_text().splitlines()),39)
