"""Consulta pública Betha (sem cookies, tokens ou CAPTCHA). Publica somente meses conciliados."""
import argparse, base64, hashlib, json, re, time
from datetime import date
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
from importar_folha import cents
from importar_servidores import norm
ROOT=Path(__file__).resolve().parents[1]
API='https://api.transparencia.betha.cloud/transparencia/api/'
SOURCE='https://transparencia.betha.cloud/'
# Identificador público de roteamento do portal, retornado por /portal; não é credencial de usuário.
CONTEXT=base64.b64encode(json.dumps({'portal':'pYH4AbLiIyAHwETflX8gpQ=='},separators=(',',':')).encode()).decode()
COUNCIL=360083; STAFF=360084
FIELDS=('valorRemuneracaoBruta','valorRemuneracaoLiquida')
class Invalid(ValueError):pass

def request(path,body=None,params=None):
    url=API+path+('?' + urlencode(params) if params else '')
    req=Request(url,data=None if body is None else json.dumps(body).encode(),headers={'app-context':CONTEXT,'Accept':'application/json','Content-Type':'application/json','Origin':SOURCE.rstrip('/'),'Referer':SOURCE,'User-Agent':'Fiscaliza-Curitiba/1.0 (public transparency data)'})
    time.sleep(.25)
    with urlopen(req,timeout=25) as r:
        if 'application/json' not in r.headers.get('Content-Type',''):raise Invalid('Resposta não JSON')
        return json.loads(r.read(12_000_000),parse_float=float)

def validate_rows(rows,total,totals):
    if not isinstance(total,int) or total<=0 or len(rows)!=total:raise Invalid('Paginação incompleta ou consulta sem registros')
    ids=set(); mats=set(); result=[]
    for h in rows:
        r=h['sourceAsMap']; key=h['id']; mat=str(r['matriculaServidor']).strip()
        if not key or not mat or key in ids or mat in mats:raise Invalid('Identificador ou matrícula repetido')
        ids.add(key);mats.add(mat)
        for field in ('cargoAtual','organograma','nomeServidor'):
            if not isinstance(r.get(field),str) or not r[field].strip():raise Invalid('Campo de lotação/cargo/nome ausente')
        result.append(r)
    for f in FIELDS:
        t=[v for v in totals if v.get('campo')==f and v.get('totalizar')=='SOMA']
        if len(t)!=1 or sum(cents(r[f]) for r in result)!=cents(t[0]['valor']):raise Invalid('Totalizador divergente: '+f)
    return result

def fetch(cid,month,get=request):
    body={'competencia':[month]}; path=f'busca-textual/{cid}'; allrows=[]; total=None
    # Ordenação observada no HAR; repetição, mudança de total ou inconsistência impede publicação.
    while total is None or len(allrows)<total:
        q=get(path,body,{'sortBy':'null','sortDirection':'null','offset':len(allrows),'limit':20,'hiperlink':'false'})
        n=q['totalHits']; hits=q['hits']
        if not isinstance(n,int) or not 0<n<=5000 or (total is not None and total!=n) or not 0<len(hits)<=20:raise Invalid('Contagem de páginas inválida')
        total=n;allrows.extend(hits)
        if len(allrows)>total:raise Invalid('Páginas excedem total')
    totals=get(path+'/totalizadores',body)
    rows=validate_rows(allrows,total,totals)
    digest=hashlib.sha256(json.dumps(sorted(allrows,key=lambda h:str(h["id"])),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return rows,digest

def aggregate(council,staff,people):
    aliases={norm(p['name']):(p['id'],p['name']) for p in people}
    names={p['id']:p['name'] for p in people}
    for alias,pid in [('MANDATA PRETA','giorgia-prates-mandata-preta'),('ZEZINHO DO SABARA','zezinho-sabara'),('LEONIDAS EDSON KUZMA','tico-kuzma')]:
        if pid in names:aliases[alias]=(pid,names[pid])
    out={}; pres={'registros':0,'bruto':0,'liquido':0}
    def identify(org):
        label=org[10:];m=re.search(r'\(([^()]*)\)$',label);key=norm(m[1] if m else label)
        if key not in aliases:raise Invalid('Lotação parlamentar não reconhecida: '+key)
        return aliases[key]
    def getrow(pid,name):
        return out.setdefault(pid,dict(id=pid,name=name,salario_bruto=None,salario_liquido=None,equipe_bruto=0,equipe_liquido=0,equipe=0,assessoria_bruto=0,assessoria_liquido=0,assessoria=0))
    if set(str(r['matriculaServidor']) for r in council)&set(str(r['matriculaServidor']) for r in staff):raise Invalid('Consultas sobrepostas')
    for r in council:
        job=norm(r['cargoAtual']);org=r['organograma']
        if job not in ('VEREADOR','PRESIDENTE DA CAMARA MUNICIPAL'):raise Invalid('Cargo não parlamentar')
        if norm(org)=='GABINETE DA PRESIDENCIA':
            if norm(r['nomeServidor']) not in aliases:raise Invalid('Presidente não identificado')
            pid,name=aliases[norm(r['nomeServidor'])]
        elif org.startswith('GAB. VER. '):pid,name=identify(org)
        else:raise Invalid('Organograma parlamentar inesperado')
        x=getrow(pid,name)
        if x['salario_bruto'] is not None:raise Invalid('Mais de um vínculo parlamentar')
        x.update(salario_bruto=cents(r[FIELDS[0]]),salario_liquido=cents(r[FIELDS[1]]))
    for r in staff:
        org=r['organograma'];job=norm(r['cargoAtual']);g,n=[cents(r[f]) for f in FIELDS]
        if job in ('VEREADOR','PRESIDENTE DA CAMARA MUNICIPAL'):raise Invalid('Vereador na consulta de servidores')
        if norm(org)=='GABINETE DA PRESIDENCIA':pres['registros']+=1;pres['bruto']+=g;pres['liquido']+=n
        if not org.startswith('GAB. VER. '):continue
        x=getrow(*identify(org));x['equipe']+=1;x['equipe_bruto']+=g;x['equipe_liquido']+=n
        if job.startswith('ASSESSOR DE GABINETE PARL.') or job=='CHEFE DE GABINETE PARLAMENTAR':x['assessoria']+=1;x['assessoria_bruto']+=g;x['assessoria_liquido']+=n
    if not 30<=len(council)<=80 or not 35<=len(out)<=60 or not all(x['equipe'] for x in out.values()):raise Invalid('Cobertura nominal inesperada; não inferir zeros')
    return sorted(out.values(),key=lambda x:x['id']),pres

def verify_portal(get=request):
    p=get('portal');
    if p.get('id')!=1494 or norm(p.get('nome',''))!='CAMARA MUNICIPAL DE CURITIBA':raise Invalid('Portal diferente da Câmara de Curitiba')
    m=get('menu'); qs={q['id']:q['titulo'] for x in m for q in x.get('consultas',[])}
    if qs.get(COUNCIL)!='Vereadores - Remunerações' or qs.get(STAFF)!='Servidores e Estagiários - Remunerações':raise Invalid('Consultas alteradas')
    return 338120 in qs

def month_record(month,people,get=request):
    a,ha=fetch(COUNCIL,month,get);b,hb=fetch(STAFF,month,get)
    g,p=aggregate(a,b,people)
    update=[get(f'data-hora-atualizacao-consulta/{cid}').get('dataHoraAtualizacaoConsulta') for cid in (COUNCIL,STAFF)]
    if not all(isinstance(x,str) and x for x in update):raise Invalid('Data de atualização não informada')
    return {'competencia':month[3:]+'-'+month[:2],'source':SOURCE,'emitido':'Consulta pública por API','atualizado':'Atualizações das consultas: '+' / '.join(update),'arquivos':{str(COUNCIL):ha,str(STAFF):hb},'total_bruto':sum(cents(r[FIELDS[0]]) for r in a+b),'total_liquido':sum(cents(r[FIELDS[1]]) for r in a+b),'registros':len(a)+len(b),'gabinetes':g,'presidencia_separada':p,'metodo':'API: duas consultas paginadas conciliadas com seus totalizadores; folha geral independente não consultada.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');ap.add_argument('--month',action='append');ap.add_argument('--limit-months',type=int,default=24);args=ap.parse_args()
    dest=ROOT/'data/folhas_mensais.json';d=json.loads(dest.read_text()); people=json.loads((ROOT/'data/base.json').read_text())['people']; people+=json.loads((ROOT/'data/servidores_snapshot.json').read_text())['gabinetes']; today=date.today()
    months=args.month or [f'{y}-{m:02}' for y in range(2025,today.year+1) for m in range(1,13) if (y,m)<=(today.year,today.month)]
    # Novas competências primeiro; revisita a última e a penúltima, preservando o XLS conciliado em caso de erro.
    latest=sorted(months)[-2:]; months=([x for x in sorted(months,reverse=True) if x not in d]+[x for x in reversed(latest) if x in d])[:args.limit_months]
    report={'source':SOURCE,'months':{},'changed':0}
    try:
        report['frequencia_consulta_localizada']=verify_portal()
        for k in months:
            try:
                s=month_record(k[5:]+'/'+k[:4],people)
                changed=d.get(k)!=s
                if changed: d[k]=s;report['changed']+=1
                report['months'][k]={'state':'validado','registros':s['registros'],'gabinetes':len(s['gabinetes']),'salarios':sum(r['salario_bruto'] is not None for r in s['gabinetes']),'changed':changed}
            except (Invalid,ValueError,KeyError,TypeError,URLError,TimeoutError) as e:
                report['months'][k]={'state':'não publicado','reason':str(e)[:200]}
                if isinstance(e,(URLError,TimeoutError)):break
    except (Invalid,ValueError,KeyError,TypeError,URLError,TimeoutError) as e:report['error']=str(e)[:250]
    if args.apply and report['changed']:
        tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');tmp.replace(dest)
    (ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/betha_folha.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('## Folha Betha — competências validadas\n');print('Novas/alteradas:',report['changed'],'· Aplicar:',args.apply)
    for k,v in report['months'].items():print('-',k,v['state'],v.get('reason',''),v.get('registros',''))
    if report.get('error'):print('Consulta interrompida:',report['error'])
if __name__=='__main__':main()
