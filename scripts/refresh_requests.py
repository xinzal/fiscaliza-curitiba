"""Atualiza requerimentos e aprovações quando a categoria é inequívoca.
O relatório real #4 contém gráficos genéricos: não associar pela ordem ou magnitude.
A fotografia de 2025 revisada fornece uma âncora exata; alterações sem identificação
local inequívoca são preservadas para revisão, não publicadas com rótulo adivinhado.
"""
import csv,json,re,datetime
from pathlib import Path
from collections import defaultdict
from refresh_panels import SOURCES, PERIOD_MAP
from collect_public import norm
from build import ROOT

LABELS={
 'requerimentos a prefeitura':'city','requerimentos a prefeitura de curitiba':'city',
 'requerimentos a outros orgaos':'other',
 'pedidos de informacao a prefeitura':'information','pedidos de informacoes a prefeitura':'information',
 'projetos aprovados':'approved','projetos de lei aprovados':'approved',
}
FIELDS=set(LABELS.values())

def manual_rows(root):
    with (root/'data/imports/painel_legislativo.csv').open(encoding='utf-8-sig') as f:
        return {(r['vereador_id'],r['indicador'],r['periodo']):int(r['valor']) for r in csv.DictReader(f) if r['indicador'] in FIELDS}

def panel_period(panel,year):
    if panel.get('state')!='inspecionado' or panel.get('http')!=200 or panel.get('host') not in {'infogram.com','e.infogram.com','www.infogram.com'}:raise ValueError('fonte indisponivel')
    dates={m.group(1) for e in panel.get('legislative_evidence',[]) for l in e.get('public_context_labels',[]) if isinstance(l,str) and (m:=re.search(r'período entre\s+01/01/'+year+r'\s+e\s+(\d{2}/\d{2}/'+year+r')\b',l,re.I))}
    if len(dates)!=1 or (year,next(iter(dates))) not in PERIOD_MAP:raise ValueError('periodo nao confirmado')
    return PERIOD_MAP[year,next(iter(dates))][0]

def chart_values(chart,ids):
    head=chart.get('headers',[])
    if not head or len(head[0])!=2 or chart.get('name_column')!=0:return None
    if norm(head[0][0]) not in {'iniciativa','vereador vereadora','vereador','autor','autores'}:return None
    vals={}
    for row in chart.get('rows',[]):
        pid=row.get('id'); v=row.get('values_by_column',{})
        if pid not in ids or pid in vals or set(v)!={'1'} or type(v['1']) is not int or not 0<=v['1']<=100000:return None
        vals[pid]=v['1']
    if len(vals)<5:return None
    local={LABELS[norm(t)] for t in chart.get('context',[])+[head[0][1]] if norm(t) in LABELS}
    return vals,local

def refresh_requests(report,root=ROOT,apply=False):
    base=json.loads((root/'data/base.json').read_text());ids={p['id'] for p in base['people']}
    manual=manual_rows(root); path=root/'data/requerimentos_automaticos.json';old=json.loads(path.read_text()) if path.exists() else []
    existing={(r['id'],r['field'],r['period']):r for r in old}; changes=0; states={}; today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    for year in SOURCES:
        try:period=panel_period(report.get('painel_'+year,{}),year)
        except ValueError as e:states[year]={'state':str(e)};continue
        maps=defaultdict(dict)
        for ev in report['painel_'+year].get('legislative_evidence',[]):
            for ch in ev.get('charts_with_roster',[]):
                item=chart_values(ch,ids)
                if item is None:continue
                vals,local=item
                # Replay real: exact agreement with at least 25 previously reviewed names, no mismatches.
                # No automatic inference for new period or changed anonymous charts.
                if not local and year=='2025':
                    for k in FIELDS:
                        known={pid:v for (pid,f,p),v in manual.items() if f==k and p==period}
                        overlap=known.keys()&vals.keys()
                        if len(overlap)>=25 and all(known[pid]==vals[pid] for pid in overlap) and vals.keys()<=known.keys():local.add(k)
                if len(local)==1:maps[next(iter(local))][json.dumps(vals,sort_keys=True)]=vals
        states[year]={}
        for k in sorted(FIELDS):
            variants=maps[k]
            if len(variants)!=1:states[year][k]={'state':'categoria nao identificada unicamente'};continue
            vals=next(iter(variants.values()))
            known={pid:v for (pid,f,p),v in manual.items() if f==k and p==period}
            for (pid,f,p),r in existing.items():
                if f==k and p==period:known[pid]=r['value']
            # Anonymous 2025 chart may omit names already reviewed in a different source; preserve them.
            if any(pid in vals and vals[pid]<v for pid,v in known.items()):states[year][k]={'state':'redução exige revisão'};continue
            n=0
            for pid,v in vals.items():
                if known.get(pid)==v:continue
                existing[pid,k,period]={'id':pid,'field':k,'period':period,'value':v,'source':SOURCES[year],'criterion':'Contagem do painel oficial, categoria explicitamente identificada no gráfico; cobertura dos nomes reconhecidos.','collected':today,'coverage':'parcial'};n+=1
            changes+=n;states[year][k]={'state':'validado','recognized':len(vals),'changed':n}
    if apply and changes:
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(sorted(existing.values(),key=lambda r:(r['period'],r['field'],r['id'])),ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
    return {'states':states,'changes':changes,'applied':apply}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');a=ap.parse_args();report=json.loads((ROOT/'reports/diagnostico.json').read_text());result=refresh_requests(report,apply=a.apply)
    (ROOT/'reports/requerimentos.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('## Requerimentos e aprovações')
    for y,states in result['states'].items():print(f'- {y}: {json.dumps(states,ensure_ascii=False)}')
    print(f'- Novos/alterados: {result["changes"]}')
