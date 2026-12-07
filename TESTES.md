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
