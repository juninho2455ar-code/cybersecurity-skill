# V6 — fluxo financeiro sintético integrado em Node.js

**Escopo:** laboratório local executável em Node.js, usando `node:sqlite` e `worker_threads`. Nenhuma rede, dinheiro, provedor real, segredo, conta bancária ou aplicação de terceiros. É um exemplo de invariantes e falhas verificáveis, não um sistema contábil regulatório, uma implementação de autenticação/autorizações reais ou um conector de produção.

Arquivos: [modelo, fronteiras de serviço e worker](../examples/node-financial-workflow.mjs), [testes sintéticos](../tests/node-financial-workflow.test.mjs).

## Modelo e invariantes

- Inteiros exatos em centavos, BRL, limites deliberados de valores e **sem ponto flutuante monetário**. O valor inicial de cada tenant é limitado para que os saldos derivados permaneçam representáveis exatamente.
- Cada efeito registra dois lançamentos com sinais opostos e soma zero: abertura, reserva, liquidação ou liberação. Os saldos de disponível, reservado e liquidado são derivados dos lançamentos; a conta de abertura fecha a soma.
- Escopo de tenant e papel vêm de um **adaptador confiável e sintético**, nunca de campos livres do cliente. O destinatário precisa estar provisionado pelo servidor para aquele tenant. Não há endpoints HTTP, IdP, cadastro ou KYC; não reutilize o objeto de contexto como mecanismo real de autenticação.
- A chave de idempotência identifica a intenção imutável `tenant + operação`, vinculada ao valor, moeda e destino. Repetir os mesmos dados não cria nova reserva; dados divergentes são recusados.
- A reserva e a mensagem pendente são persistidas na mesma transação SQLite, com FK e restrições de identidade. `BEGIN IMMEDIATE` serializa alterações concorrentes no laboratório. A decisão final e a mudança da mensagem para concluída também são gravadas na mesma transação.
- O segundo banco SQLite representa um provedor fictício com resposta autoritativa e efeito persistido, deduplicado pela mesma chave persistente. Ele não compartilha a transação do ledger. Timeout após gravação no provedor mantém a reserva, com estado local desconhecido; nunca vira liberação ou sucesso inventado. Interrupção após aceite e antes de salvar o estado local é reconciliada por consulta autoritativa.
- A resposta precisa corresponder novamente à intenção do worker (tenant, operação, moeda, valor e destino) antes de alterar qualquer lançamento. Resultados terminais repetidos não geram novo efeito; resultados contraditórios são recusados.
- Uma falha inesperada de consulta/envio marca incerteza e propaga erro. Não se tenta compensar com movimentações fictícias. Neste stub, repetir solicitação após consulta sem resultado é permitido **somente** com a mesma intenção e chave, porque o contrato do provedor simulado prevê idempotência durável. Em um PSP de verdade, é indispensável verificar a documentação, prazos de deduplicação e semântica de consulta; ausência de resposta não prova rejeição nem ausência de efeito.

## Testes observados

Executado em Node.js v24.24.0, ambiente POSIX, SQLite do módulo padrão:

```sh
node --test tests/node-financial-workflow.test.mjs
```

23 testes aprovados na primeira construção e 24 após a correção de snapshot, incluindo:

1. lançamento inicial equilibrado e isolamento de entidades;
2. unidades monetárias inválidas, moeda, autorização sintética, campos extras e destino não provisionado;
3. reserva e outbox atômicos, idempotência após reabertura, conflito de chave e saldos insuficientes;
4. rollback antes de commit;
5. aceitação e rejeição autoritativas, timeout **depois** da aceitação, reabertura para reconciliação, interrupção dentro da transação final e falha de dependência;
6. duplicação de mensagens e fatos, resposta com intenção divergente, contradição terminal e isolamento da resposta entre tenants;
7. **três testes concorrentes com workers reais**, cada um abrindo uma conexão independente ao mesmo banco SQLite e iniciando por uma barreira de memória compartilhada: disputa por saldo insuficiente, mesma intenção simultânea, processamento simultâneo da mesma mensagem. Todos verificam que só existe um efeito financeiro válido e que o saldo conservado coincide com o ledger.

Os testes usam bancos temporários e os removem após a execução. Não alteram um projeto ou banco do usuário.

## Limites de adoção

- Indução de falhas por exceções e persistência/reabertura demonstram propriedades do modelo, não garantias de recuperação após falha física, perda de disco ou indisponibilidade de rede.
- O worker não implementa agendamento, alçada, revisão manual, autenticação de eventos, assinatura, política de tentativas, observabilidade, retenção de chaves ou concorrência distribuída entre hosts. Destinos são provisionados manualmente no fixture, sem fluxo de alteração/revogação.
- O estado desconhecido deve continuar visível e impedir compensações indevidas; um sistema de produção precisa de fila durável, recuperação de mensagens, política explícita de retry, reconciliação, auditoria e decisão autorizada em divergências.
- O módulo SQLite local reproduz a atomicidade do livro de lançamentos e do outbox, mas não mede MongoDB, PostgreSQL, provedores externos, isolamento de réplica ou infraestrutura real. Reproduzir os mesmos invariantes em testes de integração com o banco e contrato efetivamente utilizados.
- Fonte do projeto deve ser previamente autorizada e desconhecida não deve ser executada. Este código próprio do pacote é um exercício defensivo.

Documentação oficial de referência: [Node SQLite](https://nodejs.org/api/sqlite.html), [Worker threads](https://nodejs.org/api/worker_threads.html), [SQLite transações](https://www.sqlite.org/lang_transaction.html), consultadas/indicadas em 24/12/2026. Valide APIs e suporte na versão instalada; a execução medida foi v24.24.0.

A leitura de snapshot usa uma única transação de leitura, garantindo coerência local entre saldos, lotes e mensagens mesmo com outra conexão confirmando uma reserva entre consultas.
