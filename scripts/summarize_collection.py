import json
from pathlib import Path
from collections import Counter
x=json.loads((Path(__file__).resolve().parents[1]/'reports/coleta.json').read_text())
print('# Resultado da coleta pública\n')
for label,k in [('Candidatos extraídos','candidate_count'),('Novos registros na base automática','new_records'),('Divergências preservadas','conflicts'),('Empenhos com pagamentos reconciliados','paid_expenses_verified')]:print(f'- **{label}:** {x[k]}')
print('\nRegistros continuam parciais; zero candidatos não significa zero gastos. Não há índice geral validado.\n')
print('| Fonte | Estado | Tabelas | Candidatos |\n|---|---|---:|---:|')
for k,v in x['sources'].items():print(f'| {k} | {v["state"]} | {v.get("tables",0)} | {v.get("candidates",0)} |')
print('\nBaixe o artefato `relatorio-coleta` para análise dos registros e fontes. O relatório não contém HTML bruto.')
