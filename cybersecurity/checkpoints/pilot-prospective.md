# SENTINELA — avaliação prospectiva independente (piloto sintético)

Data observada: 2026-12-24 UTC. Ambiente: Python 3.12.16 stdlib. Skill selecionada por descrição e domínio SAAS (autorização por tenant, exportação e auditoria). Este é um teste de comportamento da skill por um agente diferente de seus autores; a correção do próprio piloto ainda necessita de outro revisor.

## Decisão e escopo

**Dois achados confirmados no código-base, corrigidos localmente, 15/15 testes finais aprovados. Gate: indeterminado** até revisão independente do patch e aceite de risco. Não é teste de produto ou ambiente real. Autorização registrada em README.md, scope.json, inventário, fluxos, papéis e cobertura. Nenhuma rede, senha, dados reais, serviços externos, produção ou teste de carga; apenas chamadas unitárias e injeção controlada de falha local.

## Controles e achados

| ID | Prioridade | Evidência anterior | Correção e resultado |
| --- | --- | --- | --- |
| PILOT-001 / RES-07 + OBS-06 | Média, impacto de integridade limitado ao label sintético | workspace_service.baseline.txt:38–39 grava label antes de append. Baseline: test_audit_failure_preserves_business_state falhou | Estado de registro e trilha preparado em cópias privadas. Publicação conjunta somente após ambas as etapas. Testes de append indisponível, append seguido de falha, storage indisponível e retry aprovado. Corrigido; revisão independente pendente. |
| PILOT-002 / AUTHZ-01 | Baixa, papel futuro/desconhecido provisionado internamente e recurso limitado ao tenant | workspace_service.baseline.txt:23 checa vínculo, não papel reconhecido. Baseline: test_unknown_role_default_denied falhou | Allowlist de editor/viewer para leitura, consistente com exportação. Teste de papel desconhecido e fluxos legítimos aprovados. Corrigido; revisão independente pendente. |

Não se observou violação de tenant ou elevação pelo campo Actor.role. A fonte confiável de papel é o mapa atual de memberships da fixture; o ator é contexto previamente confiável (não prova de autenticação). Ambos tenants têm o mesmo record ID e só acessam a própria projeção de label. Viewer não renomeia. Owner preservado. Revogação de vínculo na fixture nega operações subsequentes. Input inválido/membro sem vínculo ausentes não alteram estado. A auditoria guarda nome da operação, tenant e referência de registro; não inclui label ou credenciais.

## Evidência reproduzível

- Antes: `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`; 12 testes, 10 aprovados, 2 falhos; baseline-tests.log. SHA-256 da fonte original: `e9cbf35212856c6e8375abcc21c8ba76879e797067fb2d41394fb083133163de`.
- Depois: `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`; 15/15 aprovados; final-tests.log. SHA-256 da fonte corrigida: `49a91d175d9d4cb0efbc747bcef09cfb4c1b817a7cad1cb96fd964ee5e95a61f`. SHA-256 dos testes: `6122fd7bc709d9e54acdd06e32803b026424fada0062362b4c0cb1f321cb5abe`.
- Verificador de escopo do pacote: `check_scope.py scope.json` → declared_active_scope / sem inconsistências, scope-check.log. É verificação textual, não autorização.
- Gate: `review_gate.py gate.json` → indeterminate, 10 controles, 3 categorias de evidência de testes, 2 achados corrigidos ainda sem validação independente; 0 blockers; gate-result.log. Não há aceitação inventada. O status indeterminado é esperado.
- A matriz coverage.csv detalha os controles selecionados e não aplicáveis ao laboratório. Findings em findings.json. O código-base está em workspace_service.baseline.txt para rastreio/rollback exclusivamente local; ele contém os dois defeitos e não é candidato a implantação.

## Risco residual

O par de efeitos é publicado em uma única referência no processo Python, sob RLock nos métodos. Não é transação durável, prova de concorrência distribuída ou solução de persistência; propriedades de introspecção e mapa de roles continuam mutáveis como suporte à fixture e não devem ser interfaces de aplicação. Não foi testada mutação concorrente de membership nem falha de processo. Não foram verificadas identidade real, sessões, recuperação, MFA, DB, audit sink externo, retenção/monitoramento, produção, deploy ou exigências regulatórias. O dono deve solicitar revisão independente do patch e, para um projeto real, implementar regra com autorização no servidor, transação/outbox conforme arquitetura e testes pertinentes. Nenhuma certidão de segurança.

## Avaliação da skill

**Pontos fortes observados:** navegação por domínio direcionou às políticas de autorização, resiliência e observabilidade; o requisito de efeitos observáveis orientou teste que distingue erro de não mutação; negação padrão levou ao teste de papel desconhecido; matriz e evidências limitaram os achados; o gate recusou-se a aprovar sem revisor.

**Fricção de uso reproduzida:** o passo 1 orienta usar templates/inventory.json + flows.csv. A versão de check_inventory.py lida no piloto exige outro schema (environment, components estruturados, operations, stores, identities e flows). Executá-lo sobre o inventário preenchido segundo o template principal devolveu incomplete com nove mensagens, inventory-check.log. Se for um schema web complementar, declarar isso no SKILL/README e apontar para o exemplo inventory-web-sample.json; senão alinhar schemas. Também findings.json gerado pelo template finding.json precisa adaptação para gate (non_waivable, test_ids para status verificado e estrutura de exception). Recomenda-se documentar campos e transformação, ou fornecer template único. O gate informa claramente que a presença textual das referências não autentica evidências.

A independência deste piloto se refere à avaliação prospectiva da skill; não à revisão do patch que este mesmo agente escreveu.

## Atualização da coordenação
O revisor independente verificou as duas correções conforme [registro](review-pilot.md). Foram incluídos a fixture corrigida, os logs sintéticos e o gate final em [evidências](pilot-evidence/). O baseline defeituoso não é distribuído. A decisão do gate é limitada ao piloto em memória e não indica aprovação para projeto real. A nomenclatura de evidência e a separação dos modelos de inventário foram corrigidas.

Os logs empacotados reúnem saídas sintéticas; caminhos absolutos do ambiente foram substituídos por identificadores relativos.
