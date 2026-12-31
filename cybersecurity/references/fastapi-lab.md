# Laboratório opcional de fronteira HTTP/ASGI com FastAPI

**Arquivos:** [fastapi_boundary.py](../examples/fastapi_boundary.py), [test_fastapi_boundary.py](../optional_tests/test_fastapi_boundary.py). **Propósito:** complementar o laboratório Node de objetos lógicos com uma execução real de roteamento ASGI, injeção de dependência, schema Pydantic, handlers de erro, projeção de resposta e middleware HTTP. O teste usa cliente in-process: não abre porta, não usa rede, não instala dependências nem consulta projeto real.

## Como executar

As dependências opcionais precisam já estar instaladas no ambiente de teste autorizado. Não são necessárias para os testes padrão da cybersecurity. Se ausentes, a suíte opcional registra skips. Na construção, versões observadas:

| Componente | Versão observada |
|---|---|
| Python | 3.12.16 |
| FastAPI | 0.141.1 |
| Starlette | 1.6.0 |
| httpx | 0.28.1 |
| Pydantic | 2.13.4 |
| AnyIO | 4.14.2 |

As versões são observações do ambiente, não recomendação de pin de produção nem garantia de manutenção. A execução em 2026-12-24 (UTC) produziu um aviso de depreciação do uso de httpx pelo TestClient dessa versão de Starlette; o teste rodou e aprovou. Revisar compatibilidade da matriz de dependências antes de atualizar. Nenhuma instalação foi necessária.

```sh
python -m unittest discover -s optional_tests -p test_fastapi_boundary.py -v
```

**Resultado observado:** 18 testes aprovados, 0 falhas, sem rede. Não iniciar Uvicorn nem disponibilizar a aplicação deste laboratório. O objetivo é verificar uma fronteira ASGI local.

## Fluxos testados

| Interface | Controle |
|---|---|
| GET /v1/organizations/{tenant}/documents/{document_id} | Lê registro por organização e objeto; papel permitido, identidade ativa e revalidada após leitura, antes de revelar a existência ou ausência; DTO de saída explícito |
| PATCH /v1/organizations/{tenant}/documents/{document_id}/review | Papel reviewer/owner da organização; origem HTTPS esperada, schema estrito e transição draft→reviewed com revalidação no ponto de efeito da fixture |
| Outros métodos/rotas | Não encaminhados às funções de domínio; resposta de erro genérica |

Os dois tenants têm o mesmo identificador local de documento: isso testa que o ID isolado não é contexto autorizado. Viewer lê mas não revisa. A organização e papel não são derivados de cabeçalho de privilégio; a dependência confiável retorna a identidade atual. DocumentView projeta campos específicos; notas internas de canário não devem aparecer nas respostas. Erro de validação padrão é substituído por categoria genérica sem refletir o corpo inválido. O middleware acrescenta Cache-Control privado e no-store inclusive em erros.

A chamada `create_app()` **sem resolver injetado** nega toda operação protegida. Somente na suite, um resolver recebe o identificador de fixture `X-Lab-Session` e consulta um dicionário local de identidades previamente construídas. Esse cabeçalho é um mecanismo **exclusivamente de teste** e não um sistema de autenticação para copiar à aplicação. O resolver da aplicação real precisa verificar credencial estabelecida, sessão e privilégios atuais; não confiar em valores do cliente como autoridade.

## Limites e adaptação obrigatória

- O exemplo tem apenas o conjunto fechado de duas ações de documento; não é RBAC/ABAC completo. Identidade, login, cookie, token, MFA e recuperação não são implementados.
- Comparação exata de um único header Origin com configuração do servidor é camada complementar para mutação baseada em sessão. Não é solução completa de CSRF; adotar proteção do framework conforme o mecanismo real de autenticação.
- O parser/framework processa o JSON e valida modelos. Limites de body antes do parse, Content-Type restrito, chaves JSON duplicadas e outros contratos de entrada precisam de decisão adicional. A demonstração não processa uploads, conteúdo renderizado ou URLs.
- O armazenamento local é Map/dicionário com lock no processo. A callback de revalidação na mutação é executada antes do commit sintético; não representa atomicidade de revogação distribuída nem demonstra concorrência de banco. Produto exige política no efeito transacional e avaliação de condições de corrida; não pode assumir que o lock do exemplo protege serviço distribuído.
- Falha de armazenamento antes da alteração não produz mutação na fixture; uma falha após commit é indeterminada, sem retry automático e sem alegar rollback. Não há ledger ou reconciliação financeira nesse laboratório.
- Headers do middleware podem ser sobrescritos por proxy/CDN. Não valida HTTPS de produção, confiança no proxy, host, topologia, browser, CORS, cache de dados ou integrações externas.
- Erros são sanitizados mas não há pipeline de logs/alertas. Integrar observabilidade redigida, correlação, retenção e resposta a incidentes reais, conforme a política do pacote.

Para um projeto FastAPI, use [adaptação por stack](web-stacks.md), [checklist](../checklists/web-release.md), [política da aplicação](../policies/application.md) e [critérios](review-gates.md). Fontes oficiais rolling consultadas em 2026-12-24: [Depends](https://fastapi.tiangolo.com/tutorial/dependencies/), [routers](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [TestClient](https://fastapi.tiangolo.com/tutorial/testing/) e [overrides de dependências](https://fastapi.tiangolo.com/advanced/testing-dependencies/). O laboratório usa somente objetos de teste e não instala overrides de autenticação global no aplicativo real.
