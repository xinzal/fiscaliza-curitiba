"""Importa o XLSX oficial Servidores; publica apenas agregados, sem matrículas ou nomes de assessores."""
import argparse, hashlib, json, re, unicodedata, zipfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SOURCE='https://cmcuritiba.eloweb.net/portaltransparencia/1/servidores'
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def norm(s):return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c)).upper().split())
def slug(s):return re.sub(r'[^a-z0-9]+','-',norm(s).lower()).strip('-')
def read(path):
    with zipfile.ZipFile(path) as z:
        book=ET.fromstring(z.read('xl/workbook.xml'))
        if [x.get('name') for x in book.findall('s:sheets/s:sheet',NS)]!=['Servidores']:raise ValueError('Aba inesperada')
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(t.text or '' for t in x.findall('.//s:t',NS)) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',NS)]
        sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        rows={}
        for r in sheet.findall('s:sheetData/s:row',NS):
            values={}
            for c in r.findall('s:c',NS):
                col=re.match('[A-Z]+',c.get('r')).group(); t=c.get('t'); v=c.findtext('s:v',default='',namespaces=NS)
                if c.find('s:f',NS) is not None:raise ValueError('Fórmula inesperada')
                values[col]=''.join(n.text or '' for n in c.findall('.//s:t',NS)) if t=='inlineStr' else strings[int(v)] if t=='s' else v
            rows[int(r.get('r'))]=values
    if norm(rows[1]['A'])!='CAMARA MUNICIPAL DE CURITIBA' or norm(rows[2]['A'])!='SERVIDORES':raise ValueError('Origem inesperada')
    if [norm(rows[5].get(c,'')) for c in 'ABCDEFGHIJ']!=['NOME','MATRICULA','SITUACAO','ADMISSAO','DESLIGAMENTO','CARGO/FUNCAO','CARGA HORARIA','CLASSE/NATUREZA','LOTACAO','REMUNERACAO']:raise ValueError('Colunas inesperadas')
    m=re.fullmatch(r'Gerado em: (\d{2}/\d{2}/\d{4} \d{2}:\d{2}) com (\d+) registros\.',rows[4]['A'])
    if not m:raise ValueError('Data de emissão ausente')
    records=[r for i,r in rows.items() if i>5 and r.get('A')]
    if len(records)!=int(m[2]) or len({Decimal(r['B']) for r in records})!=len(records):raise ValueError('Contagem ou matrículas duplicadas')
    return datetime.strptime(m[1],'%d/%m/%Y %H:%M').isoformat(timespec='minutes'),records

def aggregate(path,people):
    issued,rows=read(path); aliases={norm(p['name']):(p['id'],p['name']) for p in people}
    aliases.update({'MANDATA PRETA':('giorgia-prates-mandata-preta','Giorgia Prates - Mandata Preta'),'ZEZINHO DO SABARA':('zezinho-sabara','Zezinho Sabará'),'ANGELO CARLOS VANHONI':('angelo-vanhoni','Angelo Vanhoni'),'LEONIDAS EDSON KUZMA':('tico-kuzma','Tico Kuzma'),'ALEXANDRE LEPREVOST':('alexandre-leprevost','Alexandre Leprevost'),'LUCIANO CARVALHO':('luciano-carvalho','Luciano Carvalho')})
    def identify(lot):
        raw=lot[len('GAB. VER. '):]; m=re.search(r'\(([^()]*)\)$',raw); label=m[1] if m else raw
        if norm(label) not in aliases:raise ValueError('Lotação parlamentar não reconhecida: '+label)
        return aliases[norm(label)]
    def amount(r):
        x=Decimal(r['J']);q=x.quantize(Decimal('.01'))
        if not x.is_finite() or x<0 or abs(x-q)>Decimal('.000001'):raise ValueError('Remuneração inválida')
        return int(q*100)
    council={}; staff=defaultdict(list); other=defaultdict(int)
    for r in rows:
        if norm(r['C'])!='ATIVO':continue
        lot=r['I']; job=norm(r['F']); nature=norm(r['H']); is_gab=lot.startswith('GAB. VER. ')
        if nature in {'VEREADOR','PRESIDENTE DA CAMARA'}:
            pid,name=identify(lot) if is_gab else aliases[norm(r['A'])]
            if pid in council:raise ValueError('Vínculo parlamentar ativo duplicado')
            council[pid]={'id':pid,'name':name,'remuneracao_centavos':amount(r)}
        elif is_gab:
            pid,name=identify(lot)
            if job.startswith('ASSESSOR DE GABINETE PARL.') or job=='CHEFE DE GABINETE PARLAMENTAR':
                if 'CARGO EM COMISSAO' not in nature:raise ValueError('Natureza de assessor inesperada')
                staff[pid].append((job,amount(r)))
            else:other[pid]+=1
    if len(council)!=38 or set(staff)!=set(council):raise ValueError('Universo de 38 vínculos ativos e gabinetes não conciliado')
    for pid,d in council.items():
        s=staff[pid];d.update(assessores=sum(j.startswith('ASSESSOR') for j,v in s),chefia=sum(j=='CHEFE DE GABINETE PARLAMENTAR' for j,v in s),equipe=len(s),equipe_centavos=sum(v for j,v in s),outros_vinculos=other[pid])
    return {'emitido':issued,'source':SOURCE,'arquivo_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'registros':len(rows),'criterio':'Vínculos ATIVO: assessores de gabinete parlamentar e chefes de gabinete, agrupados pela lotação. Outros cargos e cedidos excluídos da soma. Remuneração conforme campo do cadastro; competência, bruto/líquido e pagamento não especificados.', 'gabinetes':sorted(council.values(),key=lambda x:norm(x['name']))}

def main():
    p=argparse.ArgumentParser();p.add_argument('xlsx',type=Path);a=p.parse_args(); dest=ROOT/'data/servidores_snapshot.json'; d=aggregate(a.xlsx,json.loads((ROOT/'data/base.json').read_text())['people'])
    if dest.exists() and json.loads(dest.read_text())['emitido']>d['emitido']:raise ValueError('Exportação mais antiga que a base publicada')
    dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(f'{len(d["gabinetes"])} gabinetes; {sum(x["equipe"] for x in d["gabinetes"])} vínculos de assessoria e chefia.')
if __name__=='__main__':main()
