"""Publica somente projetos individuais conciliados com o painel oficial.
Requer o diagnóstico real; não infere categorias de gráficos genéricos nem pagamentos.
O CSV revisado permanece intacto. Uma alteração validada é registrada em arquivo separado.
"""
import argparse, csv, datetime, json, re, sys
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
SOURCES={'2025':'https://infogram.com/54e229cd-2665-48cf-8933-a0641a7f2cb0','2026':'https://e.infogram.com/9fdfe2f1-3fa7-4b94-93d4-35395d20ed25?embed_type=responsive_iframe&src=embed'}
HEADER=['Vereador/Vereadora','JAN','FEV','MAR','ABR','MAIO','JUN','JUL','AGO','SET','OUT','NOV','DEZ','TOTAL']
PERIOD_MAP={('2025','31/12/2025'):('2025',12),('2026','30/11/2026'):('2026-JAN-NOV',11),('2026','31/12/2026'):('2026',12)}
TITLES={'2025':'Projetos apresentados - individual','2026':'Projetos apresentados pelos vereadores - individual'}

def project_map(root):
    result={}
    with (root/'data/imports/painel_legislativo.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['indicador']=='projects':result[r['vereador_id'],r['periodo']]=int(r['valor'])
    return result

def checked_chart(report,year,ids):
    if report.get('state')!='inspecionado' or report.get('http')!=200 or report.get('host') not in {'infogram.com','e.infogram.com','www.infogram.com'}:
        raise ValueError('painel indisponível ou destino não reconhecido')
    candidates={}
    periods=set()
    for ev in report.get('legislative_evidence',[]):
        labels=ev.get('public_context_labels',[])
        for label in labels:
            if not isinstance(label,str):continue
            match=re.search(r'período entre\s+01/01/'+year+r'\s+e\s+(\d{2}/\d{2}/'+year+r')\b',label,re.I)
            if match:periods.add(match.group(1))
        if TITLES[year] not in labels:continue
        for ch in ev.get('charts_with_roster',[]):
            if not ch.get('headers') or ch['headers'][0]!=HEADER or ch.get('name_column')!=0:continue
            if not any('Painel de Atividades Legislativas - '+year==x for x in ch.get('context',[])):continue
            fp=json.dumps(ch['rows'],sort_keys=True,ensure_ascii=False)
            candidates[fp]=ch
    if len(periods)!=1:raise ValueError('período explícito ausente ou ambíguo')
    period_end=next(iter(periods)); period,months=PERIOD_MAP.get((year,period_end),(None,None))
    if period is None:raise ValueError('novo período exige confirmação de escopo')
    if len(candidates)!=1:raise ValueError('tabela mensal individual ausente ou ambígua')
    rows=next(iter(candidates.values()))['rows']; values={}
    for r in rows:
        pid=r['id']; v=r['values_by_column']
        if pid not in ids or pid in values:raise ValueError('nome não reconhecido ou duplicado')
        if any(k not in {str(i) for i in range(1,14)} or type(n) is not int or not 0<=n<=100000 for k,n in v.items()):raise ValueError('contagem inválida')
        if '13' not in v or sum(v.get(str(i),0) for i in range(1,months+1))!=v['13'] or any(v.get(str(i),0)>0 for i in range(months+1,13)):
            raise ValueError('TOTAL não conciliado com meses do período')
        values[pid]=v['13']
    if len(values)<30:raise ValueError('cobertura insuficiente')
    return period,values

def refresh(report,root=ROOT,apply=False,today=None):
    today=today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    base=json.loads((root/'data/base.json').read_text()); ids={p['id'] for p in base['people']}
    manual=project_map(root); path=root/'data/painel_automatico.json'
    old=json.loads(path.read_text()) if path.exists() else []
    current={(r['id'],r['period']):r for r in old}
    summary={'panels':{},'new':0,'updated':0,'applied':apply,'financial':{}}
    for year in SOURCES:
        try:
            period,values=checked_chart(report.get('painel_'+year,{}),year,ids)
            # Compare com o mesmo período; no fechamento anual compare também o acumulado jan–nov.
            previous={pid:v for (pid,p),v in manual.items() if p==period or (period=='2026' and p=='2026-JAN-NOV')}
            for (pid,p),r in current.items():
                if p==period or (period=='2026' and p=='2026-JAN-NOV'):
                    previous[pid]=max(previous.get(pid,0),r['value'])
            if not previous.keys()<=values.keys():raise ValueError('nomes antes presentes desapareceram; base anterior preservada')
            if any(values[pid]<v for pid,v in previous.items()):raise ValueError('redução de contagem; requer revisão antes de publicar')
            nnew=nupdate=0
            for pid,value in values.items():
                key=(pid,period); oldv=current.get(key,{}).get('value',manual.get(key))
                if oldv==value:continue
                r={'id':pid,'field':'projects','period':period,'value':value,'source':SOURCES[year], 'criterion':'Painel oficial: projetos apresentados individualmente; TOTAL conciliado com as colunas mensais, período explícito. Coautorias não necessariamente incluídas. Cobertura parcial dos nomes reconhecidos.','collected':today,'coverage':'parcial'}
                current[key]=r
                if oldv is None:nnew+=1
                else:nupdate+=1
            summary['new']+=nnew;summary['updated']+=nupdate
            summary['panels'][year]={'state':'validado','period':period,'recognized':len(values),'new':nnew,'updated':nupdate}
        except (ValueError,KeyError,TypeError) as e:
            summary['panels'][year]={'state':'preservado; revisão necessária','reason':str(e)[:200]}
    for name,info in report.get('tce_download',{}).get('direct_downloads',{}).items():
        summary['financial'][name]={'state':info.get('state','desconhecido'),'members':[{k:m[k] for k in ('extension','bytes','columns','scanned_rows','roster_matches','chamber_matches','scan_partial','state') if k in m} for m in info.get('members',[])]}
    if apply and (summary['new'] or summary['updated']):
        temp=path.with_suffix('.tmp');temp.write_text(json.dumps(sorted(current.values(),key=lambda r:(r['period'],r['id'])),ensure_ascii=False,indent=2)+'\n');temp.replace(path)
    return summary

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');ap.add_argument('--report',type=Path,default=ROOT/'reports/diagnostico.json');args=ap.parse_args()
    report=json.loads(args.report.read_text());out=refresh(report,apply=args.apply)
    (ROOT/'reports/atualizacao.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('# Atualização de projetos individuais\n')
    for year,s in out['panels'].items():print(f'- **{year}:** {s["state"]}; {s.get("recognized",0)} perfis; {s.get("reason","")}')
    print(f'\nNovos indicadores: **{out["new"]}** · Valores atualizados: **{out["updated"]}** · Publicação autorizada: {args.apply}.')
    print('\nOs requerimentos de 2025 revisados são preservados; gráficos sem rótulo local inequívoco ainda não são publicados automaticamente. Valores financeiros não são publicados por este diagnóstico.')
    for k,v in out['financial'].items():print(f'- TCE {Path(k).name}: {v["state"]}; {len(v["members"])} arquivos internos.')
    if not any(x['state']=='validado' for x in out['panels'].values()):sys.exit(2)
if __name__=='__main__':main()
