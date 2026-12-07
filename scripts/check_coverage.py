"""Relatório de aceitação: sucesso de workflow não equivale a completude da base."""
import json
from pathlib import Path
from build import ROOT,assemble,FIELDS

def coverage(base):
    people={p['id'] for p in base['people']}; rows=base['records']; out={}
    for period in ('2025','2026-S1','2026-JAN-NOV','2026'):
        out[period]={}
        for field in sorted(FIELDS):
            values={r['id'] for r in rows if r['field']==field and r['period']==period}
            complete={r['id'] for r in rows if r['field']==field and r['period']==period and r['coverage']=='completa'}
            out[period][field]={'com_valor':len(values),'completo':len(complete),'cadastro':len(people)}
    return out
if __name__=='__main__':
    d=assemble();out=coverage(d);(ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/cobertura.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('## Cobertura efetiva dos indicadores (não confundir ausência com zero)')
    print('| Indicador | 2025 com valor | 2025 completo | 2026 jan–nov com valor | 2026 jan–nov completo |\n|---|---:|---:|---:|---:|')
    for k,r in out['2025'].items():
        s=out['2026-JAN-NOV'][k]; print(f'| {k} | {r["com_valor"]}/{r["cadastro"]} | {r["completo"]} | {s["com_valor"]}/{s["cadastro"]} | {s["completo"]} |')
    print('\n**Não é confirmação de cobertura integral do mandato. IDP indisponível até validar período de exercício e critérios.**')
    missing=[k for k in ('cost','salary','staff','travel','approved','attendance') if out['2025'][k]['com_valor']==0]
    if missing:print('::warning::Base financeira e legislativa incompleta; campos sem valores em 2025: '+', '.join(missing))
