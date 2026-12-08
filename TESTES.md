# Testes da versão 0.13
30 testes locais passaram em `python -m unittest discover -s tests -v`. Incluem replay dos gráficos do relatório real #4, casos sintéticos de atualização de contagens e fechamento de período, rejeição de inconsistências, preservação de dados e modo sem escrita. Build gerou 44 perfis e 299 indicadores importados. YAML interpretado por PyYAML, Python validado por AST. A execução real da rotina integrada e o deploy por commit automatizado ainda não foram testados. Não há confirmação de novos valores financeiros.

# Testes executados
- Python unittest: 11 testes passaram (base, importação, zero explícito, duplicidade, revisão, ID desconhecido, valores negativos, NaN, presença >100, contagem fracionária, URL insegura).
- Chromium via Playwright com conteúdo HTML carregado diretamente: 38 cards ativos, busca sem acento, modal e fechamento, 44 perfis no filtro geral, troca de período, balanço 2026-S1, comparador com quatro pessoas e download CSV.
- Larguras 360, 390, 768, 1024, 1440, 1920: nenhuma rolagem horizontal no documento; nenhum erro JavaScript capturado durante o teste.
- Limites: navegação file:// bloqueada pela configuração do navegador no ambiente; teste realizado com set_content. A rede do ambiente não resolve os domínios oficiais, portanto os scripts de coleta HTTP não foram testados contra fontes ao vivo. A pesquisa documental foi realizada separadamente. Não houve deploy real, teste WCAG completo ou verificação de todos os links e funcionalidades.

## 0.7
- 11 testes Python e rotina Chromium de busca, modal, comparador, exportação e seis larguras passaram.
- Teste específico do perfil Angelo Vanhoni: 10 linhas em 2025, soma 120 na coluna combinada, 0 faltas descontadas; 4 linhas e soma 46 no primeiro semestre de 2026; referência legal de 2025 exibida; comparador atualizado; sem erros JS no teste e sem estouro do modal a 390 px. Os relatórios são os registros já extraídos na versão 0.6, não nova auditoria de cada PDF.

### 0.8
11 testes unitários passaram (incluindo importação e registros de evidência); navegador Chromium via Playwright: busca, perfis, comparador com quatro pessoas, CSV, troca de período e largura geral em seis resoluções. Teste adicional `tests/profile_check.py`: perfil Angelo Vanhoni, abertura e fechamento das seções, largura do diálogo aberto em seis resoluções, busca por evidência, filtro de votação, paginação e ausência de erros JS. A navegação file:// é bloqueada no ambiente de teste; HTML carregado diretamente via set_content. Não comprova publicação ou coleta automatizada externa.

## Versão 0.9
Executados localmente: `python -m unittest discover -s tests -v` (11/11), `python scripts/build.py`, `python tests/browser_check.py`, `python tests/profile_check.py` (OK; 360, 390, 768, 1024, 1440, 1920 px). Sem validação ao vivo de portais dinâmicos ou da publicação na conta do usuário.

0.10: 12 testes unitários aprovados; 6 larguras de navegador sem overflow da página, busca, comparador, CSV e dois perfis com contagem e remuneração legal conferidos.

## 0.11
- 20 testes unitários aprovados, incluindo oito novos testes do coletor (tabelas, períodos, CSV, valores pagos, duplicidade e conflitos, validação da origem e integração da base).
- Build real gerou 44 perfis e 147 registros manuais preservados. O navegador local validou 38 cards ativos, busca, perfis, comparador de quatro pessoas, CSV e seis larguras sem overflow do documento. YAML analisado localmente.
- Rede local não resolve os domínios oficiais; o coletor não foi executado ao vivo e nenhum novo valor real foi incorporado. GitHub Actions e deploy externo não foram executados nesta conta. Fixtures de testes não entram na base de produção.

- Chromium: fixture HTML inserida com set_content, extração DOM via Playwright e normalização de seis linhas sintéticas aprovadas. A tentativa de navegar até URL pública interceptada foi bloqueada pelo administrador do ambiente; não testou acesso externo.

## 0.14
39 testes unitários aprovados: 30 herdados, seis novos de pagamentos TCE (arquivos sintéticos) e três de requerimentos (replay do relatório real #4 e casos controlados). YAML interpretado e scripts compilados. Build: 44 perfis, 299 registros. O ambiente não resolveu o domínio pit.tce.pr.gov.br e a tentativa de obter o arquivo direto via ferramenta de download não foi bem-sucedida; não houve teste ao vivo desta revisão. Nenhuma nova informação financeira real incorporada. Aprovação, presença física, votos integrais, gastos totais e IDP não estão completos.


Revisão TCE: 64 testes unittest aprovados; testes de navegador local, comparação, CSV, 38 ativos, 44 perfis e larguras 360 a 1920 px passaram. Teste de integração com o arquivo original Despesa de 2025: 1168 empenhos da Câmara lidos; 26 de agentes políticos; 25 processos conciliados; R$ 21.160,00 líquidos. Não houve acesso à rede a partir do ambiente local, e não foi executado o workflow no GitHub.

- Importação real dos três XLS de dezembro de 2026: 586 registros reconciliados por nome e valores brutos/líquidos; totais conferem com os relatórios. Teste de cobertura, totais e integração estática acrescentado. 72 testes unitários locais. Não validado no GitHub nem download automático das folhas.

## Betha
77 testes locais aprovados. A captura de novembro contém 20 de 36 registros e os totalizadores de R$ 767.184,44 bruto e R$ 561.661,48 líquido; o teste verifica que essa página parcial não pode ser publicada como folha completa. Paginação adicional simulada e rejeição de duplicatas e somas divergentes. A API remota não foi alcançada por falha DNS; sem garantia de execução no GitHub.
