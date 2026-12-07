"""Adaptador para o esquema SIM-AM observado em relatorio-coleta (2).zip.
Não publica valores de concessão como pagamento nem usa CPF para identificação.
"""
from collections import defaultdict, Counter
from decimal import Decimal, InvalidOperation
from datetime import datetime
from pathlib import Path
import re, zipfile

# Nome civil público, identificado nas fichas da CMC e registros de candidatura.
CIVIL = {
 'tico-kuzma': 'Leonidas Edson Kuzma',
 'da-costa': 'Gustavo Silveira da Costa',
 'leonidas-dias': 'Leonidas Nery Dias',
 'carlise-kwiatkowski': 'Carlise Aparecida Kwiatkowski',
 'olimpio-araujo-junior': 'Olimpio Pereira de Araujo Junior',
 'bruno-rossi': 'Bruno Pellegrino da Rocha Rossi',
 'delegada-tathiana-guzella': 'Tathiana Laiz Guzella',
 'rafaela-lupion': 'Rafaela Marchiorato Lupion Mello Cantergiani',
 'camilla-gonda': 'Camilla de Moraes Gonda',
 'vanda-de-assis': 'Antonia Vandecia de Assis',
 'andressa-bianchessi': 'Andressa Eli Bianchessi',
 'lais-leao': 'Laís Rocha Leão',
 'giorgia-prates-mandata-preta': 'Giorgia Tais Xavier Prates',
 'guilherme-kilter': 'Guilherme Ferreira Kilter Lira',
 'professora-angela': 'Angela Alves Machado',
}

def money(s):
    # XML decimal (ponto), aceitando zeros finais de escala superior a 2.
    s=str(s or '').strip()
    if not re.fullmatch(r'\d+(?:[.,]\d+)?',s):raise ValueError('valor ausente ou ambiguo')
    try:v=Decimal(s.replace(',','.'))
    except InvalidOperation:raise ValueError('valor invalido')
    if v!=v.quantize(Decimal('.01')) or v>Decimal('100000000000'):raise ValueError('valor fora de escala')
    return v

def simam(path, year, topic, base):
    from tce_finance import xml_rows, key, date, ORG
    names=defaultdict(set)
    for p in base['people']:
        names[key(p['name'])].add(p['id'])
        if p['id'] in CIVIL:names[key(CIVIL[p['id']])].add(p['id'])
    def identify(s):
        ids=names.get(key(s or ''),set());return next(iter(ids)) if len(ids)==1 else None
    expected=defaultdict(list)
    for t in base['diarias_auditadas']:
        if not t['periodo'].startswith(str(year)):continue
        for n,y in re.findall(r'(\d+)\s*/\s*(\d{4})',t['empenho']):
            if int(y)==year:expected[int(n)].append(t)
    # nmEntidade identifica a entidade, nmOrgao é uma unidade interna e não deve ser confundido com ela.
    def chamber(row):return key(row.get('nmEntidade','')) in ORG
    def nr(s):return int(s) if str(s or '').isdigit() else None
    def parse_date(value):
        if not value:return None
        try:return datetime.fromisoformat(str(value).replace('Z','+00:00')).date()
        except ValueError:return date(value)
    def within(d,t):return d and d.year==year and (t['periodo']!='2026-S1' or d.month<=6)
    info=[]; stats=Counter(); payments={}; proof={}; chamber_labels=set()
    with zipfile.ZipFile(path) as z:
        members=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith('.xml')]
        if len(members)>100 or sum(i.file_size for i in members)>350_000_000:raise ValueError('limite XML')
        def rows(i):
            s={'member':Path(i.filename).name,'rows':0,'roster_matches':0,'chamber_matches':0}; info.append(s)
            fields=set()
            with z.open(i) as raw:
                for _,r in xml_rows(raw):
                    s['rows']+=1;fields.update(r)
                    if s['rows']>5_000_000:raise ValueError('limite de registros')
                    if identify(r.get('nmCredor')):s['roster_matches']+=1
                    if chamber(r):s['chamber_matches']+=1
                    if 'camara' in key(r.get('nmEntidade','')) and len(chamber_labels)<30:chamber_labels.add(r['nmEntidade'])
                    yield r
            s['fields']=sorted(fields)
        if topic=='Diarias':
            for i in members:
                for r in rows(i):
                    if chamber(r) and identify(r.get('nmCredor')):stats['diarias_nominais']+=1
            return {'files':info,'payments':{},'conflicts':0,'xml':True,'simam':dict(stats),'entidades_camara':sorted(chamber_labels),'note':'vlTotalDiaria não comprova pagamento; não publicado como valor pago.'}
        if topic!='Despesa':return {'files':[],'payments':{},'conflicts':0,'xml':True,'simam':{}}
        emp=[i for i in members if re.fullmatch(r'\d{4}_410690_Empenho(?:_\d+)?\.xml',Path(i.filename).name,re.I)]
        pag=[i for i in members if re.fullmatch(r'\d{4}_410690_EmpenhoPagamento(?:_\d+)?\.xml',Path(i.filename).name,re.I)]
        est=[i for i in members if re.fullmatch(r'\d{4}_410690_EmpenhoPagamentoEstorno(?:_\d+)?\.xml',Path(i.filename).name,re.I)]
        # Sem todas as tabelas não há como descartar estornos.
        if not emp or not pag or not est:return {'files':info,'payments':{},'conflicts':0,'xml':True,'simam':{'tabelas_essenciais_ausentes':1}}
        refs=defaultdict(set); aggregates=defaultdict(set); invalid=set(); matches=defaultdict(set); fingerprints=defaultdict(set)
        for i in emp:
            for r in rows(i):
                rid=r.get('idEmpenho'); n=nr(r.get('nrEmpenho')); pid=identify(r.get('nmCredor'))
                if not rid:continue
                fingerprints[rid].add((key(r.get('nmEntidade','')),key(r.get('nmCredor','')),n,nr(r.get('nrAnoEmpenho'))))
                if n not in expected:continue
                if chamber(r):stats['numero_auditado_na_camara']+=1
                if chamber(r) and any(pid==t['vereador_id'] for t in expected[n]):stats['nome_e_numero_na_camara']+=1
                # ids podem se repetir em entidades distintas; um conflito bloqueia a atribuição.
                ok=chamber(r) and nr(r.get('nrAnoEmpenho'))==year and (('diaria' in key(r.get('dsDesdobramento',''))) or (r.get('cdElemento')=='14' and key(r.get('dsDesdobramento',''))=='agentespoliticos'))
                for t in expected[n]:
                    if ok and pid==t['vereador_id']:
                        ref=(t['processo'],n); refs[rid].add(ref);matches[ref].add(rid);stats['empenhos_nominais']+=1
                        if r.get('vlPagamento'):
                            try:aggregates[rid].add(money(r['vlPagamento']))
                            except ValueError:invalid.add(rid)
                if not (ok and any(pid==t['vereador_id'] for t in expected[n])):refs[rid].add(None)
        chosen={rid:next(iter(rs)) for rid,rs in refs.items() if len(rs)==1 and None not in rs and len(fingerprints[rid])==1}
        stats['empenhos_identificados']=len(chosen)
        transactions=defaultdict(dict); reversals=defaultdict(dict); declared_reversals=defaultdict(dict)
        for i in pag:
            for r in rows(i):
                rid=r.get('idEmpenho'); ident=r.get('idPagamento')
                if rid not in chosen:continue
                t=next(t for t in expected[chosen[rid][1]] if t['processo']==chosen[rid][0]); d=parse_date(r.get('dtOperacao',''))
                if not ident or not within(d,t) or nr(r.get('nrAnoPagamento'))!=year:invalid.add(rid);continue
                try:
                    op=money(r.get('vlOperacao')); bruto=r.get('vlPagamentoBruto','')
                    # Exportação real 2025: coluna rotulada bruto contém BANCO/CAIXA;
                    # cdIBGE repete o valor bruto e nrAnoLiquidacao contém o estorno.
                    if bruto in {'BANCO','CAIXA'} and r.get('cdIBGE') and money(r['cdIBGE'])==op:
                        gross=op
                        declared=money(r.get('nrAnoLiquidacao'))
                        if ident in declared_reversals[rid] and declared_reversals[rid][ident]!=declared:invalid.add(rid)
                        declared_reversals[rid][ident]=declared
                    else: gross=money(bruto)
                    if gross!=op:raise ValueError('valor bruto e operação divergem')
                except ValueError:invalid.add(rid);stats['pagamento_ambiguo']+=1;continue
                value=(gross,d.isoformat(),r.get('idLiquidacao'))
                if ident in transactions[rid] and transactions[rid][ident]!=value:invalid.add(rid)
                transactions[rid][ident]=value
        for i in est:
            for r in rows(i):
                rid=r.get('idEmpenho'); ident=r.get('idEstornoPagamento'); payid=r.get('idPagamento')
                if rid not in chosen:continue
                t=next(t for t in expected[chosen[rid][1]] if t['processo']==chosen[rid][0]); d=parse_date(r.get('dtEstorno',''))
                if not ident or payid not in transactions[rid] or not within(d,t) or nr(r.get('nrAnoEstorno'))!=year:invalid.add(rid);continue
                try:v=money(r.get('vlEstorno'))
                except ValueError:invalid.add(rid);continue
                value=(payid,v)
                if ident in reversals[rid] and reversals[rid][ident]!=value:invalid.add(rid)
                reversals[rid][ident]=value
        by_process=defaultdict(dict)
        for rid,(process,n) in chosen.items():
            if rid in invalid or len(matches[process,n])!=1 or not transactions[rid]:continue
            gross=sum(v[0] for v in transactions[rid].values()); rev=defaultdict(Decimal)
            for payid,v in reversals[rid].values():rev[payid]+=v
            if any(v>transactions[rid][p][0] for p,v in rev.items()):continue
            if any(rev[p]!=v for p,v in declared_reversals[rid].items()):
                stats['estorno_divergente']+=1;continue
            net=gross-sum(rev.values())
            if net<=0:continue
            # Não somar snapshots do empenho; exige confirmação por um valor de controle inequívoco.
            if len(aggregates[rid])!=1 or not aggregates[rid].intersection({gross,net}):stats['sem_conciliacao_controle']+=1;continue
            by_process[process][n]=net
        for process, refs_ in by_process.items():
            required={n for n,ts in expected.items() if any(t['processo']==process for t in ts)}
            if required!=set(refs_):continue
            payments[process]=format(sum(refs_.values()),'f')
            proof[process]={'empenhos':sorted(refs_), 'valor_pago_liquido':payments[process]}
        stats['processos_reconciliados']=len(payments)
        stats['empenhos_invalidos']=len(invalid)
    return {'files':info,'payments':payments,'conflicts':len(invalid),'xml':True,'simam':dict(stats),'entidades_camara':sorted(chamber_labels),'proof':proof}
