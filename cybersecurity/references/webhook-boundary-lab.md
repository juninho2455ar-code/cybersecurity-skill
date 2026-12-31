# V2: fronteira de admissão de evento financeiro

O [modelo local](../examples/webhook_boundary.py) recebe bytes limitados e entrega os bytes originais a um adaptador de verificação **injetado de teste**, antes de parsing do conteúdo e de efeitos. A decisão usa vínculo do servidor entre intenção, conta, ambiente sintético, provedor, moeda, valor e lojista, e projeta apenas fatos aceitos para o ledger local. Um resultado não reconhecido, corpo fora do contrato, valor/conta divergente, resposta de verificação indisponível ou ambiente não esperado não confirma cobrança. Evento pendente não credita. O ledger demonstra idempotência local.

```sh
python -B -m unittest discover -s tests -p test_webhook_boundary.py -v
```

**Limitação crítica:** a fixture não verifica assinatura, certificado, segredo, mTLS, autenticidade real, timestamp, replay do provedor, inbox, outbox, callback HTTP, recepção, latência, armazenamento ou conciliação externa. O retorno tipado da fixture é premissa, não evidência de autenticidade. Aplicação real precisa seguir documentação oficial e verificador/biblioteca do provedor para sua versão, não copiar este booleano, e precisa implementar recepção durável e reconciliação com fonte autorizada. Não há chamada externa nem valor real. A [política financeira](../policies/payments.md) continua a fonte de decisão de arquitetura.

A revisão V2 restringiu o mapa de configuração a identificadores canônicos/não vazios, quantidade válida e associação bijetiva entre (provedor, conta PSP) e (provedor, lojista) **dentro do mapa canônico confiável desta fixture**, pois o ledger do laboratório vincula unicidade ao provedor e lojista. Intenções têm IDs não ambíguos. Arquiteturas que permitem várias contas PSP no mesmo lojista, ou uma conta com vários lojistas, precisam de namespace de deduplicação e vínculo de efeito adequado incluindo o identificador de conta/provedor, não podem simplesmente reutilizar esta regra. O mapa confiável global é premissa, não autenticação real do PSP.
