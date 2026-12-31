# cybersecurity V7 — aplicação completa, isolamento e correção verificada

Data: 24/12/2026 (Brasília). V6 preservada integralmente. O foco é separar descoberta de código, medição da correção e provas de runtime. Nenhuma produção, credencial, dinheiro real ou instância pública foi usada.

## 1. Expansão em aplicações públicas de treinamento
- **NodeGoat** commit c5cb68a7084e4ae7dcc60e6a98768720a81841e8: 31/31 arquivos de runtime funcional próprio definidos no escopo revisados, incluindo rotas/DAOs, templates e scripts; 45/111 arquivos gerais integralmente revisados e 66 exclusões justificadas. 14 causas de vulnerabilidade estática, 7 lacunas e 5 hipóteses. Não é teste cego ou runtime.
- **Juice Shop** commit 2ce4a9b3f6eabb27affe2cdb80cee71958142ac2: 119 arquivos backend + 235 frontend inventariados. 233 revisados/fluxos funcionais rastreados, 41 parciais, 80 exclusões justificadas, zero sem classificação. Backend: 28 confirmações estáticas condicionais, 2 discrepâncias estáticas sem impacto validado, 1 hipótese, 5 lacunas. Frontend: 9 achados estáticos, 1 hipótese e 2 observações distintas de vulnerabilidade; sobreposições entre camadas não devem ser somadas como causas independentes. **Juice Shop ainda não é auditoria integral**, devido áreas parcialmente rastreadas, dependências/runtime não validados. Os dois projetos já haviam sido usados na V6; expansão não constitui teste novo cego. [Cobertura e relatórios](references/expanded-source-review-v7.md).

## 2. MongoDB real
Binário oficial MongoDB 8.0.37 e driver PyMongo 4.15.5 verificados por hashes do fornecedor e preparados em pasta privada, sem instalação de sistema. Host Debian 13 não está comprovadamente na matriz suportada do binário Debian 12. O processo falhou na inicialização com SIGABRT/tcmalloc antes de abrir o replica set. **0 de 6 testes reais executados**; suíte opt-in preparada, sem sucesso fictício e sem contorno do ambiente. As melhorias posteriores de segurança da fixture foram revistadas estaticamente, não relançadas. [Evidência, causas não presumidas e instruções](references/mongodb-real-v7.md).

## 3. Descoberta livre e medição de correção
**Lumen Books**, aplicação de domínio sintética completa (contas/tenants, SQLite, cache, fila durável, créditos, exportações e arquivos privados), código sem perguntas que indiquem a resposta. Autor independente congelou key e testes. Dois revisores em contexto separado receberam código inteiro + requisitos, apenas um recebeu a snapshot V7 da skill. Ambos identificaram 6/6 causas conhecidas sem abrir o gabarito. Extras condicionais separadas. Não há gabarito negativo completo para medir precisão de descoberta livre, nem vantagem demonstrada da skill neste conjunto.

Dois engenheiros independentes geraram patches com base nos respectivos relatórios congelados, sem abrir testes privados. Após congelar ambos os patches, reexecutamos a suíte independente idêntica:
- Antes: 19/25 aprovados e 6 falhas.
- Depois com skill: 25/25 aprovados, 6 falhas corrigidas, 0 regressões dos testes antes aprovados.
- Depois sem skill: 25/25 aprovados, 6 falhas corrigidas, 0 regressões.
Nenhuma falha persistente, erro ou skip nos dois patches. Esta é evidência de correção em laboratório, não prova de efeito causal superior, ausência de outras falhas ou robustez de um banco real. [Relatório e artefatos](references/lumen-books-v7.md).

## 4. Isolamento ponta a ponta
Modelo corrigido + adaptador FastAPI em processo testado em 18 métodos HTTP; SQLite, cache, fila, arquivos privados e exportações conectados na mesma fixture. Dependência de identidade nega por padrão, override sintético só nos testes. Verificações de contexto, revogação, pagamento, concorrência, proteção de resposta e erro sanitizado. 25 testes de domínio agora integram regressão da versão entregue. Matriz de 18 propriedades local, não 18 novos testes independentes, verificada por gate de declaração. Sem identidade/Mongo/Redis/PSP real ou distribuição entre hosts. [Matriz e guia](references/tenant-isolation-e2e-v7.md), [relatório de correção](references/lumen-books-v7.md).

## 5. Melhorias da skill, validação e limites
- Inventário AST Python e arquivos/hash de JS/TS/HTML/SQL para leitura manual, sem alegar parsing de outras linguagens.
- Regras permanentes de isolamento em seis superfícies e comparação de correção por suíte congelada. Novos controles AUTHZ-11 e GATE-09.
- Gate/suíte revistos independentemente, correções de escopo/versão/ambiente, exclusões contraditórias, identidade de testes, perda de aprovação e política de conexão Mongo.
- **978 testes internos aprovados** (72 novos, 6 opcionais MongoDB não incluídos). Python padrão 828, piloto 15, Node 66, ASGI opcional 63 e YAML opcional 6. [Log](checkpoints/v7-source-run.log); [guarda CPython](checkpoints/v7-offline.log): 897 métodos Python e ASGI/YAML, zero eventos de socket bloqueados observados no processo, não é atestado de egress de subprocesso ou SO.
- 163 controles internos, 85 com referência laboratorial parcial, 78 requerem evidência de projeto; nenhum verificado integralmente num projeto de produção.

Use o ZIP inteiro, confira manifesto e README, invoque cybersecurity com checkout e escopo autorizado. Para o próximo estágio, execute testes reais em MongoDB compatível e autorizado, além das tecnologias concretas do seu projeto. A revisão de fonte e testes precisam ser repetidos no ambiente real autorizado antes de promover dinheiro, pagamentos e dados sensíveis. Sem aprovação automática ou garantia de invulnerabilidade. A validação final de ZIP será registrada na entrega.
