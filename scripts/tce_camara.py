"""Universo de diárias de agentes políticos e totais contábeis por natureza.
Somente dados agregados ou de titulares de mandato; sem nomes de terceiros.
"""
import json, re, zipfile, hashlib, datetime
from collections import defaultdict, Counter
from decimal import Decimal
from pathlib import Path
from tce_finance import xml_rows, key, ORG
from tce_simam import CIVIL, money
from collect_public import record

LABELS={'subsidio':'Subsídios mensais dos vereadores e presidente','decimo':'13º dos vereadores e presidente','comissionados':'Vencimentos dos comissionados (Câmara inteira)','passagens':'Passagens nacionais e internacionais (Câmara inteira)','hospedagem':'Hospedagens (Câmara inteira)','diarias':'Diárias de agentes políticos'}

def classify(r):
    e=r.get('cdElemento'); k=key(r.get('dsDesdobramento',''))
    if e=='14' and k=='agentespoliticos':return 'diarias'
    if e=='11' and k=='subsidiosdosvereadoresepresidentedacamara':return 'subsidio'
    if e=='11' and k=='13osalariovereadoresepresidentedacamara':return 'decimo'
    if e=='11' and k=='vencimentocomissionadosnaoocupantesdecargoefetivo':return 'comissionados'
    if e=='33' and k in {'passagensparaopais','passagensparaoexterior'}:return 'passagens'
    if e=='39' and k=='hospedagens':return 'hospedagem'


def scan(path,year,base):
    year=str(year); names=defaultdict(set)
    for p in base['people']:
        names[key(p['name'])].add(p['id'])
        if p['id'] in CIVIL:names[key(CIVIL[p['id']])].add(p['id'])
    rows={}; seen=set(); duplicates=set(); counts=Counter(); refs=set(); by_person=Counter(); unknown=0
    with zipfile.ZipFile(path) as z:
        members=[i for i in z.infolist() if re.fullmatch(year+r'_410690_Empenho(?:_\d+)?\.xml',Path(i.filename).name)]
        if not members or sum(i.file_size for i in members)>350_000_000:raise ValueError('empenhos ausentes ou limite excedido')
        for i in members:
            with z.open(i) as f:
                for _,r in xml_rows(f):
                    rid=r.get('idEmpenho'); chamber=key(r.get('nmEntidade','')) in ORG
                    if rid in seen:duplicates.add(rid)
                    seen.add(rid)
                    if not chamber:continue
                    counts['camara']+=1
                    if r.get('nrAnoEmpenho')!=year:continue
                    category=classify(r)
                    if not category:continue
                    if not rid:raise ValueError('empenho sem ID')
                    try:v=money(r['vlPagamento']) if r.get('vlPagamento') else None
                    except ValueError:raise ValueError('valor de controle ilegível')
                    rows[rid]=(category,v)
                    if category=='diarias':
                        ids=names.get(key(r.get('nmCredor','')),set()); ref=r.get('nrEmpenho','')
                        if len(ids)!=1 or not ref.isdigit():unknown+=1;continue
                        pid=next(iter(ids)); refs.add((pid,int(ref)));by_person[pid]+=1
    if not counts['camara'] or duplicates.intersection(rows):raise ValueError('entidade ausente ou IDs duplicados')
    totals={}
    for category,label in LABELS.items():
        vs=[v for c,v in rows.values() if c==category]
        if vs:totals[category]={'label':label,'valor':str(sum((v for v in vs if v is not None),Decimal(0))),'empenhos':len(vs),'sem_campo_pagamento':sum(v is None for v in vs)}
    expected=set()
    for t in base['diarias_auditadas']:
        if t['periodo']!=year:continue
        for n,y in re.findall(r'(\d+)\s*/\s*(\d{4})',t['empenho']):
            if y==year:expected.add((t['vereador_id'],int(n)))
    complete=bool(expected and unknown==0 and refs==expected and len(refs)==sum(by_person.values()))
    return {'year':year,'source':f'https://pit.tce.pr.gov.br/Arquivos/{year}/{year}_410690_Despesa.zip','sha256':hashlib.file_digest(open(path,'rb'),'sha256').hexdigest(),'camara_empenhos':counts['camara'],'totals':totals,'diarias_universo_conciliado':complete,'diarias_sem_identificacao':unknown,'diarias_por_perfil':dict(by_person),'diarias_empenhos':sum(by_person.values())+unknown,'note':'Soma do campo vlPagamento dos empenhos do exercício, conforme fotografia do TCE. Não é valor líquido de estornos nem inclui pagamentos de empenhos de exercícios anteriores. Campo ausente não foi tratado como pagamento; totais institucionais não são custos individuais.'}

def zero_candidates(snapshot,base,payments):
    # Só afirmar ausência na classificação consultada se todo o universo de empenhos
    # estiver conciliado com os processos e seus pagamentos. Não afirmar ausência de outras despesas.
    year=snapshot['year']; source=snapshot['source']
    expected={t['processo'] for t in base['diarias_auditadas'] if t['periodo']==year}
    if not snapshot['diarias_universo_conciliado'] or not expected or set(payments)!=expected:return []
    return [record(p['id'],'travel',year,0,source,'Nenhum empenho de diárias classificado como agente político identificado na base do TCE para este perfil. Universo conferido com os processos auditados; não indica ausência de outros gastos nem tempo integral de mandato.') for p in base['people'] if p['id'] not in snapshot['diarias_por_perfil']]

def reconciled_records(snapshot,base):
    year=snapshot['year']; payments=snapshot.get('pagamentos_conciliados',{})
    audit={t['processo']:t for t in base['diarias_auditadas'] if t['periodo']==year}
    if not snapshot['diarias_universo_conciliado'] or not audit or set(payments)!=set(audit):return []
    groups=defaultdict(list)
    for process,v in payments.items():groups[audit[process]['vereador_id']].append((process,money(v)))
    if set(groups)!=set(snapshot['diarias_por_perfil']):raise ValueError('Beneficiários não conciliados')
    out=[record(pid,'travel',year,sum(v for _,v in items),snapshot['source'],'Diárias de agentes políticos pagas, descontados estornos, no universo de empenhos conciliados com os processos auditados. Processos: '+', '.join(sorted(p for p,_ in items))+'. Não inclui outras despesas.') for pid,items in groups.items()]
    return out+zero_candidates(snapshot,base,payments)

def from_report(report,base):
    out=[]; snapshots={}
    for d in report.get('tce_download',{}).get('direct_downloads',{}).values():
        s=d.get('camara_snapshot')
        if not s:continue
        payments=d.get('validated_payments',{}).get('payments',{})
        snapshots[s['year']]={**s,'processos_conciliados':sorted(payments),'pagamentos_conciliados':payments}
        out.extend(zero_candidates(s,base,payments))
    return out,snapshots

if __name__=='__main__':
    import sys
    from build import ROOT
    base=json.loads((ROOT/'data/base.json').read_text()); year=sys.argv[1]; snap=scan(sys.argv[2],year,base)
    print(json.dumps(snap,ensure_ascii=False,indent=2))
