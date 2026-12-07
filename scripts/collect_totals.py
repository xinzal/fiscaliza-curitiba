"""Extrai números explícitos de balanços oficiais fixos; alterações exigem revisão humana.
Não acessa sistemas com verificação de acesso. Nenhum valor publicado é substituído automaticamente.
"""
import json,re,urllib.request,datetime
from pathlib import Path
from check_sources import Text
ROOT=Path(__file__).resolve().parents[1]
PATTERNS={'totals':{'Projetos protocolados':r'protocolo de ([\d.]+) projetos','Requerimentos à Prefeitura e outros órgãos':r'([\d.]+) requerimentos à Prefeitura e a outros órgãos','Pedidos de informação oficiais':r'([\d.]+) pedidos de informações oficiais','Sessões plenárias':r'realizou ([\d.]+) sessões plenárias','Pareceres aprovados em comissões':r'aprovou ([\d.]+) pareceres','Indicações ao Executivo':r'([\d.]+) indicações de sugestão'},'information2025':{'Pedidos ao Executivo encaminhados':r'encaminhou ([\d.]+) pedidos de informações oficiais'},'information2026':{'Pedidos ao Executivo encaminhados':r'encaminhou ([\d.]+) pedidos de informações oficiais'}}
def extract(key,text):
 text=' '.join(text.split());out={}
 for label,pattern in PATTERNS[key].items():
  values={int(x.replace('.','')) for x in re.findall(pattern,text,re.I)}
  if len(values)==1:out[label]=values.pop()
 return out

def main():
 d=json.loads((ROOT/'data/base.json').read_text()); report={}
 for key in PATTERNS:
  try:
   req=urllib.request.Request(d['sources'][key]['url'],headers={'User-Agent':'FiscalizaCuritiba/0.5 (consulta documental)'})
   with urllib.request.urlopen(req,timeout=12) as r:
    p=Text();p.feed(r.read(2_000_000).decode('utf-8',errors='replace'))
   text=' '.join(p.parts)
   if re.search(r'não sou um robô|digite os caracteres|verificação de acesso',text,re.I):raise ValueError('Verificação de acesso')
   got=extract(key,text); expected={i['label']:i['value'] for c in d['consolidated'].values() for i in c['items'] if i['source']==key and i['label'] in PATTERNS[key]}
   report[key]={'extraidos':got,'esperados':expected,'status':'confirmado' if got==expected else 'revisão necessária'}
  except (OSError,ValueError) as e:report[key]={'status':'consulta indisponível','erro':type(e).__name__}
 (ROOT/'data/collection_report.json').write_text(json.dumps({'data':datetime.datetime.now(datetime.timezone.utc).date().isoformat(),'fontes':report},ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
