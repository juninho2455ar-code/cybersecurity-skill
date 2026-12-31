# Laboratório: intenção durável, outbox, inbox e reconciliação de resultado incerto

## Escopo e objetivo

Exemplo local em Python 3.11+ (somente stdlib):
[implementação](../examples/outbox_lab.py), [testes](../tests/test_outbox_lab.py).
Dois bancos SQLite temporários separados simulam o sistema local e a fonte
externa. A operação é uma reserva fictícia de unidades, não movimentação
financeira. Não usa rede, conta, PSP, segredo, credencial, webhook ou deploy.

Este exemplo complementa (não integra automaticamente) os laboratórios de
ledger e alçadas. O objetivo é preservar a intenção e o estado indeterminado
quando a operação externa pode ter ocorrido. Não demonstra exactly-once
externo, nem permite inferir que um timeout cancelou a operação.

## Modelo de confiança e transações

- Autoridade local registra intenção de negócio identificada por organização,
  ID de pedido, recurso, quantidade e chave durável de idempotência.
- Banco local registra intenção e fila numa única transação SQLite
  (`BEGIN IMMEDIATE`, parâmetros SQL vinculados, restrições de unicidade).
- Worker identifica uma tentativa por token de lease, ID de worker e contador.
  Os identificadores são fixtures internas, não credenciais de autenticação.
- Mock independente registra resultado terminal e referência de recibo por chave
  idempotente. Primeira decisão prevalece; mesma chave com outro conteúdo falha.
- Reconciliador consulta esse mock autorizado diretamente. Não existe função
  pública que aceite um booleano “verificado” enviado pelo navegador.
- Recibo, atualização de estado da intenção e encerramento da fila são
  registrados na mesma transação local. Repetição do mesmo recibo é no-op.

## Máquina de estados

| Intenção | Outbox | Transição |
|---|---|---|
| pending | queued | intenção e fila inseridas atomicamente |
| pending | leased | claim exclusivo, lease de 1–60 segundos |
| pending | unknown | resposta incerta ou lease expirado |
| confirmed | complete | somente resultado terminal canônico reconciliado |
| rejected | rejected | somente rejeição terminal canônica reconciliada |

O relógio interno é injetado para testes. Expiração no instante
`now == lease_until` já impede atualização do worker antigo. Claim expirado não
volta automaticamente à fila: o efeito pode ter sido efetuado antes da perda de
resposta. Ausência de resultado mantém pendente, sem novação da chave.
Conservar resultado indeterminado também após falha ao consultar a fonte.

Mesmo resposta normal de envio não altera a intenção para confirmada. A
reconciliação exige correspondência de chave, organização, pedido, recurso,
quantidade, estado e horário do resultado. Recibo de outro contexto ou
mudança de resultado terminal gera falha, não mudança silenciosa.
A chave e a intenção persistem em novo processo/conexão.

## Exercício reproduzível

Da raiz da skill:

```bash
python -B -m unittest discover -s tests -p test_outbox_lab.py -v
```

Cenário de referência, executado por teste:

1. Armazenar intenção mais outbox em transação.
2. Claim do worker com lease de dez segundos.
3. Mock grava efeito independente e lança TimeoutError após o commit.
4. O estado local segue pendente, mesmo após reinício.
5. Ao expirar, lease torna-se unknown; novo worker não reenvia.
6. Reconciliador consulta o efeito já registrado e confirma transacionalmente.
7. Consulta repetida não cria segundo recibo nem segundo efeito.

Testes criam arquivos temporários e os removem pela suíte. Não use caminhos
de bancos reais. Não execute com credenciais de produção.

## Evidências

Consulta interna e execução local em 2026-12-24 UTC:
**32 métodos de teste aprovados**, incluindo:

- atomicidade da inserção de intenção e fila com falha induzida da segunda;
- concorrência por chave de pedido, por claim e por reconciliação;
- expiração exata, rejeição de stale token e ausência de reenvio automático;
- commit independente seguido de resposta perdida;
- restart antes do envio e após perda de resposta;
- resposta normal sem confirmação prematura;
- ausência de evidência, indisponibilidade da fonte e resultado tardio;
- repetição da tentativa no mock e repetição de recibo sem duplicação;
- conflito de contexto/horário e corrupção simulada de recibo terminal;
- rejeição terminal que não pode se transformar em sucesso por nova tentativa;
- rollback de inbox e estado local, seguido de recuperação por consulta;
- metadados e leases inválidos.

O resultado é de testes locais do exemplo, não auditoria de aplicação externa.
A revisão independente do pacote e a validação de adaptações reais são distintas.

## Limitações e integração real

- O mock tem resultados imutáveis e deduplicação por chave. Provedores reais
  podem ter retenção limitada de chaves, estados intermediários, eventos
  atrasados/out-of-order e consultas sujeitas a atraso; confirme contrato.
- Recebimento independente não substitui autenticação do PSP, autorização,
  assinatura de webhook, validação de conta/ambiente ou conferência de valor,
  moeda e destinatário. O tipo MockProvider e a escolha da fonte são fixtures.
  Em produção, a fonte de reconciliação deve ser fixada por configuração
  confiável e vinculada ao contexto autorizado, nunca escolhida pelo cliente.
- A API do mock pode receber claim antigo para simular uma chamada já em voo.
  Não fornece garantia distribuída de fencing. Um sistema real precisa
  controlar envio, expiração, cotas, timeout e a janela de corrida.
- Não há reenvio nem resolução automática de unknown sem evidência. Uma
  política de operação deve atribuir responsável, alertar por idade do
  pendente, estabelecer prazos, consultar fonte autoritativa com intervalos
  limitados e exigir autorização para eventual compensação/novo envio.
- O recibo local não é diário contábil, prova criptográfica de origem ou
  auditoria imutável. Em operação financeira, vincule à reserva e ao ledger
  por transação apropriada, garanta trilha e reconcilie extratos e saldos.
- Este laboratório não inclui migrações, replicação, filesystem corrompido,
  limite de disco, retenção, recuperação de backup, HA, clock distribuído ou
  concorrência de múltiplos hosts; SQLite local não garante equivalência.
- Não há retry infinito; as operações SQLite usam timeout local de 5 s. Uma
  falha de infraestrutura deve propagar e manter o último estado persistido.
  O chamador real precisa de classificação de falhas e limites de recursos.
- O teste de restart reconstrói instâncias/conexões; não simula falha física
  de energia. A falha transacional é induzida por trigger em DB temporário.

## Controles e fontes

| Controle | Demonstração | Limite |
|---|---|---|
| FIN-04 | chave persistida, contexto imutável | contrato externo não implementado |
| FIN-05 | inbox único e resultado único no mock | não atualiza saldos |
| FIN-07 | estados terminais não regridem | não modela todos os estados PSP |
| FIN-09 / RES-03 | timeout após commit, unknown, consulta posterior | nenhum efeito real |
| RES-01 | falha de transação e rollback | sem simulação de infraestrutura real |
| RES-04 | concorrência, reinício, recibo duplicado | sem broker distribuído / DLQ |
| RES-07 | atomicidade de recibo e estado local | recibo não equivale à trilha de auditoria |

Fontes oficiais já registradas pela pesquisa do pacote em **2026-12-24**;
aplicabilidade ao exemplo, não declaração de conformidade:

- [SQLite Transactions](https://www.sqlite.org/lang_transaction.html) e
  [Isolation](https://www.sqlite.org/isolation.html), docs contínuas: transação
  explícita, bloqueio de escrita e isolamento local de conexões.
- [Python 3.12 sqlite3](https://docs.python.org/3.12/library/sqlite3.html):
  conexões, binding de parâmetros e transações; código declara 3.11+.
- [Stripe Idempotent requests](https://docs.stripe.com/api/idempotent_requests)
  e [Webhooks](https://docs.stripe.com/webhooks), documentação contínua:
  semântica e retenção específicas de um provedor. Nenhuma integração aplicada.
- [OWASP Business Logic Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Business_Logic_Security_Cheat_Sheet.html),
  documentação contínua: invariantes de negócio e controle do servidor.

Registro de versões e fontes adicionais:
[payments-sources.md](payments-sources.md).
Políticas:
[payments.md](../policies/payments.md),
[resilience.md](../policies/resilience.md).

## Revisão V2: tempo e origem
A expiração observada de lease passa a ser persistida separadamente de outra transação de negócio; uma marca durável do maior tempo observado impede voltar a autorizar worker antigo depois de retrocesso/reinício. Uma chamada com tempo anterior ao piso é recusada, sem retornar trabalho; a tentativa permanece em estado desconhecido quando a expiração foi observada. Não garante continuidade de relógio após restauração de snapshot anterior. Também se registra uma identidade sintética do mock explicitamente vinculada ao banco local, sem permitir que outro banco de fixture escolha o próprio resultado. Esse ID não é assinatura, não autentica PSP e não protege contra substituição/cópia do armazenamento; integração real deve definir origem autorizada, identidade, ambiente e autenticação verificável.
