"""Consulta pública Betha (autorização anônima oficial, sem conta ou CAPTCHA). Publica somente meses conciliados."""
import argparse, base64, hashlib, json, re, time
from datetime import date
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlencode,urlsplit,parse_qs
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

# Fluxo OAuth público observado no próprio portal: solicita uma autorização
# anônima NOVA. Nunca importa o HAR, sessões ou credenciais de terceiros.
AUTH_URL='https://plataforma-oauth.betha.cloud/auth/oauth2/authorize'
CALLBACK=SOURCE+'auth-callback.html'
AUTH_PARAMS={'response_type':'token','client_id':'91a97459-f1d8-4b29-b5fa-2e51d1692623','redirect_uri':CALLBACK,'scope':'transparencia.public','bth_ignore_origin':'true','access_mode':'anonymous'}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None


def parse_anonymous_callback(location):
    u=urlsplit(location)
    if (u.scheme,u.netloc,u.path,u.query)!=('https','transparencia.betha.cloud','/auth-callback.html',''):
        raise Invalid('Autorização anônima não concluída no callback oficial')
    q=parse_qs(u.fragment,keep_blank_values=True)
    def one(k):
        vals=q.get(k,[])
        if len(vals)!=1 or not vals[0]:raise Invalid('Resposta de autorização anônima incompleta')
        return vals[0]
    if 'error' in q or one('token_type').lower()!='bearer' or 'transparencia.public' not in re.split(r'[ ,]+',one('scope')):
        raise Invalid('Escopo público não autorizado')
    try: ttl=int(one('expires_in'))
    except ValueError:raise Invalid('Validade da autorização inválida') from None
    token=one('access_token')
    if not 30<ttl<=86400 or len(token)>20000 or not re.fullmatch(r'[A-Za-z0-9._~+/-]+=*',token):
        raise Invalid('Formato da autorização inválido')
    return token,ttl


def new_anonymous_token(opener=None):
    opener=opener or build_opener(NoRedirect())
    req=Request(AUTH_URL+'?'+urlencode(AUTH_PARAMS),headers={'Accept':'text/html','User-Agent':'Fiscaliza-Curitiba/1.0 (public transparency data)'})
    try:
        with opener.open(req,timeout=25):
            raise Invalid('Portal não emitiu autorização anônima; consulta interrompida')
    except HTTPError as e:
        try:
            if e.code not in (302,303):raise Invalid('Autorização anônima recusada: HTTP '+str(e.code)) from None
            return parse_anonymous_callback(e.headers.get('Location',''))
        finally:e.close()
    except (URLError,TimeoutError):raise Invalid('Falha de conexão na autorização anônima') from None


class PublicClient:
    def __init__(self,opener=None,authorize=new_anonymous_token,clock=time.monotonic):
        self.opener=opener or build_opener(NoRedirect());self.authorize=authorize;self.clock=clock
        self.token=None;self.expiry=0
    def __call__(self,path,body=None,params=None):
        # Somente consultas públicas conhecidas; nunca encaminha o bearer para outro host.
        if not re.fullmatch(r'portal|menu|busca-textual/(?:360083|360084)(?:/totalizadores)?|data-hora-atualizacao-consulta/(?:360083|360084)',path):
            raise Invalid('Rota fora da lista de consultas públicas')
        if self.token is None or self.clock()>=self.expiry:
            self.token,ttl=self.authorize(self.opener);self.expiry=self.clock()+ttl-20
        url=API+path+('?' + urlencode(params) if params else '')
        req=Request(url,data=None if body is None else json.dumps(body).encode(),headers={'Authorization':'Bearer '+self.token,'app-context':CONTEXT,'Accept':'application/json','Content-Type':'application/json','Origin':SOURCE.rstrip('/'),'Referer':SOURCE,'User-Agent':'Fiscaliza-Curitiba/1.0 (public transparency data)'})
        time.sleep(.25)
        try:
            with self.opener.open(req,timeout=25) as r:
                if 'application/json' not in r.headers.get('Content-Type',''):raise Invalid('Resposta não JSON: '+path)
                return json.loads(r.read(12_000_000),parse_float=float)
        except HTTPError as e:
            code=e.code;e.close()
            # Sem reautenticar repetidamente, contornar uma recusa ou seguir redirecionamentos.
            raise HTTPError(API+path,code,'Consulta pública recusada em '+path,{},None) from None
        except (URLError,TimeoutError):raise URLError('Falha de conexão na consulta pública '+path) from None

request=PublicClient()

def validate_rows(rows,total,totals):
    if not isinstance(total,int) or total<=0 or len(rows)!=total:raise Invalid('Paginação incompleta ou consulta sem registros')
    ids=set(); mats=set(); result=[]
    missing_ids=missing_mats=duplicate_ids=duplicate_mats=0
    for h in rows:
        r=h['sourceAsMap']; key=h.get('id'); raw_mat=r.get('matriculaServidor')
        mat=str(raw_mat).strip() if raw_mat is not None else ''
        if not isinstance(key,str) or not key.strip():missing_ids+=1
        elif key in ids:duplicate_ids+=1
        else:ids.add(key)
        if not mat:missing_mats+=1
        elif mat in mats:duplicate_mats+=1
        else:mats.add(mat)
        for field in ('cargoAtual','organograma','nomeServidor'):
            if not isinstance(r.get(field),str) or not r[field].strip():raise Invalid('Campo de lotação/cargo/nome ausente: '+field)
        result.append(r)
    if missing_ids or missing_mats or duplicate_ids or duplicate_mats:
        raise Invalid(f'Identidade inválida: {len(rows)} linhas; IDs repetidos={duplicate_ids}, matrículas repetidas={duplicate_mats}, IDs ausentes={missing_ids}, matrículas ausentes={missing_mats}')
    for f in FIELDS:
        t=[v for v in totals if v.get('campo')==f and v.get('totalizar')=='SOMA']
        if len(t)!=1 or sum(cents(r[f]) for r in result)!=cents(t[0]['valor']):raise Invalid('Totalizador divergente: '+f)
    return result

def fetch(cid,month,get=request):
    body={'competencia':[month]}; path=f'busca-textual/{cid}'; allrows=[]; total=None
    # A aplicação oficial também solicita lotes grandes a essa rota. Uma única
    # resposta evita sobreposição entre páginas quando todos têm a mesma competência.
    # Se o serviço limitar o lote, a paginação usa uma chave de matrícula explícita.
    def page(offset,limit,sort, direction):
        q=get(path,body,{'sortBy':sort,'sortDirection':direction,'offset':offset,'limit':limit,'hiperlink':'false'})
        n=q['totalHits']; hits=q['hits']
        if type(n) is not int or not 0<n<=5000 or not isinstance(hits,list) or not 0<len(hits)<=limit or len(hits)>n:
            raise Invalid(f'Consulta {cid}: contagem de páginas inválida')
        return n,hits
    total,allrows=page(0,1000,'null','null')
    mode='lote único'
    if len(allrows)<total:
        mode='paginação por matrícula'
        # Reinicia desde zero; nunca mistura respostas com ordenação diferente.
        n,allrows=page(0,100,'matriculaServidor','ASC')
        if n!=total:raise Invalid(f'Consulta {cid}: total mudou ao ordenar')
        while len(allrows)<total:
            n,hits=page(len(allrows),100,'matriculaServidor','ASC')
            if n!=total or len(allrows)+len(hits)>total:raise Invalid(f'Consulta {cid}: total instável')
            allrows.extend(hits)
    totals=get(path+'/totalizadores',body)
    try:rows=validate_rows(allrows,total,totals)
    except Invalid as e:raise Invalid(f'Consulta {cid} ({mode}): {e}') from None
    digest=hashlib.sha256(json.dumps(sorted(allrows,key=lambda h:str(h["id"])),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return rows,digest


# Nomes civis e formas de lotação confirmados no XLSX oficial Servidores,
# exportado em 08/12/2026. Inclui vínculos encerrados e afastados.
# Somente nomes de agentes políticos; nenhum dado pessoal de assessores.
CIVIL_ALIASES = {
    'ALEXANDRE LEPREVOST': 'alexandre-leprevost',
    'ANDRESSA ELI BIANCHESSI DE OLIVEIRA': 'andressa-bianchessi',
    'ANGELA ALVES MACHADO': 'professora-angela',
    'ANGELO CARLOS VANHONI': 'angelo-vanhoni',
    'ANTONIA VANDECIA DE ASSIS': 'vanda-de-assis',
    'ANTONIO CARLOS DO CARMO': 'toninho-da-farmacia',
    'BRUNO PELLEGRINO DA ROCHA ROSSI': 'bruno-rossi',
    'BRUNO RICARDO SECCO SOUZA': 'bruno-secco',
    'CAMILLA DE MORAES GONDA': 'camilla-gonda',
    'CARLISE APARECIDA KWIATKOWSKI': 'carlise-kwiatkowski',
    'CARLOS MAURO BOBATO': 'mauro-bobato',
    'DALTON JOSE BORBA': 'dalton-borba',
    'EDER FABIANO BORGES ADAO': 'eder-borges',
    'EULER DE FREITAS SILVA JUNIOR': 'professor-euler',
    'FERNANDO HENRIQUE FERREIRA KLINGER': 'fernando-klinger',
    'GILBERTO PIRES DOS SANTOS': 'beto-moraes',
    'GIORGIA PRATES': 'giorgia-prates-mandata-preta',
    'GIORGIA TAIS XAVIER PRATES': 'giorgia-prates-mandata-preta',
    'GUILHERME FERREIRA KILTER LIRA': 'guilherme-kilter',
    'GUSTAVO SILVEIRA DA COSTA': 'da-costa',
    'HERNANI DA SILVA': 'hernani',
    'INDIARA BARBOSA CUSTODIO': 'indiara-barbosa',
    'JASON GOULART': 'jasson-goulart',
    'JOAO CARLOS RODRIGUES': 'joao-da-5-irmaos',
    'JOAO VICTOR MATTOS LEAO BETTEGA': 'joao-bettega',
    'JOSE ORTIZ LINS': 'zezinho-sabara',
    'LAIS ROCHA LEAO': 'lais-leao',
    'LEONIDAS EDSON KUZMA': 'tico-kuzma',
    'LEONIDAS NERY DIAS': 'leonidas-dias',
    'LORENS DE LIMA NOGUEIRA': 'lorens-nogueira',
    'LUCIANO CRUZ CARVALHO': 'luciano-carvalho',
    'MARCELO TSCHA FACHINELLO': 'marcelo-fachinello',
    'MARCOS ANTONIO VIEIRA': 'marcos-vieira',
    'MARCOS RENAN DE MATTOS CESCHIN': 'renan-ceschin',
    'MARIA AMALIA BARROS TORTATO': 'amalia-tortato',
    'MATTEUS HENRIQUE DE OLIVEIRA': 'matteus-henrique',
    'MERI JANE VIDAL MARTINS': 'meri-martins',
    'NORIYASSU KAWAHARA SETO TAKEGUMA': 'nori-seto',
    'OLIMPIO PEREIRA DE ARAUJO JUNIOR': 'olimpio-araujo-junior',
    'PIERPAOLO PETRUZZIELLO': 'pier-petruzziello',
    'RAFAELA MARCHIORATO LUPION MELLO CANTERGIANI': 'rafaela-lupion',
    # Lotação histórica truncada, registrada no relatório Betha de jan–jun/2025.
    'RAFAELA MARCHIORATO LUPION MELLO CANTERG': 'rafaela-lupion',
    'RODRIGO MARCIAL LEDRA RIBEIRO': 'rodrigo-marcial',
    'SERGIO RENATO BUENO BALAGUER': 'serginho-do-posto',
    'SIDNEI JOSE TOALDO': 'sidnei-toaldo',
    'TANIA MARA ABRAO GUERREIRO': 'sargento-tania-guerreiro',
    'TATHIANA LAIZ GUZELLA': 'delegada-tathiana-guzella',
    'TIAGO ZEGLIN': 'tiago-zeglin',
}
# Prefixos explícitos de gabinete nominal; estruturas da Mesa, blocos e
# lideranças não são atribuídos a vereadores individualmente.
CABINET_PREFIX = re.compile(r'^(?:GAB\.\s*VER\.?|GABINETE\s+(?:(?:DO|DA|DE)\s+)?VEREADOR(?:A)?)(?:\s+|\s*[-:]\s*)(.*)$')

def roster_aliases(people):
    names={p['id']:p['name'] for p in people}
    aliases={}
    def add(k,pid):
        if pid not in names:return
        value=(pid,names[pid]); key=norm(k)
        if key in aliases and aliases[key]!=value:raise Invalid('Nome parlamentar ambíguo no cadastro')
        aliases[key]=value
    for p in people:add(p['name'],p['id'])
    for k,pid in CIVIL_ALIASES.items():add(k,pid)
    for k,pid in [('MANDATA PRETA','giorgia-prates-mandata-preta'),('ZEZINHO DO SABARA','zezinho-sabara')]:add(k,pid)
    return aliases

def identify_cabinet(org,aliases):
    match=CABINET_PREFIX.fullmatch(norm(org))
    if not match:
        if re.match(r'^(?:GAB\.\s*VER\.?|GABINETE\s+(?:(?:DO|DA|DE|DOS|DAS)\s+)?VEREADOR(?:A)?(?:ES|AS)?)(?:\s|$)',norm(org)):
            raise Invalid('Lotação parlamentar sem identificação nominal: '+norm(org))
        return None
    label=match[1].strip(' -:'); civil,sep,rest=label.partition('(')
    civil=norm(civil); by_civil=aliases.get(civil)
    if not sep:
        if by_civil:return by_civil
        raise Invalid('Lotação parlamentar não reconhecida: '+label)
    # Rótulos truncados: só aceitamos o nome civil completo já confirmado.
    nick=rest.rstrip(')').strip(); by_nick=aliases.get(nick)
    if by_civil and by_nick and by_civil!=by_nick:
        raise Invalid('Nome civil e nome parlamentar divergentes na lotação: '+label)
    if rest.endswith(')') and by_nick:return by_nick
    if by_civil and nick and any(v==by_civil and k.startswith(nick) for k,v in aliases.items()):return by_civil
    raise Invalid('Lotação parlamentar não reconhecida: '+label)

def aggregate(council,staff,people):
    aliases=roster_aliases(people)
    out={}; pres={'registros':0,'bruto':0,'liquido':0}
    def getrow(pid,name):
        return out.setdefault(pid,dict(id=pid,name=name,salario_bruto=None,salario_liquido=None,equipe_bruto=0,equipe_liquido=0,equipe=0,assessoria_bruto=0,assessoria_liquido=0,assessoria=0))
    if set(str(r['matriculaServidor']) for r in council)&set(str(r['matriculaServidor']) for r in staff):raise Invalid('Consultas sobrepostas')
    for r in council:
        job=norm(r['cargoAtual']);org=r['organograma']
        if job not in ('VEREADOR','PRESIDENTE DA CAMARA MUNICIPAL'):raise Invalid('Cargo não parlamentar')
        # A consulta é de remunerações de vereadores e o cargo foi validado.
        # O nome do beneficiário pode identificar o salário mesmo se a sua
        # lotação histórica for institucional; isso NÃO atribui a equipe da Mesa.
        by_name=aliases.get(norm(r['nomeServidor']))
        by_org=identify_cabinet(org,aliases)
        if by_name is None:raise Invalid('Nome de parlamentar não reconhecido na folha: '+norm(r['nomeServidor']))
        if by_org and by_org!=by_name:raise Invalid('Beneficiário e gabinete divergentes na folha parlamentar')
        pid,name=by_name
        x=getrow(pid,name)
        if x['salario_bruto'] is not None:raise Invalid('Mais de um vínculo parlamentar')
        x.update(salario_bruto=cents(r[FIELDS[0]]),salario_liquido=cents(r[FIELDS[1]]))
    for r in staff:
        org=r['organograma'];job=norm(r['cargoAtual']);g,n=[cents(r[f]) for f in FIELDS]
        if job in ('VEREADOR','PRESIDENTE DA CAMARA MUNICIPAL'):raise Invalid('Vereador na consulta de servidores')
        if norm(org)=='GABINETE DA PRESIDENCIA':pres['registros']+=1;pres['bruto']+=g;pres['liquido']+=n
        identity=identify_cabinet(org,aliases)
        if identity is None:continue
        x=getrow(*identity);x['equipe']+=1;x['equipe_bruto']+=g;x['equipe_liquido']+=n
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
    aliases=roster_aliases(people)
    update=[get(f'data-hora-atualizacao-consulta/{cid}').get('dataHoraAtualizacaoConsulta') for cid in (COUNCIL,STAFF)]
    if not all(isinstance(x,str) and x for x in update):raise Invalid('Data de atualização não informada')
    return {'competencia':month[3:]+'-'+month[:2],'source':SOURCE,'emitido':'Consulta pública por API','atualizado':'Atualizações das consultas: '+' / '.join(update),'arquivos':{str(COUNCIL):ha,str(STAFF):hb},'total_bruto':sum(cents(r[FIELDS[0]]) for r in a+b),'total_liquido':sum(cents(r[FIELDS[1]]) for r in a+b),'registros':len(a)+len(b),'gabinetes':g,'presidencia_separada':p,'salarios_fora_gabinete_nominal':sum(identify_cabinet(r['organograma'],aliases) is None for r in a),'metodo':'API: duas consultas paginadas conciliadas com seus totalizadores; folha geral independente não consultada.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');ap.add_argument('--month',action='append');ap.add_argument('--limit-months',type=int,default=24);args=ap.parse_args()
    dest=ROOT/'data/folhas_mensais.json';d=json.loads(dest.read_text()); people=json.loads((ROOT/'data/base.json').read_text())['people']; people+=json.loads((ROOT/'data/servidores_snapshot.json').read_text())['gabinetes']; today=date.today()
    months=args.month or [f'{y}-{m:02}' for y in range(2025,today.year+1) for m in range(1,13) if (y,m)<=(today.year,today.month)]
    # Novas competências primeiro; revisita a última e a penúltima, preservando o XLS conciliado em caso de erro.
    latest=sorted(months)[-2:]; months=([x for x in sorted(months,reverse=True) if x not in d]+[x for x in reversed(latest) if x in d])[:args.limit_months]
    report={'source':SOURCE,'authentication':'OAuth anônimo oficial; credencial efêmera não registrada','months':{},'changed':0}
    try:
        report['frequencia_consulta_localizada']=verify_portal()
        report['portal_validado']=True
        for k in months:
            try:
                s=month_record(k[5:]+'/'+k[:4],people)
                changed=d.get(k)!=s
                if changed: d[k]=s;report['changed']+=1
                report['months'][k]={'state':'validado','registros':s['registros'],'gabinetes':len(s['gabinetes']),'salarios':sum(r['salario_bruto'] is not None for r in s['gabinetes']),'salarios_fora_gabinete_nominal':s['salarios_fora_gabinete_nominal'],'changed':changed}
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
