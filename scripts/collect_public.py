"""Coleta conservadora de fontes públicas. Sem login, CAPTCHA, tokens ou APIs privadas.
Os resultados são parciais e só entram em campos vazios após checagens de escopo.
O relatório não inclui HTML bruto, credenciais, documentos de servidores ou CPF.
"""
import argparse, csv, io, json, re, unicodedata, datetime, time, tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse, urlencode
from build import ROOT, number

DAY=lambda:datetime.datetime.now(datetime.timezone.utc).date().isoformat()
HOSTS={'cmcuritiba.eloweb.net','transparencia.betha.cloud','e.infogram.com','infogram.com','pit.tce.pr.gov.br','app.powerbi.com','www.transparencia.curitiba.pr.gov.br','legado.curitiba.pr.leg.br'}
POWERBI='https://app.powerbi.com/view?r=eyJrIjoiNTkxZTQ4YWMtOThkNC00NWMxLThjMDItMjQ1NDA4ZTBhMmFhIiwidCI6ImY3MGEwYWY2LWRhMGYtNDViZS1iN2VkLTlmOGMxYjI0YmZkZiIsImMiOjR9'
PANELS={'2025':'https://e.infogram.com/54e229cd-2665-48cf-8933-a0641a7f2cb0?src=embed','2026-S1':'https://e.infogram.com/9fdfe2f1-3fa7-4b94-93d4-35395d20ed25?embed_type=responsive_iframe&src=embed'}
BETHA='https://transparencia.betha.cloud/'

def norm(s):
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',str(s).lower()).encode('ascii','ignore').decode()).split())
def safe(s):
    p=urlparse(s); return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password

def integer(x):
    if isinstance(x,bool): raise ValueError('booleano')
    s=str(x).strip()
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+',s): s=s.replace('.','')
    if not re.fullmatch(r'\d+',s): raise ValueError('contagem não inteira')
    return number(s,'projects')

def reais(x):
    s=str(x).strip().replace('R$','').strip()
    if re.fullmatch(r'\d+(?:\.\d{3})*,\d{2}',s): s=s.replace('.','').replace(',','.')
    elif not re.fullmatch(r'\d+(?:\.\d{1,2})?',s): raise ValueError('moeda ambígua')
    return Decimal(str(number(s,'salary')))

def period_ok(text,period):
    n=norm(text)
    if period=='2025': return bool(re.search(r'\b2025\b',n)) and not re.search(r'\b202[46]\b|semestre|trimestre|quadrimestre|\b(?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b',n)
    return bool(re.search(r'\b2026\b',n) and (re.search(r'\b(?:1|primeiro)\s*(?:o\s*)?semestre\b',n) or re.search(r'janeiro\s+(?:a|ate)\s+junho',n)))

METRICS={
 'projetos de lei apresentados':'projects','projetos apresentados':'projects','projetos de lei protocolados':'projects',
 'projetos de lei aprovados':'approved','projetos aprovados':'approved',
 'pedidos de informacao':'information','pedidos de informacoes':'information',
 'requerimentos a prefeitura':'city','requerimentos a prefeitura de curitiba':'city',
 'requerimentos a outros orgaos':'other'}
NAME={'vereador','vereadores','parlamentar','autor','autores','nome do vereador'}

def metric(label):
    n=norm(label); n=re.sub(r'\b(?:2025|2026|1 o semestre|1 semestre|primeiro semestre|janeiro a junho|por vereador|por parlamentar)\b','',n); return METRICS.get(' '.join(n.split()))

def record(pid,k,p,v,src,criterion):
    return {'id':pid,'field':k,'period':p,'value':float(v) if isinstance(v,Decimal) else v,'source':src,'criterion':criterion,'collected':DAY(),'coverage':'parcial'}

def sheet_rows(obj,trail=(),depth=0):
    """Reconhece matrizes em JSON público, mantendo título local; nunca executa código da página."""
    if depth>28:return
    if isinstance(obj,dict):
        local=tuple(str(obj[k])[:250] for k in ('title','name','label','caption') if isinstance(obj.get(k),str))
        for k,v in obj.items():
            if isinstance(v,(dict,list)):yield from sheet_rows(v,trail+local,depth+1)
    elif isinstance(obj,list):
        if 2<=len(obj)<=1000 and all(isinstance(r,list) and 1<=len(r)<=40 and all(isinstance(x,(str,int,float,type(None))) for x in r) for r in obj):
            yield trail,obj
        else:
            for v in obj:yield from sheet_rows(v,trail,depth+1)

def activity_table(rows,labels,period,source,names):
    if not rows or not safe(source):return []
    context=' '.join(labels)
    # Não assumir que um painel de 2026 está limitado ao primeiro semestre.
    if not period_ok(context+' '+' '.join(str(x) for x in rows[0]),period):return []
    header=[norm(x) for x in rows[0]]; ix=[i for i,h in enumerate(header) if h in NAME]
    # Sem cabeçalhos inequívocos, não confundir números de outros gráficos.
    if len(ix)!=1:return []
    cols={i:metric(h) for i,h in enumerate(header) if metric(h)}
    if not cols and len(header)==2:
        ms={metric(t) for t in labels if metric(t)}
        if len(ms)==1 and header[1-ix[0]] in {'quantidade','total','numero'}:cols[1-ix[0]]=ms.pop()
    if not cols:return []
    if len(set(cols.values()))!=len(cols):return []
    found={}; duplicate=set()
    for row in rows[1:]:
        if len(row)!=len(header):continue
        pid=names.get(norm(row[ix[0]]))
        if not pid:continue
        for i,k in cols.items():
            try:v=integer(row[i])
            except ValueError:continue
            key=(pid,k)
            if key in found:duplicate.add(key)
            found[key]=v
    # Uma única linha pode ser notícia/destaque: exigir ao menos cinco pessoas.
    if len({p for p,k in found})<5:return []
    return [record(pid,k,period,v,source,'Contagem exibida na tabela do painel oficial; extração automática com cabeçalhos identificados. Cobertura e autoria não auditadas integralmente.') for (pid,k),v in found.items() if (pid,k) not in duplicate]

def extract_embed(html):
    for m in re.finditer(r'window\.infographicData\s*=\s*',html):
        try:return json.JSONDecoder().raw_decode(html[m.end():].lstrip())[0]
        except ValueError:continue
    return None

def column(head,choices):
    found=[i for i,x in enumerate(head) if x in choices]
    return found[0] if len(found)==1 else None

def month(s):
    s=str(s).strip(); m=re.fullmatch(r'(\d{2})[/\-](2025|2026)',s)
    if m:return (int(m[2]),int(m[1])) if 1<=int(m[1])<=12 else None
    m=re.fullmatch(r'(2025|2026)-(\d{2})',s)
    if m:return (int(m[1]),int(m[2])) if 1<=int(m[2])<=12 else None
    return None

def payroll_cells(tables,source,names):
    """Somente remuneração líquida explicitamente paga e competência por linha.
    Não confundir provento, bruto contratual, saldo, estimativa ou servidor de outro órgão.
    Para gabinete, exige identificação explícita do vereador e do assessor, sem publicar sua identidade.
    """
    grouped={}; conflicts=set()
    for rows in tables:
        if not rows:continue
        h=[norm(x) for x in rows[0]]
        ni=column(h,{'nome','nome do servidor','servidor','nome do beneficiario','nome do vereador','vereador'}); ci=column(h,{'cargo','cargo efetivo','cargo exercido','funcao'}); mi=column(h,{'competencia','mes ano','mes de referencia'}); vi=column(h,{'valor liquido pago','remuneracao liquida paga','valor pago liquido','liquido pago'}); ei=column(h,{'entidade','orgao','orgao pagador'}); gi=column(h,{'vereador responsavel','nome do vereador responsavel','vereador do gabinete'}); 
        if None in (ni,ci,mi,vi,ei):continue
        for row in rows[1:]:
            if len(row)!=len(h) or norm(row[ei]) not in {'camara municipal de curitiba','camara municipal curitiba'}:continue
            ym=month(row[mi]); role=norm(row[ci]); who=norm(row[ni])
            if not ym or ym[0]==2026 and ym[1]>6 or not who:continue
            try:v=reais(row[vi])
            except ValueError:continue
            if role in {'vereador','vereadora','vereador presidente','presidente da camara'} and who in names: pid,k=names[who],'salary'
            elif gi is not None and ('assessor' in role.split() or 'assessora' in role.split()) and norm(row[gi]) in names:pid,k=names[norm(row[gi])],'staff'
            else:continue
            key=(pid,k,ym,who)
            if key in grouped and grouped[key]!=v:conflicts.add((pid,k,ym))
            grouped[key]=v
    totals=defaultdict(Decimal); months=defaultdict(set)
    for (pid,k,ym,who),v in grouped.items():
        if (pid,k,ym) in conflicts:continue
        p='2025' if ym[0]==2025 else '2026-S1'; totals[pid,k,p]+=v; months[pid,k,p].add(ym[1])
    return [record(pid,k,p,v,source,('Soma de valores líquidos explicitamente pagos nas linhas públicas identificadas; competências '+', '.join(f'{m:02}' for m in sorted(months[pid,k,p]))+'. Não é custo bruto, não inclui valores ausentes e não comprova total anual.')) for (pid,k,p),v in totals.items()]

def expense_url(ref):
    m=re.fullmatch(r'(\d+)/(2025|2026)',ref)
    if not m:raise ValueError('empenho fora do escopo')
    return 'https://www.transparencia.curitiba.pr.gov.br/sgp/despesaextrato.aspx?'+urlencode({'empenho':int(m[1]),'empresa':1168,'exercicio':m[2]})

def paid_expense(text,tables,trip,name):
    """Valor pago do empenho, somente se credor, entidade, número, natureza e datas confirmarem."""
    n=norm(text); ref=norm(trip['empenho']); who=norm(name)
    if not re.search(r'\bextrato do empenho (?:n o |no |n )?'+re.escape(ref)+r'\b',n):return None
    if 'camara municipal de curitiba' not in n or not re.search(r'\bdiarias?\b',n):return None
    # Exigir nome no campo fornecedor/credor, não apenas no histórico.
    if not any(len(r)>=2 and norm(r[0]) in {'fornecedor','credor','beneficiario'} and norm(r[1])==who for t in tables for r in t):return None
    paid=[]; payments=[]
    for rows in tables:
        for i,row in enumerate(rows[:-1]):
            h=[norm(x) for x in row]; j=column(h,{'pago','valor pago'})
            if j is not None and {'empenhado','liquidado'}<=set(h) and len(rows[i+1])==len(h):
                try:paid.append(reais(rows[i+1][j]))
                except ValueError:pass
            di=column(h,{'data','data do pagamento','data movimento'}); ti=column(h,{'tipo','movimento','movimentacao','tipo movimento','tipo de movimento'}); vi=column(h,{'valor','valor pago','valor movimento'})
            if None in (di,ti,vi):continue
            for r in rows[i+1:]:
                if len(r)!=len(h):continue
                typ=norm(r[ti]);
                if 'estorno' in typ or 'devolucao' in typ:return None
                if typ not in {'pagamento','pago'}:continue
                try:dt=datetime.datetime.strptime(str(r[di]).strip(),'%d/%m/%Y').date(); v=reais(r[vi])
                except ValueError:return None
                if dt.year!=int(trip['periodo'][:4]) or trip['periodo']=='2026-S1' and dt.month>6:return None
                payments.append(v)
    if len(set(paid))!=1 or not payments or sum(payments)!=paid[0]:return None
    return paid[0]

def merge_candidates(rows):
    groups=defaultdict(list)
    for r in rows:groups[r['id'],r['field'],r['period']].append(r)
    # Não combinar fontes ou somar totais de escopos desconhecidos.
    return [v[0] for v in groups.values() if len({x['value'] for x in v})==1]

TABLE_JS="""() => Array.from(document.querySelectorAll('table,[role=table],[role=grid]')).slice(0,80).map(t=>Array.from(t.querySelectorAll('tr,[role=row]')).slice(0,3000).map(r=>Array.from(r.querySelectorAll('th,td,[role=cell],[role=gridcell],[role=columnheader]')).map(c=>c.innerText.trim().slice(0,500))).filter(r=>r.length)).filter(t=>t.length)"""

def snapshot(page,url,delay=1400):
    if not safe(url):raise ValueError('domínio não autorizado')
    res=page.goto(url,wait_until='domcontentloaded',timeout=22000)
    if not res or res.status>=400 or not safe(page.url):raise ValueError('HTTP ou destino indisponível')
    page.wait_for_timeout(delay)
    text=page.locator('body').inner_text(timeout=7000)[:300000]
    if re.search(r'não sou um robô|verifique se você é humano|digite os caracteres|captcha|access denied|acesso negado',text,re.I) or page.locator('iframe[src*="captcha"],iframe[src*="challenges.cloudflare.com"]').count():raise ValueError('verificação de acesso; não contornada')
    tables=[]
    for fr in page.frames:
        try:
            if safe(fr.url): tables+=fr.evaluate(TABLE_JS)
        except Exception:pass
    return text,tables

def csv_rows(data):
    if len(data)>8_000_000:raise ValueError('CSV acima do limite')
    try:text=data.decode('utf-8-sig')
    except UnicodeDecodeError:text=data.decode('cp1252')
    sample=text[:8192]
    try: dialect=csv.Sniffer().sniff(sample,delimiters=';,\t')
    except csv.Error:raise ValueError('CSV não reconhecido')
    rows=list(csv.reader(io.StringIO(text),dialect))
    if not rows or len(rows)>50000:raise ValueError('CSV fora dos limites')
    return rows

def export_csv(page):
    # Apenas controles públicos visíveis que se identificam como exportação CSV.
    # O arquivo temporário é eliminado; nenhum dado bruto vai para o GitHub.
    found=[]
    for fr in page.frames:
        if not safe(fr.url):continue
        for role in ('button','link'):
            loc=fr.get_by_role(role,name=re.compile(r'^\s*(?:CSV|Exportar CSV|Baixar CSV|Download CSV|Exportar em CSV|Baixar em CSV)\s*$',re.I))
            if loc.count()!=1 or not loc.first.is_visible():continue
            try:
                with page.expect_download(timeout=8000) as pending:loc.first.click(timeout=5000)
                download=pending.value
                if not download.suggested_filename.lower().endswith('.csv'):continue
                f=Path(download.path())
                if f.stat().st_size<=8_000_000:found.append(csv_rows(f.read_bytes()))
                download.delete()
                return found
            except Exception:continue
    return found

def betha_link(page):
    try:
        snapshot(page,'https://legado.curitiba.pr.leg.br/transparencia/portal-da-transparencia/links')
        links=page.get_by_role('link',name=re.compile(r'^Servidores públicos$',re.I))
        for i in range(links.count()):
            href=links.nth(i).evaluate('(a)=>a.href')
            if safe(href) and urlparse(href).hostname=='transparencia.betha.cloud':return href
    except Exception:pass
    return BETHA

def main():
    from playwright.sync_api import sync_playwright
    ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');ap.add_argument('--finance-only',action='store_true',help='Usar extrator de painéis validado em rotina separada');args=ap.parse_args()
    d=json.loads((ROOT/'data/base.json').read_text()); names={norm(p['name']):p['id'] for p in d['people']}; byid={p['id']:p['name'] for p in d['people']}; report={}; candidates=[]; paid=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True); page=browser.new_page(locale='pt-BR',accept_downloads=True);page.set_default_timeout(7000)
        def attempt(key,url,callback,delay=1400):
            try:
                text,tables=snapshot(page,url,delay); result=callback(text,tables)
                report[key]={'state':'consultado','tables':len(tables),'rows_visible':sum(max(len(t)-1,0) for t in tables),'candidates':result}
                # Reportar somente rótulos de cabeçalho (não linhas, nomes ou documentos).
                known=NAME|set(METRICS)|{'nome','nome do servidor','cargo','funcao','lotacao','entidade','orgao','competencia','mes','ano','valor','remuneracao','salario','liquido','bruto','valor liquido pago','data','tipo','empenhado','liquidado','pago','valor pago','vereador responsavel','quantidade','total'}
                report[key]['recognized_headers']=[cols for t in tables if t and len(cols:=[norm(x) for x in t[0] if norm(x) in known])>=2][:12]
                print(key,{k:v for k,v in report[key].items() if k!='recognized_headers'},flush=True)
            except Exception as e:
                report[key]={'state':'indisponível ou estrutura não reconhecida','error':str(e)[:220] if isinstance(e,ValueError) else type(e).__name__};print(key,report[key],flush=True)
        for period,url in ([] if args.finance_only else PANELS.items()):
            def activity(text,tables,period=period,url=url):
                before=len(candidates); title=page.title(); labels=(title, '2025' if period=='2025' else '')
                for rows in tables:candidates.extend(activity_table(rows,labels,period,url,names))
                for fr in page.frames:
                    if not safe(fr.url):continue
                    try:obj=fr.evaluate('() => window.infographicData || null') or extract_embed(fr.content())
                    except Exception:continue
                    for trail,rows in sheet_rows(obj):candidates.extend(activity_table(rows,labels+trail,period,url,names))
                return len(candidates)-before
            attempt('painel_'+period,url,activity,3500)
        for key,url in [('payroll',d['sources']['payroll']['url']),('betha',betha_link(page))]:
            def payroll(text,tables,url=url):
                before=len(candidates); all_tables=tables+export_csv(page)
                if urlparse(url).hostname=='cmcuritiba.eloweb.net':
                    for year in ('2025','2026'):
                        try:
                            snapshot(page,url,2500)
                            selector=page.locator('select#ano[name=exercicio]')
                            if selector.count()!=1:continue
                            selector.select_option(label=year,timeout=5000)
                            button=page.get_by_text(re.compile(r'^\s*PESQUISAR\s*$',re.I),exact=True)
                            visible=[button.nth(i) for i in range(button.count()) if button.nth(i).is_visible()]
                            if len(visible)!=1:continue
                            visible[0].click(timeout=5000);page.wait_for_timeout(4000)
                            body=page.locator('body').inner_text(timeout=5000)
                            if re.search(r'não sou um robô|verificação de acesso|access denied|acesso negado',body,re.I):continue
                            for fr in page.frames:
                                if safe(fr.url):all_tables.extend(fr.evaluate(TABLE_JS))
                            all_tables.extend(export_csv(page))
                        except Exception:continue
                candidates.extend(payroll_cells(all_tables,url,names));return len(candidates)-before
            attempt(key,url,payroll,4000)
        # Downloads e filtros do Power BI/TCE precisam de adaptador confirmado. A primeira execução
        # mede acessibilidade e estrutura, não usa valores sem filtro de município/órgão.
        if not args.finance_only:
            for key,url in [('tce_diarias',POWERBI),('tce_download',d['sources']['tce_download']['url'])]:attempt(key,url,lambda t,r:0,3500)
        for trip in d['diarias_auditadas']:
            if args.finance_only and any('verificação de acesso' in x.get('error','') for k,x in report.items() if k.startswith('empenho_')):
                report['empenho_'+trip['empenho']]={'state':'não consultado; verificação de acesso já detectada na fonte'}
                continue
            try:url=expense_url(trip['empenho'])
            except ValueError:continue
            def trip_cb(text,tables,trip=trip,url=url):
                value=paid_expense(text,tables,trip,byid[trip['vereador_id']]);
                if value is not None:paid.append((trip,value,url))
                return int(value is not None)
            attempt('empenho_'+trip['empenho'],url,trip_cb,300)
            time.sleep(0.8)
        browser.close()
    totals=defaultdict(Decimal); references=defaultdict(list); counts=defaultdict(int)
    for trip,v,url in paid:
        k=(trip['vereador_id'],trip['periodo']);totals[k]+=v;references[k].append(url);counts[k]+=1
    for (pid,per),v in totals.items():
        candidates.append(record(pid,'travel',per,v,references[pid,per][0],f'Mínimo documental: soma de {counts[pid,per]} empenho(s) auditado(s) com pagamentos reconciliados, no período. Não equivale ao total de diárias.'))
    diag=ROOT/'reports/diagnostico.json'
    if diag.exists():
        from tce_finance import candidates_from_report
        diagnostic=json.loads(diag.read_text())
        extracted=candidates_from_report(diagnostic,d)
        from tce_camara import from_report
        _, snapshots=from_report(diagnostic,d)
        snapshot_path=ROOT/'data/tce_camara.json'
        if args.apply and snapshots:
            previous=json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
            # A falha de download não apaga a fotografia anterior; uma nova fotografia válida substitui a anterior.
            for year, snap in snapshots.items():
                old_snap=previous.get(year,{})
                snap['collected']=old_snap.get('collected',DAY()) if old_snap.get('sha256')==snap['sha256'] else DAY()
                previous[year]=snap
            snapshot_path.write_text(json.dumps(previous,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
        candidates.extend(extracted)
        report['tce_pagamentos']={'state':'consultado','tables':0,'candidates':len(extracted)}
    candidates=merge_candidates(candidates)
    # Preserve resultados anteriores. Não substitua valores quando nova consulta não confirma o mesmo valor.
    from build import assemble
    existing={(r['id'],r['field'],r['period']):r for r in assemble(ROOT)['records']}
    path=ROOT/'data/automatic.json'; old=json.loads(path.read_text()) if path.exists() else []
    merged={(r['id'],r['field'],r['period']):r for r in old}; added=0; conflicts=0
    for r in candidates:
        k=(r['id'],r['field'],r['period']); prev=merged.get(k)
        if prev:
            if prev['value']!=r['value']:conflicts+=1
            continue
        if k in existing:
            if existing[k]['value']!=r['value']:conflicts+=1
            continue
        merged[k]=r;added+=1
    if args.apply and added:path.write_text(json.dumps(list(merged.values()),ensure_ascii=False,indent=2)+'\n')
    out={'date':DAY(),'sources':report,'candidate_count':len(candidates),'new_records':added if args.apply else 0,'conflicts':conflicts,'paid_expenses_verified':len(paid),'candidates':candidates,'verified_expenses':[{'id':t['vereador_id'],'period':t['periodo'],'amount':float(v),'source':u,'empenho':t['empenho']} for t,v,u in paid]}
    dest=ROOT/'reports';dest.mkdir(exist_ok=True);(dest/'coleta.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(f'Candidatos: {len(candidates)}; novos: {added if args.apply else 0}; divergências preservadas: {conflicts}.')
if __name__=='__main__':main()
