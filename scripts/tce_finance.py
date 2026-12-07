"""Importação de pagamentos de diárias a partir de exportações oficiais.
Somente linhas com entidade, beneficiário, exercício, empenho e valor efetivamente
pago explícitos. Não soma autorização, empenho ou liquidação, nem infere zero.
O relatório contém apenas referências a parlamentares, nunca dados brutos de terceiros.
"""
import csv, io, json, re, unicodedata, zipfile, datetime
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
from collect_public import reais, record
from build import ROOT

def key(x):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower())

ALIASES={
 'person':{'nomecredor','nmcredor','nomebeneficiario','nmbeneficiario','nomefavorecido','nmfavorecido','credor','beneficiario','favorecido'},
 'org':{'entidade','orgao','nomeentidade','nmentidade','dsentidade','nomeorgao','nmorgao','orgao pagador'.replace(' ','')},
 'year':{'ano','exercicio','nrexercicio','nrano','anoempenho','nran oempenho'.replace(' ','')},
 'ref':{'empenho','numeroempenho','nrempenho','nrempenhooriginal','numero do empenho'.replace(' ',''),'numempenho'},
 'paid':{'valorpago','vlpago','valorliquidopago','vlpagamento','valorpagamento','valor efetivamente pago'.replace(' ',''),'vltotalpago','valortotalpago'},
 'date':{'datapagamento','dtpagamento','datadopagamento','dtpagto'},
 'kind':{'naturezadespesa','elementodespesa','dselementodespesa','dsnaturezadespesa','tipo despesa'.replace(' ','')},
}
ORG={'camaramunicipaldecuritiba','camaramunicipalcuritiba'}

def columns(head):
    normalized=[key(s) for s in head]; out={}
    for k,aliases in ALIASES.items():
        hits=[i for i,h in enumerate(normalized) if h in aliases]
        if len(hits)==1:out[k]=hits[0]
    return out

def refnumber(s,year):
    m=re.fullmatch(r'\s*(\d+)(?:\s*/\s*(\d{4}))?\s*',str(s))
    if not m or (m[2] and m[2]!=str(year)):return None
    return int(m[1])

def date(s):
    for fmt in ('%d/%m/%Y','%Y-%m-%d','%d-%m-%Y'):
        try:return datetime.datetime.strptime(str(s).strip(),fmt).date()
        except ValueError:pass
    return None

def parse_rows(rows, year, audit, names, topic):
    head=next(rows,[]); ix=columns(head); necessary={'person','org','year','ref','paid','date'}
    if not necessary<=ix.keys() or (topic!='Diarias' and 'kind' not in ix):return {},'cabecalhos insuficientes para identificar pagamento'
    expected={(int(t['empenho'].split('/')[0]),t['vereador_id']):t for t in audit if t['periodo'].startswith(str(year))}
    results=defaultdict(list); invalid=set()
    for row in rows:
        if len(row)!=len(head):continue
        if key(row[ix['org']]) not in ORG or row[ix['year']].strip()!=str(year):continue
        pid=names.get(key(row[ix['person']]))
        ref=refnumber(row[ix['ref']],year)
        k=(ref,pid)
        if k not in expected:continue
        if 'kind' in ix and 'diaria' not in key(row[ix['kind']]):continue
        dt=date(row[ix['date']]); trip=expected[k]
        if not dt or dt.year!=year or (trip['periodo']=='2026-S1' and dt.month>6):
            invalid.add(k);continue
        try:v=reais(row[ix['paid']])
        except ValueError:invalid.add(k);continue
        results[k].append(v)
    # Não assumir se linhas repetidas são parcelas, totais duplicados ou estornos.
    return {expected[k]['processo']:str(v[0]) for k,v in results.items() if len(v)==1 and k not in invalid}, 'inspecionado'

def archive_payments(path,year,topic,base):
    names={key(p['name']):p['id'] for p in base['people']}
    hits=defaultdict(list); report=[]
    with zipfile.ZipFile(path) as z:
        infos=[i for i in z.infolist() if not i.is_dir()]
        if len(infos)>100 or sum(i.file_size for i in infos)>350_000_000:raise ValueError('limite de descompactacao')
        for item in infos:
            if Path(item.filename).suffix.lower() not in {'.csv','.txt','.tsv'}:continue
            with z.open(item) as f:sample=f.read(65536)
            try:sample.decode('utf-8-sig');enc='utf-8-sig'
            except UnicodeDecodeError:enc='cp1252'
            try:dialect=csv.Sniffer().sniff('\n'.join(sample.decode(enc,errors='replace').splitlines()[:15]),delimiters=';,\t|')
            except csv.Error:continue
            with z.open(item) as f:
                reader=csv.reader(io.TextIOWrapper(f,encoding=enc,errors='strict',newline=''),dialect)
                values,state=parse_rows(reader,year,base['diarias_auditadas'],names,topic)
            report.append({'extension':Path(item.filename).suffix.lower(),'state':state,'matched':len(values)})
            for process,v in values.items():hits[process].append(v)
    return {'files':report,'payments':{p:vs[0] for p,vs in hits.items() if len(set(vs))==1},'conflicts':sum(len(set(vs))>1 for vs in hits.values())}

def candidates_from_report(report,base):
    audit={t['processo']:t for t in base['diarias_auditadas']}; matches=defaultdict(list)
    for path,r in report.get('tce_download',{}).get('direct_downloads',{}).items():
        match=re.fullmatch(r'/Arquivos/(2025|2026)/\1_410690_(Diarias|Despesa)\.zip',path)
        if not match:continue
        for process,value in r.get('validated_payments',{}).get('payments',{}).items():
            t=audit.get(process)
            if t and t['periodo'].startswith(match[1]):
                try:matches[process].append((reais(value),'https://pit.tce.pr.gov.br'+path))
                except ValueError:pass
    groups=defaultdict(list)
    for process,vals in matches.items():
        if len({v for v,_ in vals})!=1:continue
        t=audit[process];groups[t['vereador_id'],t['periodo']].append((process,*vals[0]))
    out=[]
    for (pid,period),items in groups.items():
        source=items[0][2]; refs=', '.join(p for p,_,_ in sorted(items))
        out.append(record(pid,'travel',period,sum(v for _,v,_ in items),source,'Mínimo documental: pagamentos identificados no TCE-PR por entidade, beneficiário, exercício, empenho e data. Processos auditados: '+refs+'. Não representa todo o gasto anual.'))
    return out
