import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from betha_folha import roster_aliases,identify_cabinet,aggregate,Invalid,CIVIL_ALIASES,FIELDS

class Historico(unittest.TestCase):
    def setUp(self):
        self.people=json.loads((ROOT/'data/base.json').read_text())['people']+json.loads((ROOT/'data/servidores_snapshot.json').read_text())['gabinetes']
        self.aliases=roster_aliases(self.people)
    def test_full_verified_roster(self):
        self.assertEqual(len(set(CIVIL_ALIASES.values())),46)
        self.assertEqual(self.aliases['LORENS DE LIMA NOGUEIRA'][0],'lorens-nogueira')
        self.assertEqual(self.aliases['BRUNO RICARDO SECCO SOUZA'][0],'bruno-secco')
    def test_two_actual_errors(self):
        for label,pid in [('FERNANDO HENRIQUE FERREIRA KLINGER (FERN','fernando-klinger'),('CARLISE APARECIDA KWIATKOWSKI (CARLISE K','carlise-kwiatkowski')]:
            self.assertEqual(identify_cabinet('GAB. VER. '+label,self.aliases)[0],pid)
    def test_rafaela_historical_exact_alias(self):
        label='RAFAELA MARCHIORATO LUPION MELLO CANTERG'
        self.assertEqual(identify_cabinet('GAB. VER. '+label,self.aliases)[0],'rafaela-lupion')
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER. '+label+' (FERNANDO KLINGER)',self.aliases)
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER. '+label[:-1],self.aliases)
    def test_rafaela_historical_aggregation(self):
        a,b=self.fixture()
        row=a[-1]; staff=b[-1]
        row.update(nomeServidor='RAFAELA MARCHIORATO LUPION MELLO CANTERGIANI',organograma='GAB. VER. RAFAELA MARCHIORATO LUPION MELLO CANTERG')
        staff['organograma']=row['organograma']
        g,_=aggregate(a,b,self.people)
        r=next(x for x in g if x['id']=='rafaela-lupion')
        self.assertEqual((r['salario_bruto'],r['equipe_bruto'],r['equipe']),(100,200,1))
    def test_civil_name_without_nickname(self):
        self.assertEqual(identify_cabinet('Gabinete do Vereador Fernando Henrique Ferreira Klinger',self.aliases)[0],'fernando-klinger')
    def test_conflicting_full_nickname(self):
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER. CARLISE APARECIDA KWIATKOWSKI (FERNANDO KLINGER)',self.aliases)
    def test_conflicting_truncated_nickname(self):
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER. CARLISE APARECIDA KWIATKOWSKI (FERN',self.aliases)
    def test_unknown_truncated_civil(self):
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER. CARLISE APARECIDA (CARLISE K',self.aliases)
    def test_bare_cabinet(self):
        with self.assertRaises(Invalid):identify_cabinet('GAB. VER.',self.aliases)
    def test_institution_not_attributed(self):
        for org in ['GABINETE DA PRESIDÊNCIA','GAB. LIDERANÇA PL','BLOCO PARLAMENTAR NOVO/PL']:
            self.assertIsNone(identify_cabinet(org,self.aliases))
    def fixture(self):
        # Synthetic amounts; exact public civil name/ID associations from the official roster.
        pids=list(dict.fromkeys(CIVIL_ALIASES.values()))[:38];a=[];b=[]
        for i,pid in enumerate(pids):
            name=next(k for k,v in CIVIL_ALIASES.items() if v==pid);org='GAB. VER. '+name
            a.append(dict(matriculaServidor='v'+str(i),nomeServidor=name,cargoAtual='VEREADOR',organograma=org,**{f:1 for f in FIELDS}))
            b.append(dict(matriculaServidor='s'+str(i),nomeServidor='fixture',cargoAtual='ASSESSOR DE GABINETE PARL. CC-8',organograma=org,**{f:2 for f in FIELDS}))
        return a,b
    def test_salary_with_historical_institutional_org(self):
        a,b=self.fixture();a[0]['organograma']='UNIDADE LEGISLATIVA';g,p=aggregate(a,b,self.people)
        self.assertEqual(len(g),38);self.assertEqual(sum(r['salario_bruto'] for r in g),3800);self.assertEqual(sum(r['equipe_bruto'] for r in g),7600)
    def test_salary_with_wrong_named_cabinet(self):
        a,b=self.fixture();a[0]['organograma']=a[1]['organograma']
        with self.assertRaisesRegex(Invalid,'divergentes'):aggregate(a,b,self.people)
    def test_unknown_beneficiary_fails(self):
        a,b=self.fixture();a[0]['nomeServidor']='NOME NÃO DOCUMENTADO'
        with self.assertRaisesRegex(Invalid,'não reconhecido'):aggregate(a,b,self.people)
    def test_missing_team_still_fails(self):
        a,b=self.fixture();b.pop()
        with self.assertRaisesRegex(Invalid,'Cobertura nominal'):aggregate(a,b,self.people)
