"""Apresenta fotografia cadastral separada de despesas pagas."""
import html, json, re
from datetime import datetime
from pathlib import Path
from importar_servidores import SOURCE

def load(path):
    s=json.loads(Path(path).read_text()); g=s['gabinetes']; datetime.fromisoformat(s['emitido'])
    if s['source']!=SOURCE or len(g)!=38 or len({r['id'] for r in g})!=38 or not re.fullmatch('[0-9a-f]{64}',s['arquivo_sha256']):raise ValueError('Fotografia de servidores inválida')
    for r in g:
        if not re.fullmatch('[a-z0-9-]+',r['id']) or not r['name'].strip() or any(type(r[k]) is not int or r[k]<0 for k in ('remuneracao_centavos','equipe_centavos','equipe','assessores','chefia','outros_vinculos')) or r['equipe']!=r['assessores']+r['chefia']:raise ValueError('Gabinete inválido')
    return s

def money(v):return 'R$ '+f'{v//100:,}'.replace(',','.')+f',{v%100:02d}'
def date(s):return datetime.fromisoformat(s['emitido']).strftime('%d/%m/%Y às %H:%M')
def profile_text(s,r):
    return f'Cadastro de {date(s)}: remuneração informada do parlamentar {money(r["remuneracao_centavos"])}; {r["assessores"]} assessor(es) e {r["chefia"]} chefe(s); soma das remunerações da equipe {money(r["equipe_centavos"])}. Outros vínculos ativos na lotação excluídos da soma: {r["outros_vinculos"]}. Não equivale a folha efetivamente paga.'
def panel(s,people):
    e=html.escape; ids={p['id'] for p in people}; g=s['gabinetes']; active={p['id'] for p in people if p['status']=='active'}; current={r['id'] for r in g}; extra=', '.join(r['name'] for r in g if r['id'] not in active); absent=', '.join(p['name'] for p in people if p['id'] in active-current)
    rows=''.join(f'<tr><th scope="row">'+(f'<a href="#perfil={e(r["id"])}">{e(r["name"])}</a>' if r['id'] in ids else e(r['name']))+f'</th><td>{money(r["remuneracao_centavos"])}</td><td>{r["assessores"]}</td><td>{r["chefia"]}</td><td>{money(r["equipe_centavos"])}</td><td>{r["outros_vinculos"]}</td></tr>' for r in sorted(g,key=lambda x:-x['equipe_centavos']))
    return f'<section id="gabinetes"><div class="sectionhead"><div><span class="tag">Cadastro oficial · {e(date(s))}</span><h2>Remuneração e equipes.</h2><p>Fotografia dos 38 gabinetes com vínculo parlamentar ativo no arquivo Servidores.xlsx.</p></div><a class="button secondary" href="gabinetes.csv" download>Exportar CSV</a></div><div class="panel"><p><strong>{sum(r["assessores"] for r in g)} assessores + {sum(r["chefia"] for r in g)} chefes de gabinete · {money(sum(r["equipe_centavos"] for r in g))} em remunerações informadas</strong></p><p>{e(s["criterio"])}</p><p>Valores de zero são os registrados no cadastro, não prova de ausência de pagamentos. Não extrapolados para mês ou ano. Inclui somente as funções descritas, não toda a folha de gabinete.</p><p class="subtle">Diferença em relação à lista anterior do site: novos vínculos ativos no arquivo: {e(extra or "nenhum")}; sem vínculo parlamentar ativo no arquivo: {e(absent or "nenhum")}. Não altera automaticamente a condição do mandato nem o partido.</p><div class="scroll"><table><thead><tr><th>Parlamentar</th><th>Remuneração informada</th><th>Assessores</th><th>Chefia</th><th>Remuneração da equipe</th><th>Outros vínculos excluídos</th></tr></thead><tbody>{rows}</tbody></table></div><p><a href="{SOURCE}" rel="noopener">Fonte: cadastro oficial de servidores ↗</a> · arquivo emitido em {e(date(s))} · {s["registros"]} registros.</p></div></section>'
