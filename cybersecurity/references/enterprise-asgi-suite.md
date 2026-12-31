# V2: cinco contextos web reais em ASGI, sem servidor público

Os cinco contextos são aplicações fictícias locais executadas através do FastAPI TestClient in-process. Não são cinco sites de terceiros, nenhuma porta pública é aberta. Todos os objetos de identidade vêm de adaptador sintético, não identidade real. O produto deve adotar autenticação, proteção de sessão, origem, validação, autorização e integração real apropriadas.

| Contexto | Propriedade observada |
|---|---|
| Gestão de contratos | Recurso e projeção por tenant através de rota ASGI, outro tenant negado. |
| Checkout | Preço e quantidade vêm de catálogo servidor, campos de preço/pago externos rejeitados, confirmação injetada por fixture duplica zero efeitos. |
| Relatórios | Projeção mínima, retirada de objeto com autorização atual, revogação e outro tenant negados. |
| Administração de risco | Hold restringe o efeito administrativo e preserva leitura autorizada; nenhuma manutenção real. |
| Revisão de release | Recalcula elegibilidade de evidências e revisão atual, nunca promove ou implanta código. |

```sh
python -B -m unittest discover -s optional_tests -p test_fastapi_enterprise_suite.py -v
```

Usa [implementações locais](../examples/enterprise_asgi_suite.py), [FastAPI de autorização](fastapi-lab.md), [FastAPI de contenção](fastapi-risk-lab.md), [exportação](data-export-lab.md), [release](release-decision-lab.md) e o ledger sintético da política financeira. Sem PSP, tráfego, login real, banco de produção, entrega persistente, rede distribuída ou ataques. O teste de confirmação é chamada fictícia interna, não webhook real. A cópia de checkout não implementa chave de intenção fornecida por integração ou recuperação financeira; só o objeto de laboratório existente verifica idempotência do fato. IDs são gerados pelo módulo padrão; não constituem prova de identidade. Limitações incluem rate limits, origem/CSRF de um fluxo real, observabilidade e integração de identidades. Não copiar o exemplo como produto completo.
