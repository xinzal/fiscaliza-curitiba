"""Importação de pagamentos de diárias a partir de exportações oficiais.
Somente linhas com entidade, beneficiário, exercício, empenho e valor efetivamente
pago explícitos. Não soma autorização, empenho ou liquidação, nem infere zero.
O relatório contém apenas referências a parlamentares, nunca dados brutos de terceiros.
"""
import csv, io, json, re, unicodedata, zipfile, datetime
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import xml.etree.ElementTree as ET
from collections import Counter
from functools import lru_cache
from collect_public import reais, record
from build import ROOT

@lru_cache(maxsize=8192)
def key(x):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower())

ALIASES={
 'person':{'nomecredor','nmcredor','nmpessoa','nomepessoa','nmservidor','nomeservidor','nmpessoafavorecida','nomebeneficiario','nmbeneficiario','nomefavorecido','nmfavorecido','credor','beneficiario','favorecido'},
 'org':{'entidade','orgao','nomeentidade','nmentidade','dsentidade','nmrazaosocialentidade','nmorgaoentidade','nomeorgao','nmorgao','orgao pagador'.replace(' ','')},
 'year':{'ano','exercicio','nrexercicio','nrano','anoempenho','nranoempenho'},
 'ref':{'empenho','numeroempenho','nrempenho','nrempenhooriginal','numero do empenho'.replace(' ',''),'numempenho'},
 'paid':{'valorpago','vlpago','valorliquidopago','vlpagamento','valorpagamento','valor efetivamente pago'.replace(' ',''),'vltotalpago','valortotalpago'},
 'date':{'datapagamento','dtpagamento','datadopagamento','dtpagto'},
 'kind':{'naturezadespesa','elementodespesa','dselementodespesa','dsnaturezadespesa','dsdesdobramento','dselemento','tipo despesa'.replace(' ','')},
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
    for fmt in ('%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%Y-%m-%dT%H:%M:%S','%Y-%m-%d %H:%M:%S'):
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

def local(tag):
    return tag.rsplit('}',1)[-1]

def xml_rows(raw):
    """Leitura streaming de XML com atributos ou filhos escalares; não executa XML.
    Rejeita DTD/entidades; nenhum dado bruto é armazenado no relatório."""
    import re
    # ElementTree não resolve entidades externas, mas DTD também não é necessário.
    class Guard:
        def __init__(self,f):self.f=f;self.tail=b''
        def read(self,n=-1):
            b=self.f.read(n);probe=(self.tail+b).replace(b'\x00',b'').upper()
            if b'<!DOCTYPE' in probe or b'<!ENTITY' in probe:raise ValueError('DTD proibido')
            self.tail=(self.tail+b)[-64:];return b
    stack=[]
    for ev,e in ET.iterparse(Guard(raw),events=('start','end')):
        if ev=='start':
            stack.append(e)
            if len(stack)>64:raise ValueError('XML profundo')
            continue
        attrs={local(k):v for k,v in e.attrib.items()}
        children=list(e)
        if children and all(not len(c) and not c.attrib for c in children):
            keys=[local(c.tag) for c in children]
            if len(keys)==len(set(keys)) and not set(keys)&attrs.keys():
                attrs.update({local(c.tag):(c.text or '').strip() for c in children})
        if len(attrs)>=2:
            yield local(e.tag),attrs
            e.clear()
            if len(stack)>1:stack[-2].remove(e)
        elif children:
            e.clear()
            if len(stack)>1:stack[-2].remove(e)
        stack.pop()

# Identificadores internos de entidade, não documentos pessoais.
ORG_IDS={'identidade','idpessoaentidade','cdentidade','codigoentidade','idorgao','cdorgao','idpessoa'}
# Evitar usar idPessoa (pode significar credor); só quando a tabela identifica a entidade explicitamente.
ORG_IDS.remove('idpessoa')

def one(row, aliases):
    values=[str(v).strip() for k,v in row.items() if key(k) in aliases and str(v).strip()]
    return values[0] if len(set(values))==1 else None

def schema_entry(tag,row):
    return (tag,tuple(sorted(row)))

def xml_archive(path,year,topic,base):
    names={key(p['name']):p['id'] for p in base['people']}
    audit=base['diarias_auditadas']; expected={(int(t['empenho'].split('/')[0]),t['vereador_id']):t for t in audit if t['periodo'].startswith(str(year))}
    # Não usar CPF nem exportar valores de terceiros. O mapa de entidades contém somente códigos do órgão.
    org_ids=set(); other_org_ids=set(); report=[]; candidates=[]; refs_by_id=defaultdict(set); payment_members=[]; candidate_ids=set()
    ref_ids={'idempenho','idempenhooriginal'}
    with zipfile.ZipFile(path) as z:
        infos=[i for i in z.infolist() if not i.is_dir() and Path(i.filename).suffix.lower()=='.xml']
        if len(infos)>100 or sum(i.file_size for i in infos)>350_000_000:raise ValueError('limite de descompactacao')
        for item in infos:
            entry={'member':Path(item.filename).name,'extension':'.xml','state':'inspecionado','rows':0,'roster_matches':0,'chamber_matches':0,'schemas':[]}
            shapes=Counter()
            with z.open(item) as raw:
                for tag,row in xml_rows(raw):
                    entry['rows']+=1
                    if entry['rows']>5_000_000:raise ValueError('limite de registros XML')
                    shape=schema_entry(tag,row)
                    if len(shapes)<200 or shape in shapes:shapes[shape]+=1
                    org=one(row,ALIASES['org']); orgid=one(row,ORG_IDS)
                    if org and orgid:
                        (org_ids if key(org) in ORG else other_org_ids).add(orgid)
                    person=one(row,ALIASES['person']); pid=names.get(key(person)) if person else None
                    if pid:entry['roster_matches']+=1
                    if pid and org and key(org) in ORG:entry['chamber_matches']+=1
                    # Guardar somente campos permitidos de um parlamentar conhecido ou registro com empenho auditado.
                    ref=one(row,ALIASES['ref']); ref=refnumber(ref,year) if ref else None
                    if not pid or (ref,pid) not in expected:continue
                    fields={k:one(row,v) for k,v in ALIASES.items()}
                    # A categoria deve ser explícita em despesas; em diárias o próprio tema delimita.
                    if topic!='Diarias' and 'diaria' not in key(fields['kind'] or ''):continue
                    candidates.append((pid,ref,fields,orgid,entry))
                    rid=one(row,ref_ids)
                    if rid:candidate_ids.add(rid)
            entry['schemas']=[{'tag':t,'fields':list(f),'rows':n} for (t,f),n in shapes.most_common(50)]
            report.append(entry)
            if any((set(map(key,x['fields']))&ref_ids) and (set(map(key,x['fields']))&ALIASES['paid']) and (set(map(key,x['fields']))&ALIASES['date']) for x in entry['schemas']):payment_members.append(item)
        org_ids-=other_org_ids
        # Segunda passagem: vincula pagamentos a empenhos por identificador explícito.
        # A referência precisa ser única em todo o arquivo, não apenas entre vereadores.
        if payment_members and topic=='Despesa':
            for item in infos:
                entry=next(e for e in report if e['member']==Path(item.filename).name)
                if not any((set(map(key,x['fields']))&ref_ids) and (set(map(key,x['fields']))&ALIASES['ref']) and (set(map(key,x['fields']))&ALIASES['person']) for x in entry['schemas']):continue
                with z.open(item) as raw:
                    for _,row in xml_rows(raw):
                        rid=one(row,ref_ids);ref=one(row,ALIASES['ref']);person=one(row,ALIASES['person']);org=one(row,ALIASES['org']);oid=one(row,ORG_IDS)
                        if not rid or rid not in candidate_ids or not ref or not person:continue
                        pid=names.get(key(person));nr=refnumber(ref,year);yr=one(row,ALIASES['year']);kind=one(row,ALIASES['kind'])
                        ok=bool((nr,pid) in expected and yr==str(year) and (key(org or '') in ORG or (not org and oid in org_ids)) and 'diaria' in key(kind or ''))
                        # Guarda apenas o estado de vínculo dos IDs que têm relação com empenhos auditados.
                        # Para detectar colisões, registra também identidade não elegível, sem nome/CPF.
                        refs_by_id[rid].add((pid,nr,oid) if ok else (None,None,None))
            for item in payment_members:
                with z.open(item) as raw:
                    for _,row in xml_rows(raw):
                        rid=one(row,ref_ids); choices=refs_by_id.get(rid,set())
                        if len(choices)!=1:continue
                        pid,nr,oid=next(iter(choices))
                        if not pid:continue
                        f={k:one(row,v) for k,v in ALIASES.items()}
                        # Linhas completas já foram consideradas na primeira passagem.
                        if f['person'] and f['ref'] and f['year'] and f['kind'] and (f['org'] or one(row,ORG_IDS)):continue
                        if f['person'] and names.get(key(f['person']))!=pid:continue
                        if f['org'] and key(f['org']) not in ORG:continue
                        pay_oid=one(row,ORG_IDS)
                        if pay_oid and ((oid and pay_oid!=oid) or (not oid and pay_oid not in org_ids)):continue
                        if f['year'] and f['year']!=str(year):continue
                        if f['ref'] and refnumber(f['ref'],year)!=nr:continue
                        if f['kind'] and 'diaria' not in key(f['kind']):continue
                        if not f['paid'] or not f['date']:continue
                        f.update({'org':'Câmara Municipal de Curitiba','year':str(year)})
                        candidates.append((pid,nr,f,oid,None))
    matched=defaultdict(list); invalid=set()
    for pid,ref,f,orgid,entry in candidates:
        if not (key(f['org'] or '') in ORG or (not f['org'] and orgid and orgid in org_ids)):continue
        if f['year']!=str(year):continue
        k=(ref,pid);trip=expected[k];dt=date(f['date']) if f['date'] else None
        if not dt or dt.year!=year or (trip['periodo']=='2026-S1' and dt.month>6):continue
        if not f['paid']:continue
        try:v=reais(f['paid'])
        except ValueError:invalid.add(k);continue
        matched[k].append(v)
    return {'files':report,'payments':{expected[k]['processo']:str(v[0]) for k,v in matched.items() if len(v)==1 and k not in invalid},'conflicts':sum(len(v)>1 for v in matched.values()),'xml':True}

def archive_payments(path,year,topic,base):
    with zipfile.ZipFile(path) as z:
        has_xml=any(Path(i.filename).suffix.lower()=='.xml' for i in z.infolist())
        simam_format=any(re.fullmatch(r'\d{4}_410690_(?:Empenho(?:_\d+)?|Diarias)\.xml',Path(i.filename).name,re.I) for i in z.infolist())
    if simam_format:
        from tce_simam import simam
        return simam(path,year,topic,base)
    if has_xml:return xml_archive(path,year,topic,base)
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
