# V2 — revisão independente de contenção contextual de risco

Escopo autorizado: revisão de fonte, testes locais com fixtures em memória, SQLite temporário e FastAPI TestClient in-process, sem rede, credenciais, tráfego real, aplicação de terceiros, infraestrutura, servidores ou efeitos externos. O revisor não implementou nem editou o código revisado. Nenhuma aplicação real foi auditada.

## Artefatos revisados (SHA-256)

- examples/risk_controls.py: 153961f3433f9d9caa19c4c7b49d12a38c938704d88e2fbfeeb0091a8f677fb5
- examples/risk_state_store.py: 23608120b2c13a613bc737b0c8f48a0f32561de84440c3b79008f81c0393de3d
- examples/fastapi_risk_boundary.py: b213dc337d895673b05534782892f641e5790deab82bf0646b28d6778792fc69
- tests/test_risk_controls.py: 6d77f156caf6beb5a1c6b0e1f24a34da84123cd3e67dba8fab5264268820ed56
- tests/test_risk_state_store.py: dcc3830e9e2190af00e4d543c78c1df28b1b1c74b260ee25681bed70b9eaaa04
- optional_tests/test_fastapi_risk_boundary.py: e990d63d11689a558a44d54e7201ae859f26515368d63799474567be13c31f55
- references/risk-state-store-lab.md: 1d2241487d3bb5fd907f59e547519d2733e899aa7910919f1d6940a82b644f3e
- references/fastapi-risk-lab.md: da03b84bebe1fabeddce83b949e42ef1ede500384a0d28ccaf917ed1564daac7
- policies/risk-response.md: cc034181e239df69a07e51a0b6889a5c46a9759e2bae9089e1a14baaac0661c1

## Execuções observadas

- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_risk_controls.py -v`: **19/19 aprovados**.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_risk_state_store.py -v`: **15/15 aprovados**.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s optional_tests -p test_fastapi_risk_boundary.py -v`: **9/9 aprovados** (aviso de depreciação TestClient/httpx conforme V1). Nenhuma porta aberta.

Contrato observado: negação por padrão; alerta verificado restringe apenas tenant e escopo selecionados; dispositivo desconhecido requer passo adicional sem global lock; identidade/auditoria indisponível impede ação sensível; gerações anteriores não liberam novo hold; alçada exige dois operadores declarados vigentes; persistência de restrição e auditoria atômicas no SQLite; rota fictícia altera exclusivamente contador local. Todos os contextos e origens são simulados.

## Achados demonstrados por testes independentes adicionais

| ID | Gravidade/confiança | Condição e evidência | Impacto e correção recomendada |
|---|---|---|---|
| V2-RISK-REV-01 | média/alta | Guard.release e Store.release recebem a mesma identidade aprovada duas vezes, em representação simultaneamente vigente e revogada, além de um segundo aprovador legítimo. Em fixtures locais, ambos retornaram True e removeram o hold. | Estado de autoridade contraditório é aceito como vigente; contrapõe RISK-05. Rejeitar lista ambígua de sujeitos (pelo menos identidades duplicadas contraditórias, preferencialmente qualquer duplicidade vinculada ao mesmo tenant), preservar restrição e testar. Não é demonstração de manipulação de autoridade em produção: o adaptador é de confiança e os contextos são fictícios. |
| V2-RISK-REV-02 | baixa/alta | Após liberação de um hold no Guard, trilha em memória retornou hold, duas linhas idênticas de approval (tenant, scope, generation), release, sem identificação dos aprovadores; o conjunto de aprovação é descartado. | Não permite reconstruir quem aprovou, contrariando requisito de evidência da política, mesmo no laboratório que pretende ilustrar decisões auditáveis. Vincular identificador sintético não secreto do operador ao evento de aprovação; no SQLite, tabela approvals mantém identidade, mas correlacionar evento com decisão confiável é recomendável, conforme privacidade. Não implica logs imutáveis ou retenção real. |
| V2-RISK-REV-03 | baixa/alta | ASGI usa dependência de identidade uma vez, antes de aquisição da trava do Lab. Um adaptador sintético cujo contexto fica inativo após a primeira consulta ainda produziu HTTP 200 e contador = 1, com uma consulta observada. | Ponto de efeito usa fotografia possivelmente antiga; o laboratório declara expressamente que não implementa autorização real, portanto limita-se a coerência da demonstração. Reconsultar contexto de forma consistente dentro da trava local imediatamente antes do efeito sensível, exigir mesma identidade/tenant e estado atual; testar revogação entre consultas. Em produção, ainda exige controle transacional/distribuído adequado. |

### Observações de documentação

A suíte opcional V2 importa FastAPI sem verificação condicional; a referência remete aos requisitos V1 que informam skips se dependências ausentes. Deve alinhar comportamento de ausência de dependência ou documentá-lo sem chamar erro de teste aprovado. Diferenciar sinal de risco por requisição (ex.: 423 de fotografia atual) de hold criado pela ação separada de origem verificada em Lab.signal; o sinal do resolvedor não persiste estado sozinho. Nunca alegar detecção de fraude, identidade ou bloqueio automático de instância real.

**Parecer inicial:** regressões existentes aprovadas; inconsistência de autoridade e reconstrução de aprovação exigem correção/decisão antes de aprovação do laboratório de alçada. O modelo ASGI tem ressalva de revalidação no ponto de efeito, conforme escopo. Todos os achados são de qualidade do contrato sintético e não de uma aplicação real. Encaminhados ao arquiteto; revalidação necessária após correções.

## Reavaliação após correções

**Versões corrigidas (SHA-256):**
- examples/risk_controls.py: 2d52095e2e07f160df78092c30c772773cc56dc1d1693562e54107715dc846d6
- examples/risk_state_store.py: 2e6de169a6df9b969b16d033e1e659c0841d49bc3ef11c8962978f4dada0d87a
- examples/fastapi_risk_boundary.py: 982c7fb4eb03641d75ee45899dbbaf5e955945f283d06d9ea1b8e7176dcf425a
- tests/test_risk_controls.py: b63f2d99e48b19560659255d522bf13c1698b11b661139b7e71e5d722cc837a7
- tests/test_risk_state_store.py: e55bd2778fcf8e0654fee8a0af3cf3717385cb5e244fdb812ed94068575d4ec1
- optional_tests/test_fastapi_risk_boundary.py: 64c45b4c7e5c26e0ce04df1cdbe53fd668f70e122c4e9169e2fa598395a763dd

Reexecução dos comandos das três suítes: **21/21 Guard, 17/17 SQLite e 10/10 ASGI**, todos aprovados. Fixtures adicionais reproduziram as condições iniciais:

- V2-RISK-REV-01: lista de autoridade contraditória é recusada nos dois modelos e hold permanece; a lista válida de dois operadores distintos permite liberação. **Verificado.**
- V2-RISK-REV-02: após a liberação, trilhas Guard e SQLite preservam referências de fixture r1 e r2 nas duas aprovações, vinculadas à mesma geração. **Verificado.**
- V2-RISK-REV-03: ASGI consulta novamente o adaptador; revogação após primeira resolução produz HTTP 403 e contador 0. **Verificado.** Continua sendo fotografia local e não transação de identidade distribuída.

## Suíte empresarial ASGI adicional

**SHA-256 observado:**
- examples/enterprise_asgi_suite.py: e80560c23dbb9e95d3d6237026fb80c787dfc2a0bff009ed1d934ad6e94fb2ca
- optional_tests/test_enterprise_asgi_suite.py: e09be2ca8ff0a7d70a79bc3499f88019726cc32875ffa7e362e7af1fd6abb4e7

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s optional_tests -p test_enterprise_asgi_suite.py -v` → **13/13 aprovados** em TestClient in-process, sem portas ou rede. Cinco contextos são checkout fictício/catalogação server-side e confirmação interna no ledger, relatórios com projeção e recuperação vinculada à identidade, elegibilidade de release sem deploy, documentos com isolamento por tenant e manutenção seletiva em memória. Não são cinco sites públicos, sistemas externos ou ambientes reais.

**Achados adicionais:**
- **ENTERPRISE-REV-01** (média, confiança alta, confirmado no laboratório): saldo de checkout e criação/retirada de relatório consultam a identidade somente no começo. Em teste adicional, um resolvedor artificial retornou identidade ativa na primeira consulta e passaria a inativa em segunda consulta. As três ações retornaram HTTP 200 sem reconsulta, e a retirada retornou linhas fictícias da própria empresa. A autorização de associação do ExportLab é atômica para seu banco, mas distinta de revogação de sessão/identidade do adaptador. Recomenda-se revalidar a identidade, sujeito/tenant e papel antes do efeito e antes de retornar conteúdo sobre recurso protegido, seguindo a política V1/V2, e adicionar regressão. A rota de consulta a candidato também usa identidade inicialmente resolvida; aplicar regra consistente. A fixture não prova falha de sessão em produto real.
- **ENTERPRISE-REV-02** (baixa, confiança alta, confirmado na fonte): método GET para retirada de relatório consome o registro de uso único e grava auditoria de liberação. Esse efeito pode ocorrer em uma navegação/prefetch legítimos antes de intenção explícita de consumo. Para padrão de engenharia, usar POST de retirada explícita ou separar ação de consumo conforme contrato; documentar efeito de falha na entrega e proteção CSRF quando aplicável. Não houve teste de navegador, CSRF ou acesso externo.

**Parecer atualizado:** os três achados de risco anteriores estão verificados após correção. Suíte empresarial possui duas ressalvas locais de consistência de sessão e semântica HTTP; encaminhadas ao arquiteto. Nenhum achado alto/crítico confirmado em sistema real, pois nenhum sistema real foi avaliado.

## Reavaliação da suíte empresarial ASGI

**SHA-256 observado:**
- examples/enterprise_asgi_suite.py: e3f6ddf23efe161a21aa9250ae51de7dcc69e7b234cef85534857bc1ad97edbe
- optional_tests/test_fastapi_enterprise_suite.py: 4379cd243b484bb02d91f43d064439c9e054d8ed344c2073369f6dc19582003a
- references/enterprise-asgi-suite.md: 75a934b9b591509e99ed45c48fc63bafb8eb6fae1ffb7aac049b1ebba51b6b42

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s optional_tests -p test_fastapi_enterprise_suite.py -v` → **17/17 aprovados**. Nome da suíte alterado e documentação correspondente atualizada. Importações opcionais guardadas à semelhança da V1.

**Verificação independente adicional:** resolvedor sintético em que primeira consulta é ativa e segunda é revogada resultou em 403 tanto para leitura de saldo quanto criação de pedido, preparação e retirada de relatório. Retirada negada não consumiu o relatório anteriormente preparado. O caminho GET antigo não retornou 200, GET na rota /claim retornou 405, e POST autorizado posterior entregou a projeção fictícia exatamente uma vez; repetição POST retornou 403. A regressão nova sobre candidato revogado também passou.

- ENTERPRISE-REV-01: **verificado no contrato sintético**. Revalidação local antes de efeitos de preparação/retirada e após leitura de saldo/elegibilidade, mesmo sujeito/tenant/papel e contexto atual. Não constitui atomicidade de sessão/efeito entre componentes distribuídos.
- ENTERPRISE-REV-02: **verificado**. Ação explícita POST de retirada de uso único; GET não consome.
- Ressalva da ausência de dependências opcionais em V2: importação agora condicionada e testes com skip, verificada pela leitura da fonte.

**Parecer desta reavaliação:** nenhuma inconsistência de alta prioridade confirmada no escopo sintético documentado. A decisão continua não equivalente a autenticação real, segurança de produção, auditoria externa, implantação ou garantia de atomicidade de identidade e efeitos distribuídos. Não houve execução de servidores ou rede nem modificação do código pelo revisor.
