# V2 — revisão independente de outbox, inbox e reconciliação

Data UTC: 2026-12-24T05:32:37Z. Revisão independente dos artefatos locais; exclusivamente bancos SQLite temporários e registros fictícios. Sem rede, conta, protocolo de provedor real, credencial, armazenamento persistente do sistema do usuário ou alterações nos módulos examinados.

| Arquivo | SHA-256 |
|---|---|
| examples/outbox_lab.py | 111f2e750099d3c5309239f61df2c9c8bfed1198f3ede9de1e3203f02273cba5 |
| tests/test_outbox_lab.py | ff143b0ef3ba05614c237ddcece5d416080c77a11c4093fd0b30b286453b13a2 |
| references/outbox-lab.md | 3a8c5144cc473cbf703d00a3b4894d7a9f3299ddfff392e570653892366b4fb1 |

## Suite e mecanismos verificados

Comando: `python -B -m unittest discover -s tests -p test_outbox_lab.py -v`. Resultado observado: **30/30 métodos aprovados**.

- A intenção e a outbox entram na mesma transação, com chave de pedido por tenant, unicidade de chave de efeito e validação de contexto quando repete pedido. Falha da inserção de fila desfaz intenção. Claims concorrentes usam transação de escrita; não habilitam reenvio automático de unknown.
- Mock registra primeira decisão terminal em banco independente, por chave e conteúdo; submit duplicado não cria segundo efeito local simulado. Timeout após commit independente deixa a intenção pendente até prova de reconciliação. Resposta normal de submit também não confirma.
- Reconciliação valida contexto completo e timestamps correlacionados (criação, claim, momento da observação), reação à ausência ou fonte indisponível, recibo por chave único, consistência com estado e rejeição de mudança terminal. Inbox, estado de intenção e encerramento local da fila são gravados na mesma transação; falha induzida antes do commit revertida.
- Reinicialização recria instâncias e conexões sem perder intenção/chave/lease/resultado. Não é prova de durabilidade sob queda física de energia, storage distribuído ou entrega externa exactly-once.
- Relógio recebe somente inteiro em faixa delimitada (sem booleanos). Expiração exata e tentativa anterior a claim negadas; lease expirado não volta à fila. A ressalva de reversão do relógio está abaixo.

## OUT-REV-01 — expiração observada não fica registrada em mark_unknown

- Gravidade proposta: baixa/média no laboratório, confiança alta. Afeta coerência do fencing local, sem produzir confirmação de sucesso ou segunda submissão.
- Local: `OutboxLab.mark_unknown` utiliza `lease_until > now` mas não executa `_expire` (ao contrário de claim/reconcile); não existe highwater temporal durável.
- Verificação independente: criar intenção em 100, claim em 101 com lease de 10 segundos. Tentar marcar incerteza em 111 (fim exato): retorna False e persistência ainda mostra leased. Reconstruir a instância do banco e chamar com relógio de fixture em 110: retorna True, estado passa a unknown pelo worker expirado.
- Resultado observado: `clock_rewind_after_expired_attempt=False True leased unknown`. Não houve novo claim, reenvio, confirmação ou alteração de qualquer dado real.
- Regra desejada: uma expiração já observada por guard não deve perder eficácia por retrocesso de relógio/restart. Persistir expiração no caminho mark_unknown antes da tentativa de UPDATE e/ou implementar highwater durável por banco e política de recusa de regressão temporal. Se introduzir highwater, definir atualização e recuperação diante de falha/rollback e manter timestamps independentes sob contratos próprios. Teste: primeiro observar vencimento, reconstruir instância, retroceder relógio de fixture e confirmar que o worker antigo permanece sem atualização privilegiada; caso normal/chave/recibo preservados.
- Estado: confirmado e encaminhado, pendente de decisão e validação. Clock distribuído não faz parte do modelo; a observação limita-se à coerência do fixture local.

## Limitação documentada: seleção da autoridade da reconciliação

A função recebe uma instância MockProvider de caminho distinto; não vincula a intenção a uma instância/identificador canônico persistido. Teste local independente de dois mocks confiáveis hipotéticos: mesma chave e contexto, fonte principal fictícia registra confirmed, alternativa registra rejected. Se a reconciliação receber a alternativa primeiro, estado local é rejected. Ao consultar a principal depois, a contradição é negada e o estado não é reescrito. Isso confirma que a imutabilidade é relativa à fonte selecionada e o laboratório pressupõe seleção confiável pelo chamador. Não constitui achado oculto de exposição: o guia explicita que fonte é fixture e produto real deve fixar a autoridade por configuração vinculada ao ambiente/conta/tenant, nunca por entrada do cliente. Para aproximar ainda mais da prática, pode-se vincular identificador de fonte confiável no registro durável e testar troca da fonte antes e depois do primeiro recibo; preservar decisão sobre falha de autoridade e migração.

## Parecer e limites

Atomicidade, dedup e estados observados em teste local estão sustentados pela implementação e suite. Coerência temporal adicional levantada em OUT-REV-01, que recomenda remediação e reteste; não há falha demonstrada que permita reenvio automático ou confirmação sem recibo da fonte fornecida. As provas não abrangem autorização de cliente real, associação criptográfica de recibos, integridade de PSP real, fencing de host distribuído, retenção de chave externa, auditoria imutável, saldo contábil, backup, réplica ou infraestrutura. Nenhuma vulnerabilidade em produção foi alegada.

## Revalidação independente após correção — 2026-12-24T05:33:59Z

| Arquivo | SHA-256 observado após correção |
|---|---|
| examples/outbox_lab.py | 111ebd0a0de888ed0d8952a505eee1d4014295ef5c7d427845b30806ee3e0dcc |
| tests/test_outbox_lab.py | dd91dab39884a070bc29d8a1cef858ceb0502bafd73751dd74b3b58144943caf |
| references/outbox-lab.md | 4932bd4361494c381cc132162f519f65ba54231d3cbf679640b319ea1c204a3b |

Mesmo comando da revisão inicial, **32/32 métodos aprovados**. Verificações independentes adicionais em TemporaryDirectory:

- OUT-REV-01 **corrigido/verificado**: tentativa de mark_unknown no fim exato do lease retornou False, estado persistido passou para unknown; instância reconstruída e relógio retrocedido um segundo, mark_unknown antigo ainda False e novo claim retroativo Denied. Posterior recibo válido da autoridade configurada confirmou legitimamente, sem reenvio.
- Expiração e piso persistidos mesmo se a transação de negócio seguinte sofre rollback: trigger sintético impede nova inserção da fila depois do piso chegar ao vencimento; intento anterior permaneceu unknown; reinício e tentativa de worker antigo com relógio retroativo recusada. Confirma separação entre observação temporal e transação de negócio.
- Seleção da fonte **fortalecida/verificada**: fonte não vinculada recusada, vinculação explícita da autoridade de fixture aceitou somente a autoridade escolhida, tentativa de rebind para mock distinto Denied, mock alternativo com registro terminal incompatível não finalizou intenção pendente. Reconstrução das instâncias reteve identidade e binding; recibo da autoridade válida confirmou uma vez.
- Limitações persistentes explícitas: piso durável local não protege contra restauração de snapshot antigo; ID de fixture não autentica um PSP nem protege contra substituição/cópia da base ou adulteração de processo confiável. A seleção deve ser baseada em identidade autenticada da fonte num produto real. Não se promete exactly-once externo.

Observação editorial encaminhada: apêndice de revisão descreve as mudanças corretamente, mas a seção de evidência principal ainda informava 30 métodos no hash acima; atualizar para 32 no pacote final.

**Parecer final de escopo:** problema temporal reproduzido originalmente corrigido e melhoria de seleção de autoridade verificada. Nenhum defeito significativo adicional observado dentro do contrato sintético local de relógio e mock confiáveis. A suite e as verificações complementares sustentam a integração do exemplo ao pacote, não a promoção para produção ou certificação.
