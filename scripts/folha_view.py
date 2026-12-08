"""Exibe competência da folha separada dos indicadores anuais e do cadastro."""
import html, json, re
from servidores_view import money
E=html.escape
def fmt(v):return 'Sem registro' if v is None else money(v) if v>=0 else '-'+money(-v)
def label(s):return s[5:]+'/'+s[:4]
def load(path):
    d=json.loads(path.read_text())
    for k,s in d.items():
        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',k) or s['competencia']!=k or len({r['id'] for r in s['gabinetes']})!=len(s['gabinetes']):raise ValueError('Folha inválida')
    return d
def profile_text(s,r):
    return f'Competência {label(s["competencia"])} · parlamentar bruto {fmt(r["salario_bruto"])}; líquido {fmt(r["salario_liquido"])}; {r["equipe"]} vínculos na folha do gabinete, bruto {fmt(r["equipe_bruto"])}; líquido {fmt(r["equipe_liquido"])}. Apenas organograma nominal do gabinete, exclui estruturas da Mesa e encargos patronais.'
def panel(d,people,transfers):
    ids={p['id'] for p in people}; panels=[]
    for k,s in sorted(d.items(),reverse=True):
        g=s['gabinetes']; sal=[r for r in g if r['salario_bruto'] is not None]; rows=''.join('<tr><th scope="row">'+(f'<a href="#perfil={E(r["id"])}">{E(r["name"])}</a>' if r['id'] in ids else E(r['name']))+f'</th><td>{fmt(r["salario_bruto"])}</td><td>{fmt(r["salario_liquido"])}</td><td>{r["equipe"]}</td><td>{fmt(r["equipe_bruto"])}</td><td>{fmt(r["equipe_liquido"])}</td><td>{r["assessoria"]}</td><td>{fmt(r["assessoria_bruto"])}</td></tr>' for r in sorted(g,key=lambda x:-x['equipe_bruto']))
        panels.append(f'<div class="panel"><h3>Competência {label(k)}</h3><p><strong>{len(sal)}/{len(g)} parlamentares com registro · {fmt(sum(r["salario_bruto"] for r in sal))} bruto e {fmt(sum(r["salario_liquido"] for r in sal))} líquido.</strong></p><p>{sum(r["equipe"] for r in g)} vínculos lotados nos {len(g)} gabinetes · {fmt(sum(r["equipe_bruto"] for r in g))} bruto. Total das consultas: {fmt(s["total_bruto"])} bruto; {s["registros"]} registros conciliados. {E(s.get("metodo", "Folha geral conciliada linha a linha com os relatórios detalhados."))}</p><p>Valores informados na folha, não comprovantes bancários de pagamento; competência ainda em curso na emissão de dezembro. Não inclui encargos patronais. Presidência e demais estruturas da Mesa excluídas da equipe nominal. Ausência de registro não significa zero. Não anualizado.</p><div class="scroll" style="overflow-x:auto"><table><thead><tr><th>Parlamentar</th><th>Subsídio bruto</th><th>Subsídio líquido</th><th>Vínculos do gabinete</th><th>Equipe bruta</th><th>Equipe líquida</th><th>Assessores + chefia</th><th>Assessoria bruta</th></tr></thead><tbody>{rows}</tbody></table></div><p>{E(s["emitido"])} · {E(s["atualizado"])} · <a href="{E(s["source"])}">Portal oficial de pessoal ↗</a> · Relatórios de remuneração de vereadores e de servidores e estagiários.</p></div>')
    tr=''.join(f'<tr><th>{year}</th>'+''.join(f'<td>{fmt(r["anos"].get(year))}</td>' for r in transfers)+'</tr>' for year in sorted({y for r in transfers for y in r['anos']},reverse=True)) if transfers else ''
    tp='<div class="panel"><h3>Transferências financeiras institucionais</h3><p>Totais dos lançamentos exportados por exercício. Não são despesas pessoais nem prova de cobertura integral do ano. A exportação duplicada de transferências concedidas não foi somada.</p><div class="scroll"><table><thead><tr><th>Ano</th>'+''.join(f'<th>{E(r["titulo"])}</th>' for r in transfers)+'</tr></thead><tbody>'+tr+'</tbody></table></div><p>Fonte: relatórios da Câmara emitidos em 08/12/2026.</p></div>' if transfers else ''
    return '<section id="folha-mensal"><div class="sectionhead"><div><span class="tag">Folha oficial · por competência</span><h2>Remuneração mensal detalhada.</h2><p>Comparação de valores brutos e líquidos, sem confundir folha mensal com gasto anual.</p></div><a class="button secondary" href="folha-mensal.csv" download>Exportar CSV</a></div>'+''.join(panels)+tp+'</section>'
