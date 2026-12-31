# V6 — revisão independente dos laboratórios financeiros

Três revisores separados examinaram implementações novas e reproduziram problemas exclusivamente nas fixtures locais. Não houve PSP, dinheiro, host externo ou MongoDB real.

| Módulo | Defeito reproduzido | Correção e regressão |
|---|---|---|
| Node/SQLite | Snapshot realizava três SELECTs independentes, podendo misturar saldos pré-commit com lote e mensagem pós-commit de outra conexão. | Transação de leitura única; regressão controla interleaving de duas conexões SQLite em WAL e confirma snapshot consistente. 24/24 testes revalidados. |
| Python/SQLite | Auditoria comparava operações aos lançamentos esperados, mas não verificava todo lançamento real contra uma intenção; par órfão balanceado podia passar. | Conferir conjuntos de grupos nas duas direções, exatamente uma abertura válida por conta e moeda. Regressões para grupo órfão balanceado e abertura duplicada. 25/25 revalidados. |
| MongoDB (adaptador simulado) | Valores mutáveis de contexto/valor de pedido eram relidos após await e retry, podendo divergir da intenção persistida. | Captura imutável dos escalares, validação antes da transação e uso exclusivo do snapshot no callback. Dois testes de mutação/retry aprovados e revalidados: 15/15 no total. |

Ressalva Python documentada: namespace de idempotência por tenant impede efeito com outra intenção, mas diferença de resposta pode sinalizar ocupação de uma chave dentro do tenant; não afirmar isolamento completo de metadados. Em projeto real considerar escopo por titular/conta ou chave opaca emitida pelo servidor, conforme arquitetura.
A revisão dos laboratórios não certifica o aplicativo do usuário, PSP, contabilidade, MongoDB ou infraestrutura distribuída. A quantidade de testes internos não é o número de vulnerabilidades reconhecidas na comparação de código.
