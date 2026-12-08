# 0.13 — atualização integrada
- Workflow diário com Ubuntu 24.04, diagnóstico Infogram/TCE, atualização validada de projetos, tentativa de coleta financeira, reconstrução e publicação condicional.
- Requerimentos e registros anteriores preservados; dados financeiros ainda dependem de validação real.

# 0.5 — 07/12/2026
- Mantido design 0.4 e cadastro anterior.
- Totais financeiros da Câmara 2025 e indicadores consolidados 2025/2026-S1.
- Comparador 2–4 pessoas, filtro de período, exportação com cobertura, status de fontes, composição partidária e páginas estáticas.
- Importação de agregados revisados, build e verificação documental agendada.
- Não integrados gastos individuais, presença, votações, proposições detalhadas, IDP ou rankings completos.

## 0.6 — Frequência documental
533 registros transcritos de 14 relatórios públicos. Não equivalem a presença física. Nenhuma alteração no índice de desempenho.

## 0.7
- Frequência documental agora integrada aos perfis interativos, páginas individuais e comparador. Somas parciais com ressalvas e links mensais; sem inferir presença física.
- Referência legal de subsídio bruto mensal de 2025 (Lei 16.449/2024), separada de pagamentos efetivos.
- Dados financeiros individuais e totais legislativos não extraídos continuam indisponíveis. Painel Infogram consultado, mas sem dados tabulares legíveis no ambiente de pesquisa.

## 0.8 — Evidências e organização de leitura
- 113 registros documentais (71 votos, 21 pedidos de informação, 18 projetos, 2 emendas, 1 requerimento) e 28 agregados parciais importados, sem confundir amostra e total.
- Perfis com três indicadores principais, detalhes recolhíveis, fontes junto a cada registro e navegação responsiva. Páginas estáticas também reorganizadas.
- Área de atividade com busca, filtros e carregamento em lotes de oito. Comparador mais compacto.
- Referência documental sobre ausência de verba de gabinete e limites de cargos; valores efetivamente pagos permanecem não verificados. Nenhum ranking de eficiência publicado.

## 0.9
- Adicionados 45 vínculos de autoria a proposições com fonte oficial; 158 evidências e 59 agregados importados. Contagens documentais de protocolos distintos exibidas como limites inferiores, não totais.
- Links diretos para os painéis de 2025/2026 e página de serviços de transparência.
- 11 testes unitários, busca, comparador, CSV, perfil, filtros, paginação e seis larguras aprovados localmente. Acesso ao site hospedado e à folha dinâmica não confirmado neste ambiente.

## 0.10
- 25 processos de diárias auditados, com fonte, datas e referências de empenho e pagamento; 44 contagens documentais conciliadas.
- Integração ao perfil, comparador e CSV. Não foram obtidos valores efetivamente pagos.

Também foram conciliados os cinco processos de diárias do primeiro semestre de 2026 (44 contagens adicionais, três vereadores com processos no anexo). O CSV contém os 30 processos dos dois períodos.

Subsídios legais de 2026 confirmados no Ato da Mesa nº 1/2026 (R$ 21.398,56; presidência R$ 25.086,36), separados de pagamentos efetivos.

## 0.11 — robô de coleta pública experimental
- Chromium via GitHub Actions, leitura de tabelas e dados incorporados de Infogram, CSV explícito e tentativa de reconciliação de extratos de empenho.
- Fonte Betha adicional, diagnóstico do TCE e Power BI, relatório por execução.
- Validação estrutural de agregados parciais, preservação dos dados anteriores, commit apenas se houver campos novos, modo diagnóstico.
- Nenhum novo pagamento ou total real foi obtido nesta execução local (rede indisponível). A coleta ao vivo é pendente.

## 0.14
- Importador de pagamentos de diárias TCE, com checagens de identidade, órgão, período, referência e valor efetivamente pago.
- Consulta de exercício na folha EloWeb e tentativa de leitura dos dados públicos filtrados.
- Validação automatizada de requerimentos e aprovações com identificação inequívoca do gráfico.
- Relatório de cobertura por indicador integrado ao workflow principal.
- Sem novos valores financeiros reais confirmados. Mantidas as limitações de cobertura e do IDP.

- Cadastro de servidores: 38 gabinetes, 314 vínculos e remuneração cadastral; tabela e CSV separados do gasto efetivo.

- Folha oficial de dezembro de 2026: 36 registros parlamentares, 38 equipes nominais, 315 vínculos. Relatórios detalhados conciliados com a folha geral. Transferências institucionais por exercício sem somar a exportação duplicada. Importador reutilizável, painel e CSV mensais, integração nos perfis existentes.

## Folha Betha automática
- Consulta mensal paginada a partir de janeiro de 2025, validação por totalizadores e integração ao workflow diário.
- 77 testes locais, incluindo resposta real parcial do HAR com identificadores substituídos.
- Acesso remoto e estrutura efetiva da consulta de servidores ainda não validados.
