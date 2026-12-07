import csv, io, json, re, unicodedata, zipfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

def norm(s):
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',str(s).lower()).encode('ascii','ignore').decode()).split())
def clean(s):
    # Rótulos estruturais apenas; não registrar identificadores pessoais ou tokens.
    s = re.sub(r'\b\d{5,}\b|[\w.+-]+@[\w.-]+\.[a-zA-Z]+','[omitido]',str(s))
    return s[:140]
def blocked(page):
    return 'captcha' in page.url.lower() or bool(re.search(r'não sou um robô|verificação de acesso|access denied|verifique se você é humano|digite os caracteres',page.locator('body').inner_text(timeout=5000),re.I)) or bool(page.locator('iframe[src*="captcha"],iframe[src*="challenges.cloudflare.com"]').count())
def select_options(page):
    return page.locator('select').evaluate_all('els => els.map((e,i)=>({index:i, id:e.id, name:e.name, options:Array.from(e.options).map(o=>({text:o.text.trim(),value:o.value}))}))')
def select_exact(page, text):
    hits=[(s['index'],o['value']) for s in select_options(page) for o in s['options'] if norm(o['text'])==norm(text) and o['value']]
    if len(hits)!=1: return False
    page.locator('select').nth(hits[0][0]).select_option(value=hits[0][1],force=True,timeout=5000)
    return True
def controls(page):
    # Somente rótulos relacionados à consulta; sem valores dos campos.
    raw=page.locator('button,a,input[type=submit],input[type=button],[role=button],[role=tab]').evaluate_all('els => els.filter(e=>e.getClientRects().length).map(e=>({text:(e.innerText||e.getAttribute("aria-label")||e.title||e.value||"").trim(),tag:e.tagName}))')
    return list(dict.fromkeys(clean(x['text']) for x in raw if len(x['text'])<140 and re.search(r'export|baix|download|pesquis|consult|filtr|di[aá]ria|despesa|folha|remunera|dados abertos|pr[oó]xim|ano|munic[ií]pio|entidade',x['text'],re.I)))[:70]
def structure(page):
    result=[]
    for s in select_options(page):
        # Não registrar listas de pessoas, documentos ou outras opções.
        result.append({'index':s['index'],'id':clean(s['id']),'name':clean(s['name']),'count':len(s['options']),'curitiba':any(norm(o['text'])=='curitiba' for o in s['options']),'2025':any(norm(o['text'])=='2025' for o in s['options']),'2026':any(norm(o['text'])=='2026' for o in s['options'])})
    return {'selects':result,'controls':controls(page),'tables':page.locator('table,[role=table],[role=grid]').count()}
def schemas(data):
    # Somente cabeçalhos, extensões e tamanhos; nenhuma linha de remuneração/CPF.
    out=[]
    def inspect_head(buf):
        try: txt=buf.decode('utf-8-sig')
        except UnicodeDecodeError: txt=buf.decode('cp1252',errors='replace')
        lines=txt.splitlines()
        if not lines: return []
        try: dialect=csv.Sniffer().sniff('\n'.join(lines[:8]),delimiters=';,\t|')
        except csv.Error: return []
        try: row=next(csv.reader([lines[0]],dialect))
        except (csv.Error,StopIteration): return []
        # Se não houver cabeçalhos textuais inequívocos, não revelar a primeira linha.
        if len(row)<2 or not all(re.fullmatch(r'[\wÀ-ÿ ._()/\-]{1,80}',x.strip()) and re.search(r'[A-Za-zÀ-ÿ]',x) and not re.search(r'\d{4,}',x) for x in row): return []
        keywords=('valor','data','nome','municip','entidade','credor','empenho','diaria','codigo','exercicio','pagamento','cnpj','cpf','cargo','orgao','tipo','beneficiario')
        if not any(any(k in norm(x) for k in keywords) for x in row): return []
        return [clean(x) for x in row]
    if zipfile.is_zipfile(data):
        with zipfile.ZipFile(data) as z:
            for i in z.infolist()[:80]:
                if i.is_dir(): continue
                suffix=Path(i.filename).suffix.lower()
                e={'extension':suffix,'bytes':i.file_size}
                if suffix in ('.csv','.txt','.tsv'):
                    with z.open(i) as f: e['columns']=inspect_head(f.read(12000))
                out.append(e)
    else:
        with open(data,'rb') as f: out.append({'extension':Path(data).suffix,'columns':inspect_head(f.read(12000))})
    return out
# Extrator de dados legislativos públicos: não depende de tabelas HTML.
# Não publica nem usa dados de remuneração; só nomes do cadastro parlamentar e números.
from html import unescape
from collections import Counter

def label(s):
    if not isinstance(s,str): return ''
    s=unescape(re.sub(r'<[^>]*>',' ',s))
    s=' '.join(s.split())
    if len(s)>220 or re.search(r'\b\d{5,}\b|[\w.+-]+@[\w.-]+\.[a-zA-Z]+|https?://',s):return ''
    return s

def cell(v):
    if isinstance(v,dict):
        for key in ('value','v','text','label','content','formattedValue'):
            if key in v and isinstance(v[key],(str,int,float,type(None))):return v[key]
        return None
    return v if isinstance(v,(str,int,float,type(None))) and not isinstance(v,bool) else None

def row_cells(row):
    if isinstance(row,list):return [cell(x) for x in row]
    if isinstance(row,dict) and isinstance(row.get('data'),list):
        return [cell(x) for x in row['data']]
    if isinstance(row,dict) and isinstance(row.get('cells'),list):return [cell(x) for x in row['cells']]
    return None

def row_name(v, roster):
    if not isinstance(v,str):return None
    s=norm(label(v)); matches=roster.get(s)
    if matches:return matches
    # Partido pode aparecer entre parênteses. Não deduzir sobrenomes ou apelidos.
    s=norm(re.sub(r'\s*\([A-Za-zÀ-ÿ .+-]{1,25}\)\s*$','',label(v)))
    return roster.get(s)

def count_cell(v):
    if isinstance(v,bool) or v is None:return None
    if isinstance(v,int):return v if 0<=v<=100000 else None
    if isinstance(v,float):return int(v) if v.is_integer() and 0<=v<=100000 else None
    if not isinstance(v,str):return None
    v=v.strip()
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+',v):v=v.replace('.','')
    if re.fullmatch(r'\d{1,6}',v) and int(v)<=100000:return int(v)
    return None

def chart_evidence(obj, roster):
    """Extrai linhas reconhecidas em matrizes e sheets (incluindo orientação transposta).
    Cabeçalhos e contexto são evidências, não classificação automática de indicador/período.
    """
    out=[]; seen=set(); stats=Counter(); titles=[]
    def context_labels(x):
        return [t for k in ('title','name','label','caption','text','description','chart_type','type') if (t:=label(x.get(k)))]
    def emit(matrix,path,ctx):
        if not 2<=len(matrix)<=600:return
        if not all(isinstance(r,list) and 1<=len(r)<=100 for r in matrix):return
        orientations=[('linhas',matrix)]
        if len({len(r) for r in matrix})==1 and len(matrix[0])>=2:
            orientations.append(('colunas',[list(r) for r in zip(*matrix)]))
        for orient,rows in orientations:
            possible=Counter(i for r in rows for i,v in enumerate(r) if row_name(v,roster))
            if not possible:continue
            for idx,n in possible.items():
                if n<2:continue
                hits=[]; header=[]
                for r in rows[:4]:
                    if idx<len(r) and row_name(r[idx],roster):break
                    header.append([label(x) if isinstance(x,str) else count_cell(x) for x in r])
                for r in rows:
                    if idx>=len(r):continue
                    pid=row_name(r[idx],roster)
                    if not pid:continue
                    vals={str(j):v for j,x in enumerate(r) if j!=idx and (v:=count_cell(x)) is not None}
                    if vals:hits.append({'id':pid,'values_by_column':vals})
                if len(hits)<2:continue
                fp=json.dumps([header,idx,hits],ensure_ascii=False,sort_keys=True)
                if fp in seen:continue
                seen.add(fp)
                out.append({'path':path,'orientation':orient,'context':ctx[-16:],'headers':header,'name_column':idx,'rows':hits})
    def walk(x,path='root',ctx=(),depth=0):
        if depth>35 or len(out)>=300:return
        if isinstance(x,dict):
            stats['objects']+=1
            local=context_labels(x); nxt=tuple(ctx)+tuple(local)
            for t in local:
                if re.search(r'projeto|requerimento|informa[cç][aã]o|vereador|202[56]|semestre|proposi[cç]',t,re.I) and t not in titles and len(titles)<160:titles.append(t)
            if isinstance(x.get('rows'),list):
                hdr=x.get('header',x.get('headers',[])); rows=[]
                for raw in x['rows']:
                    r=row_cells(raw)
                    if r is None:continue
                    if isinstance(raw,dict) and isinstance(raw.get('header'),str) and raw['header'] and raw['header'] not in r:
                        # Header separado pode ser o rótulo da linha.
                        r=[raw['header']]+r
                    rows.append(r)
                if isinstance(hdr,list) and hdr:
                    head=[cell(z) for z in hdr]
                    if rows and len(head)+1==len(rows[0]):head=['']+head
                    rows=[head]+rows
                emit(rows,path+'.rows',list(nxt))
            for k,v in x.items():
                if isinstance(v,(dict,list)):
                    # Não gravar dados de identidade/conta, credenciais ou propriedades externas.
                    if re.search(r'token|secret|password|credential|cookie|user_id|team_user',str(k),re.I):continue
                    k2=k if isinstance(k,str) and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9-]{0,55}',k) else 'key'
                    walk(v,path+'.'+k2,nxt,depth+1)
        elif isinstance(x,list):
            stats['arrays']+=1
            if 2<=len(x)<=600:
                mat=[row_cells(r) for r in x]
                if all(r is not None for r in mat):emit(mat,path,list(ctx))
            for i,v in enumerate(x[:1500]):
                if isinstance(v,(dict,list)):walk(v,f'{path}[{i}]',ctx,depth+1)
    walk(obj)
    return {'charts_with_roster':out,'matched_chart_count':len(out),'matched_people':len({r['id'] for c in out for r in c['rows']}),'public_context_labels':titles,'structure_counts':dict(stats)}

Path("reports").mkdir(parents=True, exist_ok=True)
print("DIAGNOSTICO_INICIADO", flush=True)
report={}
base=json.loads(Path('data/base.json').read_text(encoding='utf-8'))
roster={norm(p['name']):p['id'] for p in base['people']}
sources={
  'tce_download':'https://pit.tce.pr.gov.br/Dados/DadosConsulta/Consulta',
  'tce_diarias':'https://pit.tce.pr.gov.br/Diarias',
  'payroll':'https://cmcuritiba.eloweb.net/portaltransparencia/1/servidores',
  'betha':'https://transparencia.betha.cloud/',
  'painel_2025':'https://infogram.com/54e229cd-2665-48cf-8933-a0641a7f2cb0',
  'painel_2026':'https://e.infogram.com/9fdfe2f1-3fa7-4b94-93d4-35395d20ed25?embed_type=responsive_iframe&src=embed'
}
allowed={urlsplit(u).hostname for u in sources.values()}|{'e.infogram.com','infogram.com','www.infogram.com'}
with sync_playwright() as p:
    browser=p.chromium.launch()
    for name,url in sources.items():
        page=browser.new_page(locale='pt-BR',accept_downloads=True)
        r={}; report[name]=r
        try:
            res=page.goto(url,wait_until='domcontentloaded',timeout=35000)
            page.wait_for_timeout(6500)
            r['http']=res.status if res else None
            r['host']=urlsplit(page.url).hostname
            if r['host'] not in allowed: r['state']='destino nao reconhecido'; continue
            if blocked(page): r['state']='verificacao de acesso, nao contornada'; continue
            r['before']=structure(page)
            if name=='tce_download':
                r['selected_curitiba']=select_exact(page,'Curitiba')
                page.wait_for_timeout(1500)
                r['selected_2025']=select_exact(page,'2025')
                if r['selected_curitiba'] and r['selected_2025']:
                    loc=page.get_by_text(re.compile(r'^\s*Pesquisar\s*$',re.I),exact=True)
                    visible=[loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]
                    if len(visible)==1:
                        visible[0].click(timeout=6000)
                        page.wait_for_timeout(6500)
                        if blocked(page): r['state']='verificacao de acesso, nao contornada'; continue
                        page.wait_for_timeout(12000)
                        r['after']=structure(page)
                        r['result_links']=page.locator('a').evaluate_all("""els => els.filter(e=>e.getClientRects().length).map(e=>({text:(e.innerText||e.title||e.getAttribute('aria-label')||'').trim(), path:(()=>{try{return new URL(e.href).pathname}catch{return ''}})()})).filter(e=>/despesa|di[aá]ria|relacionamento|download|arquivo|folha|pessoal/i.test(e.text)).slice(0,60)""")
                        r['result_links']=[{'text':clean(x['text']),'path':clean(x['path'])} for x in r['result_links'] if len(x['text'])<140]
                        # Tentar somente exportação temática explícita de diárias, após filtros confirmados.
                        links=page.get_by_role('link',name=re.compile(r'^\s*(?:download\s+de\s+)?di[aá]rias(?:\s*\([^)]*\))?\s*$',re.I))
                        valid=[links.nth(i) for i in range(links.count()) if links.nth(i).is_visible()]
                        if len(valid)==1:
                            href=valid[0].evaluate('(a)=>a.href')
                            if urlsplit(href).hostname=='pit.tce.pr.gov.br' and urlsplit(href).scheme=='https' and '/Diarias' not in urlsplit(href).path:
                                try:
                                    with page.expect_download(timeout=20000) as d: valid[0].click(timeout=5000)
                                    dl=d.value
                                    f=Path(dl.path())
                                    try:
                                        r['download']={'extension':Path(dl.suggested_filename).suffix.lower(),'bytes':f.stat().st_size}
                                        if f.stat().st_size<=40_000_000: r['download']['schema']=schemas(f)
                                    finally: dl.delete()
                                except Exception as e: r['download_status']=type(e).__name__
                    else: r['search_status']='botao pesquisar nao identificado unicamente'
            if name.startswith('painel'):
                r['frames']=[]
                r['legislative_evidence']=[]
                for f in page.frames[:20]:
                    if urlsplit(f.url).hostname not in allowed: continue
                    try:
                        r['frames'].append(f.evaluate('''() => ({svg:document.querySelectorAll('svg').length,canvas:document.querySelectorAll('canvas').length,table:document.querySelectorAll('table,[role=table]').length,infographicData:!!window.infographicData, dataKeys:window.infographicData && typeof window.infographicData==='object'?Object.keys(window.infographicData).slice(0,40).filter(k=>/^[a-zA-Z_]{1,50}$/.test(k)):[],scriptMarkers:Array.from(document.scripts).filter(s=>!s.src).map(s=>['infographicData','__NEXT_DATA__','__INITIAL_STATE__','chartData'].filter(k=>s.textContent.includes(k))).flat()})'''))
                        obj=f.evaluate("() => window.infographicData || null")
                        if isinstance(obj,str):
                            try:obj=json.loads(obj)
                            except ValueError:obj=None
                        if isinstance(obj,(dict,list)):
                            evidence=chart_evidence(obj,roster)
                            r['legislative_evidence'].append(evidence)
                    except Exception as e:
                        r.setdefault('frame_errors',[]).append(type(e).__name__)
                r['matched_charts']=sum(x['matched_chart_count'] for x in r['legislative_evidence'])
            r['state']='inspecionado' 
        except Exception as e:
            r['state']='erro';r['error_type']=type(e).__name__
        finally:
            page.close()
            print(name, r.get('state'), 'matched_charts=',r.get('matched_charts',0),flush=True)
    browser.close()
Path('reports/diagnostico.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
assert set(report) == set(sources), "Diagnostico incompleto"
print("EXTRACAO_LEGISLATIVA_CONCLUIDA: " + str(sum(r.get("matched_charts",0) for r in report.values())) + " matrizes reconhecidas", flush=True)
print("DIAGNOSTICO_CONCLUIDO: " + str(len(report)) + " fontes verificadas (nao implica coleta bem-sucedida)", flush=True)
