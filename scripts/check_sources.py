"""Consulta leve às páginas públicas documentais; não acessa CAPTCHA ou aplicações protegidas."""
import json, re, sys, datetime, urllib.request, urllib.error
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
class Text(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,s): self.parts.append(s)

def verify(key,source):
    request=urllib.request.Request(source['url'],headers={'User-Agent':'FiscalizaCuritiba/0.5 (verificacao documental de fonte publica)'})
    try:
        with urllib.request.urlopen(request,timeout=12) as r:
            parser=Text(); parser.feed(r.read(2_000_000).decode('utf-8',errors='replace')); text=' '.join(parser.parts)
            if re.search(r'não sou um robô|digite os caracteres|verificação de acesso|enable javascript',text,re.I): return 'acesso restrito ou dependente de interface'
            return 'página documental acessível' if len(text)>500 else 'resposta insuficiente'
    except (OSError,ValueError) as e: return 'falha de consulta: '+type(e).__name__

def main():
    d=json.loads((ROOT/'data/base.json').read_text()); out={}
    for k in ('roster','totals','requests','accounts','information2025','information2026','projects2026','activity'):
        result=verify(k,d['sources'][k]); print(k,result); out[k]={'state':result,'note':'Verificação HTTP em '+datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')+'; não atualiza indicadores sem validação.'}
    (ROOT/'data/source_status.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
