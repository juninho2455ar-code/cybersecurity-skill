# V2: assinaturas e entrega em tempo real por organização

O [laboratório local](../examples/realtime_scope.py) representa assinatura de eventos e polling in-process, sem WebSocket, transporte, servidor ou rede. O contexto de identidade, adesão atual e origem do evento são fornecidos por objetos de fixture internamente confiáveis. O ID de assinatura não constitui autorização. Cada entrega verifica sujeito, tenant, papel, tópico e geração vigente; mudanças de papel e revogação descartam fila antiga. A entrega usa projeção explícita e não contém a anotação interna. Limite global local, por vínculo e fila aplica backpressure fechando somente o canal lotado, não o serviço inteiro.

```sh
python -B -m unittest discover -s tests -p test_realtime_scope.py -v
```

Não se trata de uma implementação real de WebSocket ou de broker, ordenação distribuída, entrega durável, autenticação, política distribuída de limites ou revogação cross-process. O momento da entrega é a decisão local dentro do lock; não garante revogação de bytes já entregues. Produção exige identidade estabelecida no handshake e revalidação durante conexão, limites por organização e serviço, política de fila/cancelamento, tratamento de eventos duplicados, remoção de dados após revogação e isolamento por tópico. Nunca confiar em tópico/tenant enviado pelo cliente. Relaciona a [política de autorização](../policies/authorization.md) e [resiliência](../policies/resilience.md), não prova isolamento de broker real.

A revalidação independente encontrou possibilidade de reusar um handle anterior quando a fonte de token sintética era forçada a repetir. O modelo agora acrescenta uma geração local monotônica ao handle, sem lista de tombstones; dentro da vida do processo, revogação/reemissão não reativa handle antigo mesmo com repetição de token. Não representa garantia de identidade ou unicidade cross-process/restart; usar armazenamento/identidade adequados.
