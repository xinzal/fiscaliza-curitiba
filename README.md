# Fiscaliza Curitiba 0.5

Observatório cívico independente. Versão incremental construída sobre a identidade visual 0.4. Não é site oficial. Sem cadastro, APIs pagas, servidor de aplicação ou rastreadores próprios. O HTML funciona com dados incorporados, inclusive offline.

## Executar
Python 3.10+ (somente biblioteca padrão). Na raiz do projeto:

```sh
python -m unittest discover -s tests -v
python scripts/build.py
python -m http.server 8000 --directory public
```

Abra http://localhost:8000. Também é possível abrir `public/index.html` diretamente. Em Windows pode ser necessário usar `py` em vez de `python`.

## Publicar sem pagar
1. Crie conta gratuita no GitHub e repositório público `fiscaliza-curitiba` (não use repositório privado para a automação proposta). Suba os arquivos desta pasta, incluindo `.github`. Não inclua dados pessoais, credenciais ou arquivos brutos com informações desnecessárias.
2. Crie conta gratuita na Cloudflare. Em Workers & Pages, escolha Pages e conexão Git, autorize apenas o repositório. Use branch principal, framework None, comando de build vazio (os arquivos já estão gerados), diretório de saída `public`. Não habilite Workers pagos, domínio próprio ou complementos pagos. Escolha subdomínio pages.dev disponível.
3. Em GitHub > Actions, habilite o workflow e, se necessário, permita escrita do GITHUB_TOKEN nas configurações de Actions do repositório. Execute manualmente e verifique o log. A rotina também tem agendamento diário; GitHub pode atrasar ou suspender agendamentos em repositórios inativos. Verifique se o push automatizado dispara o deploy na Cloudflare; caso não, use o deploy manual gratuito. Não foi testado em uma conta real.
4. Confirme HTTPS, funcionamento dos perfis e compartilhamento no endereço publicado. Só então divulgue. As condições dos serviços gratuitos podem mudar. Não habilite cobrança automática.

Documentação: https://developers.cloudflare.com/pages/functions/pricing/ e https://docs.github.com/en/actions/concepts/billing-and-usage .

## Dados e operação
`data/base.json`: snapshot herdado de 44 pessoas (38 em exercício), destaques de requerimentos de 2025 e novos totais documentais de 2025 e primeiro semestre de 2026. Não representa uma coleta completa dos mandatos. `scripts/build.py` valida entradas e gera `public/`, incluindo 44 páginas individuais. `scripts/check_sources.py` verifica páginas documentais, e `scripts/collect_totals.py` extrai números de três artigos fixos e sinaliza divergências; não publica mudanças sem revisão. Não descobrem automaticamente novos períodos nem coletam folha, presença ou votação. Uma falha de acesso não sobrescreve a base anterior.

`data/imports/modelo.csv` é o cabeçalho do formato normalizado. Copie para outro CSV em `data/imports/` e preencha após obter e conferir documentação oficial. Cada linha contém um agregado individual por indicador e período, não uma transação. Valores decimais usam ponto, sem separador de milhares. Campos: vereador_id (use IDs de base.json), indicador (cost, salary, staff, travel, projects, approved, attendance, information, city, other), periodo (2025 ou 2026-S1), valor, fonte (URL HTTPS oficial), criterio (definição e escopo), data_coleta (AAAA-MM-DD), cobertura (completa ou parcial), revisado (sim). A validação é estrutural, não certifica a autenticidade da fonte. Não use dados de teste em arquivos de produção.

Não some empenhado, liquidado e pago. Não calcule cost somando salário, folha ou diárias sem conferir sobreposição e escopo. Ausência de dado é null. Não use informações de cadastro atual como histórico partidário. Ranking geral e IDP estão deliberadamente indisponíveis até validar universo elegível, período de exercício, metodologia e comparabilidade. Dados de fontes com CAPTCHA ou aplicações JS dependem de exportação autorizada ou resposta do SIC. Não contorne restrições.

## Limitações
Não há base individual completa de gastos, folha, presença, proposições, votos nominais ou períodos de exercício. As páginas respectivas mostram estados de indisponibilidade e links. Sem notas inventadas. O monitor não atualiza automaticamente valores de fontes protegidas. Histórico por matéria, importação de transações, cálculo do IDP, ranking geral, auditoria de acessibilidade WCAG, canal próprio de correções e publicação em contas reais ainda pendentes. CSP usa scripts e estilos inline para manter a versão de arquivo único; antes de produção, considerar extração e hashes. Sitemap e URLs canônicas dependem do domínio final. Os perfis estáticos complementam o painel interativo, não substituem a coleta. Não foram testados todos os links externos, impressão e compartilhamento em ambiente hospedado.

## Frequência documental
A seção Frequência contém registros da primeira página dos 14 relatórios públicos de 2025 e fevereiro–maio de 2026, com fontes por linha. A coluna conjunta não permite inferir presença física. As inconsistências foram mantidas; nenhum ranking foi calculado. A coleta desta base foi manual, não automatizada.

### Versão 0.8
Os perfis organizam remuneração, frequência, atividade e votações em seções expansíveis. A seção Projetos e votações permite pesquisar registros documentais parciais. Os registros não representam a totalidade da produção; não inferir votos, pagamentos ou presenças ausentes. Consulte as fontes nos registros. O painel financeiro individual depende de dados efetivamente pagos ainda não extraídos. Para gerar a versão estática: `python scripts/build.py`. Publique a pasta `public/`. 
