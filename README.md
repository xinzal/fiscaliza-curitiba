# Atualização documental de 8/12/2026

Base anterior preservada. Acrescentadas evidências oficiais de 14 proposições com aprovação final ou sanção confirmada em 2026, 35 vínculos de autoria/coautoria, 11 votos explicitamente identificados e 41 indicadores de aprovação (17 no primeiro semestre e 24 em janeiro–novembro; os períodos se sobrepõem). Não é levantamento exaustivo. A aprovação é contada no período da deliberação ou sanção, não do protocolo. Não há nova automação de aprovações. Salários individualizados, lotação/folha de gabinetes, frequência física e histórico integral de votações continuam pendentes. A rotina anterior e o visual foram preservados. Os dados foram incorporados ao HTML e ao JSON; o pacote não foi publicado no GitHub. Não é necessário substituir o workflow para esta atualização de dados.

# Fiscaliza Curitiba 0.13 — atualização diária integrada

**Procedimento vigente:** envie o conteúdo deste pacote à raiz do repositório existente (preserve o Worker e o domínio). Substitua `.github/workflows/atualizar-dados.yml` pelo YAML desta versão; a pasta oculta pode não ser enviada pelo navegador. Execute o workflow principal na branch `main`, com `publicar` marcado. O agendamento diário usa Ubuntu 24.04, às 7h23 de Curitiba (horário aproximado). Não execute o diagnóstico separado para atualizar a página; agora ele integra a rotina principal.

- A rotina usa o extrator comprovado no relatório real da execução #4 para projetos individuais de 2025 e jan–nov de 2026 (e fechamento de 2026 quando o painel explicitar o período). Rejeita tabelas ambíguas, ausência de nomes antes presentes, totais incoerentes, redução de contagens e períodos desconhecidos. As reduções legítimas exigem revisão. Os indicadores de requerimentos previamente revisados permanecem estáticos até identificação inequívoca de suas tabelas. Não atribui projetos coletivos nem aprovação a partir de projetos protocolados.
- O diagnóstico TCE tenta obter as três exportações de 2025 quando seus links são confirmados pela consulta pública. O resultado registra colunas e candidatos financeiros; não publica totais monetários desses arquivos até confirmar o significado das colunas e os relacionamentos. O coletor de folha e empenhos é executado em modo financeiro, com os critérios anteriores. Se encontrar verificação de acesso no extrato, não repete a consulta aos demais empenhos naquela execução. Não há garantia de obtenção de dados financeiros.
- O commit só ocorre se `data/painel_automatico.json` ou `data/automatic.json` mudar. A Cloudflare precisa reconhecer esse commit e disparar o deploy; confirme o primeiro teste real de ponta a ponta. A execução verde não confirma que houve novos dados. Os relatórios permanecem disponíveis em `relatorio-coleta` por 3 dias. O código local passou em 30 testes incluindo replay do relatório #4 e testes sintéticos de atualização, período, inconsistências e preservação. O workflow real novo ainda não foi executado.
- Não alteramos a identidade visual, nem completamos os dados de salário, gabinete, diárias em reais, projetos aprovados, presença física, votações e IDP. A base de 299 indicadores anteriores está incluída. O cadastro permanece limitado ao snapshot existente.

## Histórico da documentação (versão 0.11; procedimentos e cobertura abaixo são anteriores, prevalecem as instruções 0.13 acima)

# Fiscaliza Curitiba 0.11 — coleta pública experimental

Observatório cívico independente, não oficial. Mantém o visual da versão 0.10 e os dados documentais anteriores. A coleta não foi testada ao vivo a partir deste ambiente. O primeiro teste real será no GitHub Actions. Não há promessa de completar todos os campos automaticamente.

## Instalar no repositório existente (sem computador ligado)
1. Extraia o ZIP. Abra a pasta extraída e envie seu conteúdo à raiz do repositório público `xinzal/fiscaliza-curitiba` pelo GitHub. Envie as pastas `data`, `public`, `scripts`, `tests` e os arquivos de raiz. Preserve seus outros arquivos de configuração. O `wrangler.jsonc` deste pacote usa `./public` e o nome `fiscaliza-curitiba`, compatível com o deploy atual.
2. Verifique que `scripts/collect_public.py`, `requirements-coleta.txt`, `public/index.html` e `.github/workflows/atualizar-dados.yml` existem no GitHub. Se a pasta oculta `.github` não aparecer, use Add file > Create new file, digite `.github/workflows/atualizar-dados.yml` no nome do arquivo e cole o conteúdo do YAML fornecido separadamente. Se o arquivo já existir, edite-o em vez de criar outro workflow.
3. No GitHub, abra Actions > Coletar dados publicos e atualizar site > Run workflow > main (ou a branch padrão). Marque `publicar` para publicar somente novos campos que passem pelos critérios estruturais; desmarque para executar em modo diagnóstico. O workflow só roda em repositório público, na branch padrão, usando executores padrão gratuitos. Se estiver desativado, habilite Actions nas configurações do repositório. O job solicita `contents: write`; se uma política bloquear o push, verifique Settings > Actions > General > Workflow permissions e regras da branch. Não compartilhe credenciais.
4. Abra a execução em Actions, Summary. Veja quantos candidatos, novos registros, divergências e pagamentos foram identificados. Na seção Artifacts, baixe `relatorio-coleta` (arquivo `coleta.json`). Se não houver novos registros, o workflow preservará o site anterior e não fará commit. Não interpretar um workflow verde como confirmação de coleta completa. Se aparecer erro, abra a etapa específica e veja o log.
5. Se houver commit novo, confira se a integração Git da Cloudflare publicou essa versão. Caso não publique automaticamente, use o painel da Cloudflare para refazer o deploy da branch principal. Não é necessário mudar o Worker, contratar plano ou criar outro site.

O agendamento é diário às 10:23 UTC (7:23 em Curitiba); atrasos ou suspensão por inatividade podem ocorrer. Não precisa deixar o PC ligado. O GitHub limita recursos conforme seus termos; não ative executores pagos, armazenamento adicional pago, nem serviços de terceiros com cobrança. Relatórios de execução têm retenção de sete dias.

## Escopo efetivamente implementado
- Infogram: leitura do conteúdo incorporado público (`window.infographicData`) e tabelas DOM, com reconhecimento de cabeçalhos, nomes e períodos. Registros são parciais. O painel de 2026 precisa indicar primeiro semestre; o ano sozinho não basta.
- EloWeb e Betha: navegador Chromium, tabelas HTML/ARIA e tentativa de baixar CSV usando controles públicos explícitos. A folha só é interpretada se houver entidade, cargo, nome, competência e valor líquido explicitamente pago. Gabinete exige vínculo explícito com o vereador. Valores líquidos não são custo bruto. Não publica nomes de assessores ou documentos pessoais.
- Extratos de empenhos: consulta dos 30 números auditados na base. Exige órgão, credor, natureza de diária, número, movimentos pagos no período e reconciliação com total pago. Registra apenas mínimos documentais, nunca deduz zero de ausência de resultado.
- TCE-PR/Power BI: teste de acessibilidade e estrutura. Exportação integral, filtros e tratamento de arquivos específicos ainda precisam de validação e adaptador; não há coletor completo de TCE neste pacote.
- Não há nova coleta integral de SPL, votação ou frequência neste pacote. Os dados documentais anteriores permanecem. Não contorna CAPTCHA nem autenticação. Não usa endpoints privados.

A fonte pode mudar e os formatos reais podem ser diferentes. O script usa cabeçalhos restritos para evitar atribuições incorretas. Uma consulta que não encaixa no formato é deixada sem registros. Os campos financeiros não são preenchidos por estimativas.

## Validação, publicação e privacidade
`data/base.json` preserva o snapshot de 44 perfis, 533 linhas de frequência documental, 158 evidências e 30 processos de diárias auditadas, além dos 147 indicadores importados. `data/automatic.json` só é criado se a coleta encontrar novos registros; eles são marcados como parciais, com URL, data e critério. Entradas manuais revisadas têm precedência. O robô não substitui um indicador anterior divergente; registra a divergência para revisão. Não somar períodos, etapas de empenho ou totais incompatíveis. Não deduzir gastos totais, presença física, votos ausentes ou nota de eficiência.

O relatório de execução contém somente agregados parlamentares, links e diagnósticos de colunas reconhecidas, não respostas HTTP brutas, CPF, dados bancários ou nomes de assessores. Arquivos CSV baixados são temporários e não são versionados. `reports/` fica fora do Git. A validação é estrutural e de escopo; a fonte e a cobertura ainda devem ser conferidas antes de usar o indicador em rankings definitivos.

Os períodos atualmente suportados na interface continuam 2025 e primeiro semestre de 2026; não se trata de cobertura atualizada de todo o ano de 2026. O IDP geral fica indisponível até validação de metodologia e cobertura. Perfis e valores não foram revalidados integralmente neste pacote. A implantação na conta do usuário depende do envio do pacote e execução do workflow.

## Executar localmente (opcional)
Python 3.12 ou compatível. Na raiz:

```sh
python -m unittest discover -s tests -v
python scripts/build.py
python -m http.server 8000 --directory public
```

Para testar coleta com rede pública e Chromium (não necessário para usuário do GitHub Actions):

```sh
python -m pip install -r requirements-coleta.txt
python -m playwright install chromium
python scripts/collect_public.py
```

Para incorporar novos indicadores parciais e reconstruir: `python scripts/collect_public.py --apply` seguido de `python scripts/build.py`.

Fontes: [links de transparência da Câmara](https://legado.curitiba.pr.leg.br/transparencia/portal-da-transparencia/links), [painel TCE](https://www.tce.pr.gov.br/noticias/tce-pr-lanca-painel-com-as-informacoes-sobre-diarias-nos-399-municipios-do-estado/12396/N.htm), [GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [Cloudflare Git integration](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/).


### Versão 0.12
181 contagens importadas do diagnóstico #4, 29 agregados anteriores substituídos; 299 registros no build. A classificação das tabelas de 2025 foi cruzada com os totais anuais e destaques por autor; pedidos de informação identificados por triangulação de categorias, sem título local no diagnóstico. Todos os registros do painel têm cobertura parcial. A tabela mensal de 2026 tem período próprio jan–nov. Não atribuir a 2026-S1. O diagnóstico foi ampliado para baixar arquivos públicos do TCE-PR e devolver somente cabeçalhos e candidatos de vereadores identificados com órgão explícito. Ainda não executado no GitHub. Não publicar valores sem validação.

## 0.14 — integração incremental dos coletores (não certificada em produção)
- `refresh_requests.py` usa a fotografia de 2025 já revisada para confirmar as três categorias de requerimentos e aceita atualização apenas quando o gráfico tem identificação inequívoca. O relatório real #4 reconhece 38 nomes (Prefeitura), 35 (outros órgãos) e 32 (pedidos de informação); a fotografia publicada conserva os registros revisados adicionais. Os quatro gráficos genéricos de 2026 não permitem identificar a categoria com segurança; não são publicados por ordem ou magnitude. Projetos aprovados só entram com título inequívoco.
- `diagnosticar_fontes.py` tenta baixar as exportações do TCE de 2025 e consulta os links de 2026. `tce_finance.py` aceita somente pagamentos com entidade, beneficiário, exercício, empenho e data explícitos, cruzados com processos auditados. Não confunde empenho ou valor autorizado com dinheiro pago. A base não recebe valores sintéticos.
- O coletor de folha tenta o filtro de exercício e a pesquisa no EloWeb antes de ler as tabelas públicas. O formato real de remuneração ainda precisa ser validado. Acesso autenticado e CAPTCHA não são contornados.
- `check_coverage.py` produz a cobertura por campo e período, não confunde sucesso do job com dados completos. A publicação mantém o site anterior se não houver novos registros validados.
- Fontes públicas verificadas: https://pit.tce.pr.gov.br/Dados/DadosConsulta/Consulta e https://legado.curitiba.pr.leg.br/vereadores/lista-de-presenca/relatorios/listas-de-presenca-19-legislatura (a partir de junho de 2026, a frequência migrou ao Betha). O SPL e o extrato municipal apresentam verificação de acesso. Não há API aberta integral confirmada para votos ou projetos aprovados.
- Resultado local: 39 testes aprovados e build com 44 perfis e 299 registros. O teste de requerimentos usa o relatório real do usuário; os testes de pagamentos usam exemplos sintéticos. Nenhum novo valor financeiro foi obtido nesta revisão. A automação financeira e o deploy precisam de execução no GitHub. O índice geral, valores totais, cobertura de votos e frequência física não estão concluídos. Os períodos suportados continuam sendo 2025 e 2026.

### Instalação
Atualize os arquivos do projeto no repositório público, preservando a estrutura, inclusive `.github/workflows/atualizar-dados.yml`. O workflow permanece no Ubuntu 24.04. Não altere a Cloudflare. Use o workflow principal **Coletar dados publicos e atualizar site**, não o diagnóstico isolado. O relatório `relatorio-coleta` contém `cobertura.json`, `requerimentos.json`, `diagnostico.json` e demais resultados. A versão não depende de serviços pagos adicionais.


## Revisão da base TCE (07/12/2026)
São 26 empenhos de agentes políticos, 25 processos conciliados, 15 beneficiários e R$ 21.160,00 líquidos após estornos. A ausência nos demais perfis só vale para essa natureza contábil no arquivo consultado. As despesas institucionais usam o campo vlPagamento dos empenhos, sem deduzir estornos, e não são atribuídas a indivíduos. A coleta tentará o arquivo de 2026, mas esse exercício não foi verificado com XML original local. A folha individual, lotação dos gabinetes, aprovações, votações e presença física seguem incompletas; sem índice de eficiência geral. O workflow atualizado deve substituir .github/workflows/atualizar-dados.yml para persistir data/tce_camara.json.

### Cadastro de servidores e gabinetes (08/12/2026)

O painel `#gabinetes` e os perfis vinculados exibem a fotografia do arquivo oficial `Servidores.xlsx` (790 registros, emitido em 08/12/2026 às 10h09), separada dos indicadores de pagamentos efetivos. São 38 gabinetes, 276 assessores e 38 chefes ativos, com R$ 4.050.769,53 na soma das remunerações cadastradas. Cargos de outras naturezas não são incluídos. Não se conhece a competência nem a natureza bruto/líquido do campo Remuneração. A divergência do cadastro parlamentar anterior é exibida sem alterar os mandatos automaticamente. A planilha original não é republicada; o JSON agregado contém seu SHA-256. Para atualizar com outra exportação no mesmo formato, execute `python scripts/importar_servidores.py caminho/Servidores.xlsx` e `python scripts/build.py`; o importador rejeita arquivo antigo, colunas incompatíveis ou universo não conciliado. A obtenção automática do XLSX ainda não foi validada. Nenhuma remuneração cadastral é usada como gasto efetivamente pago ou índice de eficiência.

### Folha mensal detalhada (competência 12/2026)
Os três XLS originais foram conciliados linha a linha (586 vínculos), com totalizadores brutos e líquidos. A fotografia por competência é publicada separadamente dos indicadores anuais. O importador `scripts/importar_folha.py` recebe os relatórios Vereadores, Servidores e Estagiários e Folha de Pagamento, nessa ordem. Para outra competência, os três arquivos precisam corresponder e os gabinetes precisam ser reconhecidos; o importador recusa divergências. O leitor BIFF8 é restrito à estrutura dos relatórios observados. Transferências institucionais são opcionais (`--recebidas`, `--concedidas`). Não há download automático validado. Não publique os XLS originais, que incluem dados pessoais. `public/folha-mensal.csv` utiliza centavos inteiros para valores monetários. Estruturas da Mesa são separadas da lotação nominal. Não extrapolar para o ano.

## Coleta automática da folha Betha

A captura HAR de 08/12/2026 confirmou a API pública, o contexto do portal da Câmara (1494), a consulta parlamentar 360083 e o catálogo com a consulta de servidores 360084. O coletor `scripts/betha_folha.py` percorre competências a partir de janeiro de 2025 e revisita as duas mais recentes. Só publica meses com paginação completa, matrículas não duplicadas, somas conciliadas com totalizadores e lotações reconhecidas. Não registra nomes ou matrículas de assessores no site. A folha geral independente não é consultada nesta rota. Em caso de falha conserva os dados anteriores. O relatório `reports/betha_folha.json` registra os resultados. A consulta 338120 de frequência foi localizada no catálogo, mas seus documentos ainda não foram extraídos. Não foi possível executar consultas HTTP reais neste ambiente (falha DNS); o teste no GitHub é necessário. O arquivo HAR original não está incluído.
