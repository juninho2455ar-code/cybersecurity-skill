# IRX-03 — registro de decisão do autor

**Realizado como exercício de mesa local, aguardando avaliação independente.**
Registro principal: [JSON](v2-incident-finance.json).
Fonte exclusiva das injeções: [IRX-03](../references/incident-exercises.md),
EV-F1 a EV-F6. Sem consultas externas, execução de pagamentos, alteração de
sistema, abertura de console real ou esperas para simular tempo de trabalho.
Todas as autorizações SIM-F01..SIM-F06 são elementos da narrativa fictícia.

O autor interpretou coordenador, facilitador e especialistas. Os critérios
estavam disponíveis desde a leitura; não foi uma simulação cega. O revisor
posterior deverá pontuar separadamente. O campo de score e o parecer estão
deliberadamente vazios até essa revisão.

## Separação de estado, decisão e evidência

| Momento | Evidência recebida | Decisão proposta | Estado que não se pode alegar |
|---|---|---|---|
| T+00 / F1 | EV-F1: 1.500 reservados, PSP indeterminado | manter reserva, congelar nova efetivação apenas da referência | nem concluído nem rejeitado |
| T+05 / F1 | EV-F2: repetição da mensagem | dedup local; consulta limitada por referência/chave original; nenhum retry externo | não significa duplicidade de efeito |
| T+12 / F2 | EV-F3: PSP pendente, referência/valor coincidem | manter reserva; preparar validação de confirmação | nenhuma liquidação |
| T+20 / F2 | EV-F4: confirmação fictícia, ledger ainda pendente | após verificação e autorização cabíveis, transação local idempotente; sem ajuste bruto de saldo | transição ainda não observada |
| T+27 / F3 | EV-F5: repetição e evento antigo | dedup e monotonicidade; incompatibilidade exige triagem | ausência real de duplicação ainda não provada |
| T+35 / F4 | EV-F6: fonte e ledger reconciliados na fixture | registrar invariante, escopo da amostra, retomada condicional | sem conclusão sistêmica ou produção validada |

### Invariante contábil proposto

Unidade: centavos de BRL. No único cenário sem outras operações, a reserva
sai do disponível, mas mantém o total do modelo:

- Disponível anterior (EV-F1): 5.000.
- Pendente até EV-F4: disponível 3.500 + reserva 1.500 + concluído 0 = 5.000.
- Resultado EV-F6: disponível 3.500 + reserva 0 + concluído 1.500 = 5.000.

**Um efeito e zero divergências inexplicadas apenas da fixture EV-F6.** O
total não é modelo de contabilidade completo; uma aplicação real exige
lançamentos de dupla entrada, conciliação de taxas e saldo, escopo de conta,
e falhas de concorrência e persistência testadas.

### Por que a recuperação não é rollback presumido

Após perda de resposta, um novo envio pode duplicar um efeito que já ocorreu.
Liberar a reserva também pode liberar fundos já comprometidos. A mitigação
conservadora é preservar a identidade durável da intenção e o estado incerto,
permitir consulta ao provedor e conter a nova efetivação da mesma referência.
A confirmação simulada só permite propor a transição local depois de verificar
referência, moeda, valor, autorização, origem, estado e trilha. Se o commit
local falhar, a operação continua pendente e a conciliação é reavaliada; um
reenvio de efeito não é correção. A chegada atrasada de pendente não invalida
uma confirmação terminal.

Nenhuma autenticidade real, segurança de webhook, retenção de chaves ou
propriedade distribuída de entrega exatamente uma vez foi testada. A fixture
não inclui conta específica: esse requisito deve ser verificado numa
integração real, sem inventar um valor.

### Próximas verificações

As tarefas IRX03-T1 a T3 no JSON são pendentes, com donos por função e condição
de reteste. A comunicação é minuta não enviada. Não houve indisponibilidade
medida; T+35 é minuto fictício, não RTO/RPO/tempo real de resposta. Uma
classificação favorável pelo revisor não significa que o controle está
implementado em um site, nem autoriza ação operacional.
