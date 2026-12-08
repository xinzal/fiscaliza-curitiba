"""Build estático sem dependências. Entradas normalizadas e revisadas, sem inferir zero."""
import csv, json, re, math, html
from pathlib import Path
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]
FIELDS={'cost','salary','staff','travel','travel_processes','projects','approved','attendance','information','city','other'}
MONEY={'cost','salary','staff','travel'}
PERIODS={'2025','2026-S1','2026-JAN-NOV','2026'}

def safe_url(s):
    u=urlparse(s); return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password

def number(s,k):
    try: v=Decimal(s)
    except InvalidOperation: raise ValueError(f'Número inválido: {s}')
    if not v.is_finite() or v<0 or (k=='attendance' and v>100): raise ValueError(f'Valor fora dos limites: {k}')
    if k not in MONEY|{'attendance'} and v!=v.to_integral_value(): raise ValueError('Contagem deve ser inteira')
    if k in MONEY and v!=v.quantize(Decimal('.01')): raise ValueError('Valor monetário deve ter até dois decimais')
    if v>10**12: raise ValueError('Valor excede limite técnico')
    return int(v) if v==v.to_integral_value() else float(v)

def assemble(root=ROOT):
    d=json.loads((root/'data/base.json').read_text()); ids={p['id'] for p in d['people']}; assert len(ids)==len(d['people'])
    assert all(safe_url(s['url']) for s in d['sources'].values())
    for p in d['people']:
        assert p['status'] in {'active','former','licensed'}
        for k in FIELDS:
            v=p.get(k)
            if v is not None: number(str(v),k)
    records={}; seen=set()
    for f in sorted((root/'data/imports').glob('*.csv')):
        with f.open(encoding='utf-8-sig',newline='') as inp:
            for row in csv.DictReader(inp):
                pid,k,period=row['vereador_id'],row['indicador'],row['periodo']; key=(pid,k,period)
                if pid not in ids or k not in FIELDS or period not in PERIODS or key in seen: raise ValueError(f'Registro inválido ou duplicado: {key}')
                if row['revisado']!='sim' or not safe_url(row['fonte']) or not row['criterio'].strip() or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',row['data_coleta']): raise ValueError(f'Proveniência insuficiente: {key}')
                if row['cobertura'] not in {'completa','parcial'}: raise ValueError('Cobertura inválida')
                v=number(row['valor'],k); seen.add(key); records[key]={'id':pid,'field':k,'period':period,'value':v,'source':row['fonte'],'criterion':row['criterio'],'collected':row['data_coleta'],'coverage':row['cobertura']}
    seen_evidence=set()
    for e in d.get('evidencias',[]):
        key=(e['id'],e['kind'],e['code'],e['period'],e['title'],e['result'])
        if e['id'] not in ids or e['period'] not in PERIODS or e['kind'] not in {'project','information','vote','amendment','request'} or not safe_url(e['source']) or not e['title'].strip() or key in seen_evidence: raise ValueError(f'Evidência inválida ou duplicada: {key}')
        seen_evidence.add(key)
    # Conciliação com o universo declarado pela Controladoria.
    from collections import Counter
    audit=d.get('diarias_auditadas',[])
    if len(audit)!=30 or len({(x['periodo'],x['analise']) for x in audit})!=30 or len({x['processo'] for x in audit})!=30 or Counter(x['periodo'] for x in audit)!=Counter({'2025':25,'2026-S1':5}):
        raise ValueError('Anexo de diárias incompleto ou duplicado')
    if any(x['vereador_id'] not in ids or not safe_url(x['fonte']) or x['valor_reais'] is not None for x in audit):
        raise ValueError('Registro de diárias inválido')
    counts=Counter((x['vereador_id'],x['periodo']) for x in audit)
    if any(records.get((pid,'travel_processes',period),{}).get('value')!=counts[pid,period] for pid in ids for period in {'2025','2026-S1'}):
        raise ValueError('Contagem de diárias não reconciliada')
    # A coleta automática tem proveniência própria e não equivale a revisão humana.
    # Registros manuais revisados têm precedência; a automação preenche lacunas.
    auto=root/'data/automatic.json'
    if auto.exists():
        from collect_public import safe as auto_safe
        auto_seen=set()
        for r in json.loads(auto.read_text()):
            key=(r['id'],r['field'],r['period'])
            if key in auto_seen or r['id'] not in ids or r['field'] not in {'salary','staff','travel','projects','approved','information','city','other'} or r['period'] not in PERIODS:
                raise ValueError(f'Registro automático inválido: {key}')
            if r['coverage']!='parcial' or not auto_safe(r['source']) or not r['criterion'].strip() or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['collected']):
                raise ValueError(f'Proveniência automática inválida: {key}')
            r['value']=number(str(r['value']),r['field']); auto_seen.add(key)
            if key not in records: records[key]=r
    # Apenas projetos conciliados do coletor novo podem atualizar a fotografia revisada.
    panel=root/'data/painel_automatico.json'
    if panel.exists():
        from refresh_panels import SOURCES
        used=set()
        for r in json.loads(panel.read_text()):
            key=(r['id'],r['field'],r['period'])
            if key in used or r['id'] not in ids or r['field']!='projects' or r['period'] not in {'2025','2026-JAN-NOV','2026'} or r['coverage']!='parcial' or r['source']!=SOURCES[r['period'][:4]] or not r['criterion'].strip() or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['collected']):
                raise ValueError(f'Registro de painel automático inválido: {key}')
            r['value']=number(str(r['value']),'projects'); used.add(key)
            if key in records and records[key]['value']>r['value']:
                raise ValueError('Painel automático reduziria valor anterior')
            records[key]=r
        if used:
            d['source_status']['activity']={'state':'extração parcial automatizada','note':'Projetos individuais conciliados com meses e período do painel; demais indicadores mantêm a cobertura declarada.'}
    req=root/'data/requerimentos_automaticos.json'
    if req.exists():
        from refresh_requests import FIELDS as REQ_FIELDS
        from refresh_panels import SOURCES
        used=set()
        for r in json.loads(req.read_text()):
            k=(r['id'],r['field'],r['period'])
            if k in used or r['id'] not in ids or r['field'] not in REQ_FIELDS or r['period'] not in {'2025','2026-JAN-NOV','2026'} or r['coverage']!='parcial' or r['source']!=SOURCES[r['period'][:4]] or not r['criterion'].strip() or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['collected']):raise ValueError('Registro de requerimento inválido')
            r['value']=number(str(r['value']),r['field']);used.add(k)
            if k in records and records[k]['value']>r['value']:raise ValueError('Registro reduziria valor anterior')
            records[k]=r
    snapshot=root/'data/tce_camara.json'
    if snapshot.exists():
        from tce_camara import reconciled_records
        d['tce_camara']=json.loads(snapshot.read_text())
        for yr, snap in d['tce_camara'].items():
            if yr not in {'2025','2026'} or snap['year']!=yr or snap['source']!=f'https://pit.tce.pr.gov.br/Arquivos/{yr}/{yr}_410690_Despesa.zip':raise ValueError('Fotografia TCE inválida')
            for r in reconciled_records(snap,d):
                k=(r['id'],r['field'],r['period'])
                r['collected']=snap.get('collected','2026-12-07')
                records[k]=r
    snapshot=root/'data/servidores_snapshot.json'
    if snapshot.exists():
        from servidores_view import load
        d['servidores_snapshot']=load(snapshot)
    folha=root/'data/folhas_mensais.json'
    if folha.exists():
        from folha_view import load as load_folha
        d['folhas_mensais']=load_folha(folha)
    tr=root/'data/transferencias.json'
    if tr.exists(): d['transferencias']=json.loads(tr.read_text())
    d['records']=list(records.values())
    status=root/'data/source_status.json'
    if status.exists(): d['source_status'].update(json.loads(status.read_text()))
    return d

def build(root=ROOT):
    d=assemble(root); template=(root/'template.html').read_text(); encoded=json.dumps(d,ensure_ascii=False).replace('<','\\u003c'); page,n=re.subn(r'(<script id="data" type="application/json">).*?(</script>)',lambda m:m[1]+encoded+m[2],template,count=1,flags=re.S); assert n==1
    public=root/'public'; public.mkdir(exist_ok=True)
    if d.get('servidores_snapshot'):
        from servidores_view import panel
        page=page.replace('<!--GABINETES_SNAPSHOT-->',panel(d['servidores_snapshot'],d['people']))
        with (public/'gabinetes.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=['id','name','remuneracao_centavos','assessores','chefia','equipe','equipe_centavos','outros_vinculos','emitido','source']
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows({**r,'emitido':d['servidores_snapshot']['emitido'],'source':d['servidores_snapshot']['source']} for r in d['servidores_snapshot']['gabinetes'])
    if d.get('folhas_mensais'):
        from folha_view import panel as folha_panel
        page=page.replace('<!--FOLHA_MENSAL-->',folha_panel(d['folhas_mensais'],d['people'],d.get('transferencias',[])))
        with (public/'folha-mensal.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=['competencia','id','name','salario_bruto','salario_liquido','equipe_bruto','equipe_liquido','equipe','assessoria_bruto','assessoria_liquido','assessoria','source']
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({**r,'competencia':k,'source':s['source']} for k,s in sorted(d['folhas_mensais'].items()) for r in s['gabinetes'])
    (public/'index.html').write_text(page); (public/'dados.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n'); (public/'404.html').write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Página não encontrada</title><h1>Página não encontrada</h1><a href="/">Voltar ao Fiscaliza Curitiba</a>')
    (public/'robots.txt').write_text('User-agent: *\nAllow: /\n')
    with (public/'diarias-auditadas.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(d['diarias_auditadas'][0]));w.writeheader();w.writerows(d['diarias_auditadas'])
    # Perfis indexáveis, sem depender de JS. Link para exploração no painel principal.
    for p in d['people']:
        if not re.fullmatch(r'[a-z0-9-]+',p['id']): raise ValueError('ID inválido')
        dest=public/'vereadores'/p['id']; dest.mkdir(parents=True,exist_ok=True); name=html.escape(p['name']); party=html.escape(p.get('party') or 'Não informado'); rows=[]
        labels={'cost':'Gastos atribuíveis','salary':'Subsídio pago','staff':'Folha de gabinete','travel':'Diárias (valor pago)','travel_processes':'Processos de diárias no relatório anual','projects':'Projetos apresentados','approved':'Projetos aprovados','attendance':'Presença física','information':'Pedidos de informação','city':'Requerimentos à Prefeitura','other':'Requerimentos a outros órgãos'}
        def esc(v): return html.escape(str(v),quote=True)
        def lnk(url,label='Fonte oficial'): return f'<a href="{esc(url)}" rel="noopener noreferrer">{esc(label)} ↗</a>'
        stats=[]; freq=[]; evidence=[]; votes=[]
        snapshot=d.get('servidores_snapshot',{}); sr=next((r for r in snapshot.get('gabinetes',[]) if r['id']==p['id']),None)
        if sr:
            from servidores_view import profile_text
            stats.append(f'<li><b>Remuneração e equipe no cadastro de servidores</b><br>{esc(profile_text(snapshot,sr))} · {lnk(snapshot["source"])} · <a href="../../index.html#gabinetes">Comparar gabinetes</a></li>')
        for month,s in sorted(d.get('folhas_mensais',{}).items(),reverse=True):
            row=next((r for r in s['gabinetes'] if r['id']==p['id']),None)
            if row:
                from folha_view import profile_text as folha_text
                stats.append(f'<li><b>Folha mensal oficial</b><br>{esc(folha_text(s,row))} · {lnk(s["source"])} · <a href="../../index.html#folha-mensal">Comparar folha mensal</a></li>')
        for r in d['records']:
            if r['id']==p['id']: stats.append(f'<li><b>{esc(labels[r["field"]])} · {esc(r["period"])}</b><br>{esc(r["value"])} ({esc(r["coverage"])})<br><small>{esc(r["criterion"])} · {lnk(r["source"])}</small></li>')
        for k,label in [('city','Requerimentos à Prefeitura'),('other','Requerimentos a outros órgãos')]:
            if p.get(k) is not None and not any(r['id']==p['id'] and r['field']==k and r['period']=='2025' for r in d['records']): stats.append(f'<li><b>{label} · 2025</b><br>{p[k]} (destaque parcial) · {lnk(d["sources"]["requests"]["url"])}</li>')
        for r in sorted(d.get('frequencia_documental',[]),key=lambda r:r['periodo']):
            if r['vereador_id']==p['id']:
                vals=[r.get(k) for k in ('presenca_mais_faltas_justificadas','faltas_descontadas','licenca')]
                a,b,c=[str(v) if v is not None else 'não disponível' for v in vals]
                freq.append(f'<li><b>{esc(r["periodo"])}</b><br>{a} presenças + faltas justificadas; {b} faltas descontadas; {c} licença.<br><small>{lnk(r["fonte"],"Relatório")} {esc(r.get("observacao", ""))}</small></li>')
        for e in d.get('evidencias',[]):
            if e['id']==p['id']:
                item=f'<li><small>{esc(e["period"])} · {esc(e["code"])}</small><br><b>{esc(e["title"])}</b><br>{esc(e["result"])}<br>{lnk(e["source"])}</li>'
                (votes if e['kind']=='vote' else evidence).append(item)
        def trip_payment(x):
            v=d.get('tce_camara',{}).get(x['periodo'][:4],{}).get('pagamentos_conciliados',{}).get(x['processo'])
            return 'Valor conciliado: R$ '+str(v).replace('.',',') if v is not None else 'Valor pago não extraído'
        trips=[f'<li><b>Processo {esc(x["processo"])}</b> · {esc(x["inicio"])} a {esc(x["fim"])}<br>Período: {esc(x["periodo"])} · Empenho: {esc(x["empenho"])} · Boletim: {esc(x["boletim"])}<br>{lnk(x["fonte"])} · {esc(trip_payment(x))}</li>' for x in d['diarias_auditadas'] if x['vereador_id']==p['id']]
        if not trips: trips=['<li>Nenhum processo identificado nos anexos de 2025 e 2026-S1. Não significa R$ 0.</li>']
        def section(title,items,opened=False):
            return f'<details {"open" if opened else ""}><summary>{esc(title)}</summary><ul>{"".join(items) or "<li>Não há registros incorporados. Não equivale a zero.</li>"}</ul></details>'
        style='body{font:16px/1.6 Arial,sans-serif;max-width:860px;margin:24px auto;padding:16px;color:#20252b;background:#f7f9fa}*{box-sizing:border-box}a{color:#07585d;text-underline-offset:3px}h1{background:#f4a8c3;padding:18px;border:2px solid;box-shadow:4px 4px;border-radius:10px;font-size:clamp(28px,5vw,46px);line-height:1.15;overflow-wrap:anywhere}details{background:white;border:1.5px solid #cbd4d8;border-radius:10px;margin:12px 0;overflow:hidden}summary{padding:14px;font-weight:700;cursor:pointer;background:#dbe7fc}ul{padding:0 18px;list-style:none}li{border-bottom:1px solid #dce3e6;padding:12px 0;overflow-wrap:anywhere}li:last-child{border:0}small{color:#4b5660} .notice{background:#fff4cc;border-left:4px solid #ffce59;padding:12px} .cta{display:inline-block;background:#85d5d5;border:2px solid #20252b;border-radius:8px;padding:10px 14px;color:#20252b;font-weight:bold;margin:12px 0}'
        (dest/'index.html').write_text(f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name} | Fiscaliza Curitiba</title><meta name="description" content="Perfil parlamentar e indicadores públicos de {name}."><style>{style}</style><a href="../../index.html">← Fiscaliza Curitiba</a><h1>{name}</h1><p>Partido no cadastro: {party} · Legislatura 2025–2028</p><p class="notice">Dados documentais parciais. Ausência de informação não equivale a zero; não há nota geral validada.</p><a class="cta" href="../../index.html#perfil={p["id"]}">Abrir painel interativo do mandato</a>{section("Indicadores documentados",stats,True)}{section("Processos de diárias (2025 e 2026-S1)",trips)}{section("Frequência mensal",freq)}{section("Proposições e fiscalização",evidence)}{section("Votações nominais",votes)}<details><summary>Gastos e remuneração</summary><ul><li>Referência legal de 2025: R$ 20.484,93 brutos mensais para vereadores e R$ 24.147,01 para a presidência. Não representa pagamento individual. {lnk(d["sources"]["salarylaw"]["url"],"Lei 16.449/2024")}</li><li>Referência legal de 2026: R$ 21.398,56 brutos mensais para vereadores e R$ 25.086,36 para a presidência. {lnk(d["sources"]["salario2026"]["url"],"Ato da Mesa nº 1/2026")}</li><li>Consulte os pagamentos individuais na {lnk(d["sources"]["payroll"]["url"],"folha oficial")}.</li></ul></details></html>')
    print(f'Build: {len(d["people"])} perfis, {len(d["records"])} registros importados.')
if __name__=='__main__': build()
