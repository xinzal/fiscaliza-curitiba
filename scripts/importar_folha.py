"""Importa três relatórios da mesma competência e publica somente agregados de gabinetes."""
import argparse, hashlib, json, re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from ler_xls_portal import read
from importar_servidores import norm, SOURCE
ROOT=Path(__file__).resolve().parents[1]
def cents(v):
    n=Decimal(str(v)); q=n.quantize(Decimal('.01'))
    if not n.is_finite() or abs(n-q)>Decimal('.000001'):raise ValueError('Valor inválido')
    return int(q*100)
def verify(path,title,headers):
    r=read(path)
    if r[0][0]!='CÂMARA MUNICIPAL DE CURITIBA' or r[1][0]!=title or any(r[9][i]!=s for i,s in headers.items()):raise ValueError('Cabeçalho inesperado')
    m=re.fullmatch(r'Filtros: Competência: (\d{2})/(\d{4}) \.\s*',r[4][0]);
    if not m or not 1<=int(m[1])<=12:raise ValueError('Competência ausente')
    return r, m[2]+'-'+m[1]
def aggregate(vereadores,servidores,folha,roster):
    a,pa=verify(vereadores,'Vereadores - Remunerações',{0:'Matrícula',2:'Nome do servidor',3:'Cargo',4:'Organograma',16:'Remuneração bruta R$',17:'Remuneração líquida R$'})
    b,pb=verify(servidores,'Servidores e Estagiários - Remunerações',{0:'Matrícula',1:'Nome do servidor',2:'Cargo',3:'Organograma',16:'Remuneração bruta R$',17:'Remuneração líquida R$'})
    f,pf=verify(folha,'Folha de Pagamento',{0:'Nome do servidor',3:'Remuneração bruta R$',6:'Remuneração líquida R$'})
    if len({pa,pb,pf})!=1:raise ValueError('Competências diferentes')
    for r,g,n,gr,nr in [(a,16,17,7,8),(b,16,17,7,8),(f,3,6,5,8)]:
        if sum(cents(x[g]) for x in r[10:])!=cents(r[gr][1]) or sum(cents(x[n]) for x in r[10:])!=cents(r[nr][1]):raise ValueError('Totalizadores divergentes')
    if Counter((norm(x[2]),cents(x[16]),cents(x[17])) for x in a[10:])+Counter((norm(x[1]),cents(x[16]),cents(x[17])) for x in b[10:])!=Counter((norm(x[0]),cents(x[3]),cents(x[6])) for x in f[10:]):raise ValueError('Folha geral não conciliada linha a linha')
    if len({x[0] for x in a[10:]+b[10:]})!=len(a)+len(b)-20:raise ValueError('Matrículas duplicadas')
    aliases={norm(x['name']):x['id'] for x in roster}; aliases.update({'MANDATA PRETA':'giorgia-prates-mandata-preta','ZEZINHO DO SABARA':'zezinho-sabara'})
    names={x['id']:x['name'] for x in roster}; out={pid:{'id':pid,'name':name,'salario_bruto':None,'salario_liquido':None,'equipe_bruto':0,'equipe_liquido':0,'equipe':0,'assessoria_bruto':0,'assessoria_liquido':0,'assessoria':0} for pid,name in names.items()}
    def identify(org):
        if not org.startswith('GAB. VER. '):raise ValueError('Organograma parlamentar inesperado')
        label=org[10:]; m=re.search(r'\(([^()]*)\)$',label); key=norm(m[1] if m else label)
        if key not in aliases:raise ValueError('Gabinete não reconhecido: '+key)
        return aliases[key]
    for r in a[10:]:
        pid='tico-kuzma' if r[4]=='GABINETE DA PRESIDÊNCIA' and norm(r[2])=='LEONIDAS EDSON KUZMA' else identify(r[4]); x=out[pid]
        if r[6]!='Agente Político' or x['salario_bruto'] is not None:raise ValueError('Vínculo parlamentar inválido')
        x.update(salario_bruto=cents(r[16]),salario_liquido=cents(r[17]))
    pres={'registros':0,'bruto':0,'liquido':0}
    for r in b[10:]:
        if r[3]=='GABINETE DA PRESIDÊNCIA':
            pres['registros']+=1;pres['bruto']+=cents(r[16]);pres['liquido']+=cents(r[17])
        if not r[3].startswith('GAB. VER. '):continue
        x=out[identify(r[3])]; x['equipe']+=1;x['equipe_bruto']+=cents(r[16]);x['equipe_liquido']+=cents(r[17]);
        if r[2].startswith('ASSESSOR DE GABINETE PARL.') or r[2]=='CHEFE DE GABINETE PARLAMENTAR':
            x['assessoria']+=1;x['assessoria_bruto']+=cents(r[16]);x['assessoria_liquido']+=cents(r[17])
    if not all(x['equipe'] for x in out.values()):raise ValueError('Gabinete sem vínculo no arquivo; revisar cobertura')
    return {'competencia':pa,'source':SOURCE,'emitido':a[2][0],'atualizado':a[3][0],'arquivos':{Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (vereadores,servidores,folha)},'total_bruto':cents(f[5][1]),'total_liquido':cents(f[8][1]),'registros':len(f)-10,'gabinetes':list(out.values()),'presidencia_separada':pres}
def transfers(path,title):
    rows=read(path)
    if rows[1][0]!=title or rows[5][0]!='Ano' or rows[5][2]!='Código':raise ValueError('Relatório de transferências inválido')
    if len({r[2] for r in rows[6:]})!=len(rows)-6 or sum(cents(r[8]) for r in rows[6:])!=cents(rows[4][1]):raise ValueError('Transferências não conciliadas')
    totals=defaultdict(int)
    for r in rows[6:]:totals[str(int(r[0]))]+=cents(r[8])
    return {'titulo':title,'emitido':rows[2][0],'atualizado':rows[3][0],'arquivo_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'anos':dict(totals)}
def main():
    p=argparse.ArgumentParser();p.add_argument('vereadores');p.add_argument('servidores');p.add_argument('folha');p.add_argument('--recebidas');p.add_argument('--concedidas');a=p.parse_args()
    roster=json.loads((ROOT/'data/servidores_snapshot.json').read_text())['gabinetes']; s=aggregate(a.vereadores,a.servidores,a.folha,roster);dest=ROOT/'data/folhas_mensais.json';d=json.loads(dest.read_text()) if dest.exists() else {};d[s['competencia']]=s;dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    if a.recebidas and a.concedidas:
        t=[transfers(a.recebidas,'Transferências Financeiras Recebidas'),transfers(a.concedidas,'Transferências Financeiras Concedidas')];(ROOT/'data/transferencias.json').write_text(json.dumps(t,ensure_ascii=False,indent=2)+'\n')
    print(s['competencia'],s['registros'],'registros conciliados;',len(s['gabinetes']),'gabinetes')
if __name__=='__main__':main()
