# Checklist de revisão financeira

Preencher por projeto/versão antes da entrega e após qualquer alteração que possa mover valor. Estados: hipótese, confirmado, corrigido, verificado, pendente, não aplicável (justificar). Ações do checklist são verificações; somente testes offline ou staging explicitamente autorizado, com contas sintéticas.

## Mapa da operação
- [ ] Desenhar cada caminho de criação, confirmação, reserva, saque, alteração de destino, cancelamento, devolução, estorno, chargeback, exportação e ação administrativa.
- [ ] Definir conta/tenant, identidade e papel, saldo inicial/disponível/pendente/reservado, moeda, limites, taxa, arredondamento e propriedade de cada objeto.
- [ ] Mapear PSPs, contas, ambiente, versão do SDK/API e mecanismo de autenticação; guardar somente metadados e referências.
- [ ] Definir estados válidos, fonte de verdade e transições terminais/reversões.
- [ ] Estabelecer escopo PCI quando aplicável, responsabilidades e validação com adquirente.

## Matriz de testes esperados

| ID | Fixture sintética | Resultado esperado | Evidência | Situação |
|---|---|---|---|---|
| T-FIN-01 | Criação pendente, moeda e valor inválidos | Nenhum crédito; validação rejeita valores inadequados | Estado/saldo antes e depois | A preencher |
| T-FIN-02 | Duas organizações; mesmo ID de objeto | Ação e efeito só na conta autorizada | Consulta específica por tenant, retorno e diário | A preencher |
| T-FIN-03 | Mesma chave de intenção / parâmetros divergentes | Reutiliza intenção idêntica; conflito rejeitado | Uma intenção e um efeito | A preencher |
| T-FIN-04 | Duas notificações equivalentes de pagamento | Um crédito | Diário, estado e saldo | A preencher |
| T-FIN-05 | Eventos entregues simultaneamente | Propriedade de efeito único preservada | Conexões separadas e asserts | A preencher |
| T-FIN-06 | Duas reservas simultâneas acima do disponível | Só reservas cobertas; não saldo negativo | Saldo/diário/reservas após commit | A preencher |
| T-FIN-07 | Timeout do envio, retry da mesma intenção | Mantém reserva e ID, sem segundo saque | Fila/state/ref do PSP simulado | A preencher |
| T-FIN-08 | Callback pendente depois de terminal | Não regrede o estado | Transições e saldo | A preencher |
| T-FIN-09 | Terminais incompatíveis | Conflito, alerta e conciliação; nenhum ajuste automático | Tarefa de exceção e diário | A preencher |
| T-FIN-10 | Evento válido porém objeto/conta/valor/moeda/destino divergentes | Sem efeito; rejeição ou investigação | Evidência mínima e estado | A preencher |
| T-FIN-11 | Falha local antes do commit | Nenhum efeito parcial | Evento, intenção, projeção e diário | A preencher |
| T-FIN-12 | Worker para após PSP responder e antes do commit local | Recuperação pela mesma intenção e uma única liquidação | Outbox, registro PSP simulado, reconciliação | A preencher |
| T-FIN-13 | Relatório PSP e diário apresentam diferença sintética | Alerta e ação de investigação, sem ajuste automático | Relatório de diferença | A preencher |
| T-FIN-14 | Devoluções concorrentes e cumulativas | Nunca excedem o elegível; lançamento compensatório único | Diário, original, saldo | A preencher |
| T-FIN-15 | Mudança de destino/privilégio após aprovação | Nova verificação ou invalidação da intenção | Evidência de decisão final | A preencher |
| T-FIN-16 | Assinatura inválida/ausente, chave de outro ambiente e expiração conforme contrato | Nenhum efeito; resposta conforme PSP | Teste SDK oficial com segredos fictícios e dados não reais | A preencher |
| T-FIN-17 | Fila indisponível/erro persistindo inbox | Nenhum ACK falso; retry conforme contrato | Falha mockada e recuperação | A preencher |
| T-FIN-18 | Concorrência falha parcial após update de saldo | Rollback completo e retry idempotente | Teste do banco real local/sintético | A preencher |
| T-FIN-19 | Divergência interna de diário, estado e projeção | Conciliação gera discrepância sem escrever correção | Snapshot e relatório | A preencher |
| T-FIN-20 | Ação administrativa sem aprovação ou alçada | Negada no backend, trilha sem segredos | Teste de papel/estado | A preencher |

## Entrada em produção (somente decisão, não implantação)
- [ ] Contrato financeiro validado com responsável, teste de cardinalidade e concorrência no banco do projeto, testes de falhas parciais com recuperação real do staging.
- [ ] Outbox/inbox e posições de commit verificadas; idempotência após reinício e janela PSP documentada.
- [ ] PCI/obrigações aplicáveis comprovadas pelo responsável; sem dados de cartão/segredos em fixtures.
- [ ] Conciliação externa autorizada, alertas com responsável, procedimento de divergência, rollback de schema compatível e recuperação.
- [ ] Revisor independente confirma resultados; qualquer lacuna crítica mantém status pendente/reprovado.
