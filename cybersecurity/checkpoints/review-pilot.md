# Revisão independente de correções do piloto prospectivo

Data UTC: 2026-12-24. Revisor separado do autor original e do implementador do piloto. Escopo: fixture local fictícia, código Python 3.12.16 stdlib, revisão de fonte/diff e unidades de teste com atores artificiais; sem rede, credenciais reais, produção, terceiros, teste de carga ou alteração de artefatos originais. O piloto comprova a utilidade do workflow no escopo limitado, não a eficácia de controles de uma aplicação real.

## Versões observadas

- Fonte baseline (contém defeitos, não implantar): e9cbf35212856c6e8375abcc21c8ba76879e797067fb2d41394fb083133163de
- Fonte corrigida workspace_service.py: 49a91d175d9d4cb0efbc747bcef09cfb4c1b817a7cad1cb96fd964ee5e95a61f
- test_workspace.py: 6122fd7bc709d9e54acdd06e32803b026424fada0062362b4c0cb1f321cb5abe

Hashes conferidos do conteúdo real, correspondentes ao relatório do implementador.

## Evidência independente executada

1. Na pasta da fixture final: `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v` — **15/15 testes aprovados**.
2. Em diretório temporário descartável, cópias da fonte baseline e dos testes finais: `python -B -m unittest -v test_workspace.WorkspaceTests.test_audit_failure_preserves_business_state test_workspace.WorkspaceTests.test_unknown_role_default_denied` — **0/2 aprovados (duas falhas esperadas)**. No baseline, alteração permaneceu após falha de auditoria e leitura com papel desconhecido não levantou Denied. A execução negativa demonstra relevância dos testes, não uma falha da versão corrigida.
3. Teste local adicional independente: registrar primeira alteração legítima, substituir coletor fictício de auditoria por coletor que anexa e depois falha, tentar segunda alteração; estado preservou label anterior e trilha anterior, sem confirmar novo efeito. Em seguida, papel desconhecido negou leitura, renomeação e exportação. **Ambas propriedades verificadas**.
4. `python -B ../sentinela/scripts/review_gate.py gate.json` — **indeterminate**, exit 2, sem bloqueadores, pendências de revisor/controles/achados correspondentes ao registro da etapa anterior. O revisor não alterou gate.json nem simulou autorização ou aprovação final. Cabe ao arquiteto registrar esta evidência, atualizar os achados e controles efetivamente verificados no escopo e reexecutar o gate após mudança real dos metadados.

## Parecer sobre as correções

| Achado | Evidência de alteração | Resultado |
|---|---|---|
| PILOT-001 (média), RES-07 + OBS-06 | Cópias privadas de estado de registro e trilha; efeito conjunto publicado sob lock somente após etapas bem-sucedidas. Testes de falha de auditoria, append parcial, falha de armazenamento e recuperação; teste adicional de preservação do estado anterior. | **Verificado no modelo em memória local.** A solução não fornece durabilidade, transação de banco, idempotência de efeito externo ou trilha inviolável. |
| PILOT-002 (baixa), AUTHZ-01 | Leitura exige allowlist de editor/viewer no mapa de membros server-side. Renomeação e exportação preservam regras de papéis. Testes de desconhecido, dois tenants, vínculo, viewer, projeção e owner. | **Verificado no modelo local.** O contexto Actor e o mapa de memberships são fixtures confiáveis; autenticação, recuperação, sessão e revogação distribuída não testadas. |

Nenhum defeito alto/crítico novo confirmado no escopo sintético revisado. As propriedades do estado em memória pressupõem estruturas artificiais padrão e o acesso pelas operações de Workspace; as interfaces de setup/introspecção não devem ser publicadas em servidor. Não foi testada concorrência de alteração direta do mapa de papéis, falha de processo, carga, integração com banco ou serviço externo.

## Usabilidade do workflow

A escolha de controles e o fluxo de teste antes/depois encontraram dois problemas reais da fixture, corrigiram de forma reversível e documentaram limites. A recusa do gate anterior demonstrou que o autor não se aprovou sozinho. A distinção entre o inventário amplo e o inventário web foi documentada após o piloto. Permanece a ressalva de nomenclatura de campo de evidência descrita em [review-core.md](review-core.md), que deve ser corrigida ou documentada antes de uso regular.

**Decisão independente:** correções do piloto aprovadas apenas como verificação local dos dois achados e das propriedades listadas. Nenhuma autorização para deploy ou afirmação de segurança de produto. O gate gravado permanece indeterminado até o arquiteto registrar a evidência independente.
