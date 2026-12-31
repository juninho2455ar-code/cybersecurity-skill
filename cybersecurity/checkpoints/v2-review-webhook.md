# V2 — revisão independente de admissão de evento financeiro

Data UTC: 2026-12-24T05:36:53Z. Escopo: fixture local, dados fictícios em arquivos SQLite temporários; nenhuma API, webhook, rede, provedor, segredo, autenticação externa ou credencial real. Revisão de código, contratos, testes e referência; nenhum arquivo revisado foi alterado.

| Artefato | SHA-256 |
|---|---|
| examples/webhook_boundary.py | ffc8c096de77a1340bc43ea2703f574cfacef5ea341a0d404e6583451c64dc86 |
| tests/test_webhook_boundary.py | 8a9c490ef23493fbc18b890b86a93dcadf30b823ba7134e9d113acf35093789d |
| references/webhook-boundary-lab.md | 360f76a9f2e493b2f1311bec6dbce988cee95d6acff6042b910acea8300d696a |
| examples/ledger.py (dependência) | bfcdbb181551194cd505817649f6aff2787f7632f8d5d49500f917d144abe4e9 |

## Evidência executada

Da raiz da skill, `python -B -m unittest discover -s tests -p test_webhook_boundary.py -v`: **12/12 métodos aprovados**.

O body precisa ser bytes não vazios de até 4096 bytes antes de chamar o verificador injetado. O mesmo objeto de bytes passa pelo verificador antes do parser. O parser rejeita duplicatas, constantes JSON não finitas, forma incorreta, conjunto inesperado de campos e valor não inteiro. O contexto tipado de fixture exige estado verificado, ambiente de teste, provider e account de tipo string. O mapa do servidor determina o lojista, valor, moeda e contexto do provedor; os valores não vêm diretamente do cliente no lançamento. O ledger confere cobrança existente, contexto, idempotência e estados em transação. Eventos pending não creditam.

Verificação independente de falha: trigger local fictício impede inserção no diário ao aplicar fato paid. O erro SQLite propagou, saldo continuou (0, 0) e eventos continuaram vazios; não ocorreu sucesso nem perda parcial de atomicidade. O laboratório não trata erro de infraestrutura como resposta HTTP: o adaptador real deve diferenciar recusa de negócio de indisponibilidade/estado indeterminado e sanitizar resposta/logs.

## WEBHOOK-REV-01 — escopo de deduplicação exige exclusividade de conta↔lojista

- Gravidade proposta: média no laboratório, potencial maior na integração financeira; confiança alta para comportamento da fixture.
- Local: `Boundary.__init__` copia as bindings sem validar cardinalidade; `Ledger._event` usa chave primária (provider, merchant, event), com comentário que pressupõe uma conta PSP mapeada exclusivamente ao merchant.
- Verificação independente com fixture servidor deliberadamente incoerente: um provider/account associado a dois merchants através de duas intenções distintas, mesmo ID de evento para os dois contextos de intenção e retorno verificado confiável de fixture. Resultado observado: paid/paid e cada merchant recebeu 100 unidades sintéticas. Na direção reversa, dois accounts distintos para o mesmo merchant/provider, mesmo ID de evento independente no namespace de cada conta: a segunda intenção foi recusada após a primeira, saldo sintético de 100 em vez de duas cobranças legítimas.
- Não representa falsificação de evento/autenticação real; o problema é configuração incompatível com o namespace escolhido para deduplicar no ledger. Em produção, o namespace deve ser definido pelo PSP.
- Correção dentro do modelo didático: validar no provisionamento bijeção (provider, account) ↔ (provider, merchant), permitindo vários intents da mesma dupla mas rejeitando duplicidades cruzadas. Definir obrigação de um mapa canônico e consistente entre instâncias/serviços e globalmente único para intent do laboratório. Se a aplicação real precisar de múltiplas contas por merchant ou vice-versa, a chave durável do ledger e registro de eventos devem incluir o namespace de conta e demais componentes pertinentes. Testar duas configurações incoerentes e configuração legítima de duas intenções da mesma dupla.
- Estado: confirmado em fixture, encaminhado para correção.

## WEBHOOK-REV-02 — conta vazia é aceita se configuração incorreta repetir o valor

- Gravidade proposta: baixa/média no laboratório; confiança alta.
- Local: validação de `VerifiedContext.account` confere apenas tipo string; `IntentBinding.provider_account` não validado previamente.
- Verificação independente: conta vazia no contexto verificado de fixture e no vínculo configurado do servidor; evento com restante válido foi aceito como paid, crédito sintético 100. Não é prova de qualquer identidade real e não demonstra autenticação burlada.
- Correção: validar identificadores não vazios/canônicos, limites, provider/account/merchant/intent e valores monetários/moeda no provisionamento; validar também os identificadores retornados pelo verificador, além de igualdade. Erros de configuração impedem operações, não tornam contexto desconhecido compatível.
- Estado: confirmado em fixture, encaminhado para correção.

## Documentação outbox correlata

Verifiquei a atualização de `references/outbox-lab.md`: contador de evidências corrigido para 32 métodos, apêndice de revisão registra piso temporal durável e identidade sintética de fonte vinculada; declara explicitamente que não são assinatura/auth de PSP, nem proteção contra substituição/cópia do armazenamento ou restauração anterior. Coerente com revisão independente anterior (checkpoint v2-review-outbox).

## Parecer

Mecanismos de tamanho, parsing, contexto, projeção, idempotência local e rollback refletem a suite, incluindo teste complementar de falha no armazenamento. Os dois gaps de configuração/namespace merecem remediação e reteste antes de aprovar o exemplo. A própria referência deixa claro que verificador injetado não verifica assinatura/segredo/tempo/replay, não autentica provedor e não integra recepção durável ou rede; conclui apenas invariantes de admissão e ledger sintético. Nenhuma vulnerabilidade em produção foi alegada.

## Revalidação após correção — 2026-12-24T05:37:43Z

| Artefato | SHA-256 pós-correção |
|---|---|
| examples/webhook_boundary.py | c7dfd63f59fc26a9e4d20055c608548b6d06e15ce801bc23ef0be731d7f46cbd |
| tests/test_webhook_boundary.py | 90b26eacff7981c03d7cb0b7472a71a1593b5acd659e680f4642434a20d3e315 |
| references/webhook-boundary-lab.md | 360f76a9f2e493b2f1311bec6dbce988cee95d6acff6042b910acea8300d696a |
| examples/ledger.py | bfcdbb181551194cd505817649f6aff2787f7632f8d5d49500f917d144abe4e9 |

Comando anterior reexecutado: **15/15 métodos aprovados**.

- WEBHOOK-REV-01 **verificado corrigido no âmbito de um mapa confiável**: construtor rejeita (provider, account) associado a mais de um merchant e direção inversa. Ensaio complementar incluiu mapa legítimo com duas intenções para a mesma dupla conta/merchant e intenção de outro tenant/provider-account. Eventos distintos da mesma dupla e o mesmo ID em duas contas distintas válidas foram aceitos; replay idêntico da primeira não duplicou crédito. Saldos sintéticos finais: 200 e 100, respectivamente.
- WEBHOOK-REV-02 **verificado corrigido**: identidades vazias, acima de limite, não conformes ao identificador e configurações incorretas de moeda/valor (incluindo booleano e valor fora de limite) recusadas. Dez variantes de configuração inválida ensaiadas sem qualquer crédito; quatro variantes de contexto (conta vazia, longa, inválida e conta diferente do vínculo) também recusadas.
- A validação está no construtor do adapter e no retorno tipado confiável da fixture. Não autentica o remetente e não prova que configurações de múltiplos processos/instâncias compartilham o mesmo mapa; o produto deve manter mapa autoritativo canônico, protegido de mudanças não autorizadas, e usar namespace durável apropriado. O laboratório pressupõe IDs de intenção globalmente únicos dentro desse mapa. Não usar múltiplas contas por merchant/provider nem múltiplos merchants por conta/provider com a chave atual do ledger.
- A referência preserva explicitamente a distinção entre fixture e autenticação real; no hash indicado ainda não explicitava a restrição de mapa canônico/bijeção. Recomendada inclusão dessa restrição na documentação final.

**Parecer final de escopo:** os dois gaps reproduzidos na versão anterior estão corrigidos e verificados sob o contrato local e confiável do exemplo. Nenhum defeito significativo adicional observado na revalidação. A validação de um mapa confiável não autentica PSP, conta, assinatura, evento, clock ou infraestrutura real, e não comprova que todas as instâncias usam a mesma configuração. O módulo pode seguir para o gate geral do pacote com essas limitações.
