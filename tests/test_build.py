import unittest, tempfile, shutil, csv, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import assemble, number, ROOT, safe_url
class TestBuild(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); shutil.copytree(ROOT/'data',self.root/'data'); self.base=assemble(self.root)
 def tearDown(self): self.temp.cleanup()
 def add(self,**kw):
  row=dict(vereador_id=self.base['people'][0]['id'],indicador='salary',periodo='2025',valor='100.25',fonte='https://example.org/test-only',criterio='Teste isolado, não publicado',data_coleta='2026-12-07',cobertura='completa',revisado='sim');row.update(kw)
  with (self.root/'data/imports/test.csv').open('a',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(row));
   if f.tell()==0:w.writeheader()
   w.writerow(row)
 def test_base(self): self.assertEqual(len(self.base['people']),44);self.assertEqual(len(self.base['records']),28);self.assertEqual(len(self.base['evidencias']),113);self.assertTrue(all(p['cost'] is None for p in self.base['people']))
 def test_import(self): self.add();self.assertEqual(next(r['value'] for r in assemble(self.root)['records'] if r['id']==self.base['people'][0]['id'] and r['field']=='salary'),100.25)
 def test_zero(self): self.add(valor='0');self.assertEqual(next(r['value'] for r in assemble(self.root)['records'] if r['id']==self.base['people'][0]['id'] and r['field']=='salary'),0)
 def test_duplicate(self): self.add();self.add();self.assertRaises(ValueError,assemble,self.root)
 def test_unreviewed(self): self.add(revisado='nao');self.assertRaises(ValueError,assemble,self.root)
 def test_unknown(self): self.add(vereador_id='unknown');self.assertRaises(ValueError,assemble,self.root)
 def test_negative(self): self.assertRaises(ValueError,number,'-1','salary')
 def test_infinite(self): self.assertRaises(ValueError,number,'NaN','salary')
 def test_attendance(self): self.assertRaises(ValueError,number,'101','attendance')
 def test_fraction(self): self.assertRaises(ValueError,number,'1.5','projects')
 def test_url(self): self.assertFalse(safe_url('javascript:alert(1)'))
if __name__=='__main__':unittest.main()
