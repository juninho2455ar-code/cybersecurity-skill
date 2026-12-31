# cybersecurity • Engenharia de Segurança Avançada

**Versão 7.0 — kit defensivo para aplicações web empresariais**

Uma skill portável para revisão de arquitetura, desenvolvimento seguro, auditoria com evidências e correções verificáveis. Prioriza sites e aplicações empresariais, painéis administrativos, SaaS multiempresa e plataformas financeiras. Não depende de um MCP, API paga, rede, conta bancária, servidor ou segredo para executar os laboratórios.

O pacote **não** instala automaticamente firewall, MFA, WAF, monitoramento, CI/CD ou novas dependências, não realiza varredura em produção e não oferece certificação de segurança. Os exemplos são deliberadamente sintéticos; uma aplicação real precisa de revisão própria, escopo e testes autorizados.

## Instalar

1. Extraia o ZIP mantendo a pasta `cybersecurity/` inteira. Dentro dela, use `python -B scripts/verify_manifest.py` para verificar os arquivos listados no manifesto de entrega (não é assinatura digital).
2. Para Codex CLI, copie a pasta para a localização de skills usada pela sua instalação. Por exemplo, quando `$CODEX_HOME` não estiver configurado, use `~/.codex/skills/cybersecurity/`. Não sobrescreva uma versão existente sem backup.
3. Em outro agente que aceita skills, importe a pasta inteira conforme a documentação da ferramenta ou forneça `SKILL.md` e os arquivos que ele referenciar.
4. Invoque por nome, por exemplo: `$cybersecurity revise este projeto web local, apenas leitura por enquanto; faça inventário, matriz de acesso, cobertura e relatório de riscos com evidências.`

Consulte também [instalação e portabilidade para OpenCode e Claude Code](references/portability.md). Nenhuma instalação foi realizada no seu computador.

As dez descrições de agentes são instruções reutilizáveis. O executor precisa oferecer delegação para agentes simultâneos; sem ela, os papéis podem ser seguidos sequencialmente, mas revisão independente não pode ser simulada.

## Primeiro uso — sem projeto, sem rede

Requisitos dos exemplos: Python 3.11+ em POSIX (Linux/macOS; alguns testes de arquivos dependem de POSIX). Node.js 22+ para o laboratório de cache HTTP; testado na versão instalada. A suíte padrão usa apenas bibliotecas padrão. O laboratório FastAPI opcional usa dependências externas já instaladas, sem instalação automática; confira as versões na referência.

No terminal, dentro de `cybersecurity/`, use `python -B scripts/verify_all.py` para executar as verificações locais ou rode separadamente:

```sh
python -B -m unittest discover -s tests -v
node --test tests/web-policy.test.mjs tests/web-handler.test.mjs
python -B scripts/validate_package.py
python -B scripts/review_gate.py templates/review-sample.json
python -B scripts/check_inventory.py templates/inventory-web-sample.json
python -B scripts/control_catalog.py
```

Para verificar guardas de rede do processo Python de teste, use `python -B scripts/verify_offline.py --with-fastapi` com dependências já instaladas. Para o parser YAML opcional, acrescente `--with-config-yaml`; ambos os grupos exigem dependências previamente aprovadas. É observação via audit hook CPython, não sandbox nem atestado de egress.

O registro de aprovação de exemplo acima usa metadados fictícios, não a auditoria desta skill. O manifesto de configuração é apenas uma declaração de controles; veja `python -B scripts/check_config.py --help`. `python -B scripts/check_scope.py templates/scope.json` deve indicar pendências, porque o modelo em branco não concede autorização.

## Laboratórios por objetivo

| Laboratório | Comando na raiz | Limite |
|---|---|---|
| Sessões e isolamento | `python -B -m unittest discover -s tests -p test_identity_access.py -v` | identidade confiável simulada, processo em memória |
| Recuperação | `python -B -m unittest discover -s tests -p test_recovery_workflow.py -v` | fluxo local sintético; veja [referência](references/recovery-lab.md) |
| Upload | `python -B examples/safe_upload.py` | JSON de exemplo; não é HTTP ou scanner |
| Orçamento de operações | `python -B examples/operation_budget.py` | [limites e falhas locais](references/operation-budget-lab.md) |
| Ledger e idempotência | `python -B examples/ledger.py` | sem PSP/contabilidade regulamentar |
| Alçada financeira | `python -B examples/payout_approval.py` | [prontidão local](references/payout-approval-lab.md), nunca envio |
| Auditoria atômica | `python -B examples/audit_events.py` | sem SIEM |
| Backup e restauração | `python -B examples/restore_lab.py` | [snapshot sintético](references/restore-lab.md), sem RPO/RTO de produção |
| Cache HTTP | `node --test tests/web-policy.test.mjs` | política de cabeçalho, não implantação CDN |
| Fronteira web Node | `node --test tests/web-handler.test.mjs` | [handlers em processo](references/web-handler-lab.md), sem servidor ou auth real |
| FastAPI opcional | `python -B scripts/verify_all.py --with-fastapi` | [HTTP/ASGI in-process](references/fastapi-lab.md), depende de bibliotecas já instaladas |
| Restrição seletiva | `python -B -m unittest discover -s tests -p test_risk_controls.py -v` | modelo em memória, não acessa serviço real |
| Persistência de restrição | `python -B -m unittest discover -s tests -p test_risk_state_store.py -v` | [SQLite local](references/risk-state-store-lab.md), não integra IdP |
| Restrição HTTP opcional | `python -B -m unittest discover -s optional_tests -p test_fastapi_risk_boundary.py -v` | [ASGI em processo](references/fastapi-risk-lab.md), não há servidor real |
| Gate de release | `python -B -m unittest discover -s tests -p test_release_decision.py -v` | [artefatos e evidência sintética](references/release-decision-lab.md), sem deploy |
| Exportação e retenção | `python -B -m unittest discover -s tests -p test_data_export.py -v` | [fixture de minimização](references/data-export-lab.md), sem dados pessoais reais |
| Assinaturas em tempo real | `python -B -m unittest discover -s tests -p test_realtime_scope.py -v` | [fila in-process](references/realtime-lab.md), sem WebSocket real |
| Validação de lotes ZIP | `python -B -m unittest discover -s tests -p test_safe_archive.py -v` | [perfil restrito em memória](references/safe-archive-lab.md), sem extração |
| Outbox/inbox | `python -B -m unittest discover -s tests -p test_outbox_lab.py -v` | [resultado incerto e persistência](references/outbox-lab.md), sem PSP |
| Cinco contextos web opcionais | `python -B -m unittest discover -s optional_tests -p test_fastapi_enterprise_suite.py -v` | [ASGI em processo](references/enterprise-asgi-suite.md), sem publicação |
| Admissão de evento financeiro | `python -B -m unittest discover -s tests -p test_webhook_boundary.py -v` | [contexto sintético](references/webhook-boundary-lab.md), sem autenticação real |
| Consultas relacionais por tenant | `python -B -m unittest discover -s tests -p test_tenant_repository.py -v` | [SQLite em memória](references/tenant-repository-lab.md), sem banco real |
| Política de sessão do navegador | `python -B -m unittest discover -s tests -p test_browser_session_policy.py -v` | [admissão sintética](references/browser-session-policy-lab.md), sem IdP/HTTP |
| Agregação de sinais | `python -B -m unittest discover -s tests -p test_security_alert_window.py -v` | [avisos locais](references/security-alert-window-lab.md), sem envio ou SIEM |
| Barreiras em conjunto | `python -B -m unittest discover -s tests -p test_enterprise_cross_layer.py -v` | [sessão + risco + ledger](references/cross-layer-lab.md), SQLite e fixtures |
| Piloto prospectivo | `cd examples/pilot && python -B -m unittest -v` | [fixture revisada](examples/pilot/README.md), sem persistência |

## Matriz de regressões e resposta a risco

Execute `python -B scripts/run_scenario_matrix.py` para verificar 30 propriedades sintéticas mapeadas para contextos empresariais fictícios. Consulte [metodologia e limites](references/scenario-matrix-v2.md), [política de resposta a risco](policies/risk-response.md), [integridade do gate](policies/gate-integrity.md) e [mapa de efeitos equivalentes](references/effect-coverage.md).

## V4: evidência direta e avaliação

- [Inspeção de arquivos de configuração](references/config-file-inspection.md) lê arquivos reais selecionados sem executar host ou projeto.
- [Revisão de fonte prospectiva](references/app-review-benchmark-v4.md): 18 contratos em três módulos independentes.
- [Benchmark independente de configuração](references/config-benchmark-v4.md): 70 observações rotuladas em cinco projetos separados.

## V5: código-fonte obrigatório

[Procedimento de revisão de código](references/source-code-review.md): inventário, fluxo, evidências por arquivo, gate de cobertura e benchmark com congelamento. A inspeção de configuração não substitui a revisão.

## V6: finanças, APIs e SaaS

- [Invariantes financeiras e matriz de falhas](references/financial-invariants-v6.md)
- [Fluxo Python com SQLite e PSP simulado](references/financial-workflow-v6.md)
- [Fluxo Node com SQLite e workers reais](references/node-financial-workflow-lab.md)
- [Contrato MongoDB com adaptador simulado](references/mongo-reservation-contract.md)

## V7: isolamento e correções verificáveis

- [Isolamento multiempresa de ponta a ponta](references/tenant-isolation-e2e-v7.md).
- [Benchmark de correções, pré/pós e descoberta livre](references/correction-benchmark-v7.md).
- [Lumen Books: revisão, correção e isolamento ASGI](references/lumen-books-v7.md).
- [MongoDB real: tentativa, impedimento e suíte opt-in](references/mongodb-real-v7.md).
- [Revisão expandida NodeGoat/Juice Shop](references/expanded-source-review-v7.md).

## Aplicar em um projeto autorizado

1. Abrir apenas código/configuração fornecidos pelo dono. Listar versão, serviços, rotas, workers, dados, privilégios e fronteiras.
2. Preencher [escopo](templates/scope.json), [inventário](templates/inventory.json), [fluxos](templates/flows.csv), [matriz de papéis](templates/roles.csv) e [cobertura](templates/coverage.csv). Vincule hipóteses a fluxos e barreiras no [registro de ameaças](templates/threat-register.csv), com o [exemplo empresarial](references/threat-model-worked.md). Para scripts/check_inventory.py use o [modelo vazio estruturado](templates/inventory-web.json), seguindo o [exemplo de inventário](templates/inventory-web-sample.json). O inventário amplo não é aceito por esse script.
3. Selecionar [perfil de risco](references/profiles.md), especialistas e políticas. Consulte [adaptação web](references/web-stacks.md) para frameworks/DB/hosting.
4. Teste local/staging expressamente autorizado, com dados sintéticos, limites e plano de recuperação; cada achado segue [modelo](templates/finding.json). Congele o [plano de revisão](templates/review-plan-template.json). Compare plano e [registro do gate](templates/review-template.json) com `python -B scripts/verify_review_plan.py caminho-plano.json caminho-review.json`. Para montar o registro, vincule cada ID de teste e versão à evidência, declare `non_waivable` e use a estrutura de exceção descrita nos critérios de revisão. Faça mudanças pequenas e independência entre correção e revisão.
5. Entregar [relatório](templates/report.md) com cobertura, limitações, riscos, exceções e evidências. Sem autorização separada, não publique, não faça deploy e não modifique produção.
6. Em incidente, usar o [plano de resposta](runbooks/incident-plan.md). As instruções não autorizam mudanças externas.

## Arquivos essenciais

- [SKILL.md](SKILL.md): entrada curta e roteamento.
- [Relatório de entrega](DELIVERY.md): conteúdo, resultados reais, correções e pendências.
- `agents/`: arquiteto, sete especialistas, engenheiro e revisor independente.
- `policies/` e `checklists/`: regras verificáveis e responsáveis. [Exemplos de runtime inativos](references/runtime-hardening-examples.md) para avaliar antes de qualquer implantação.
- [Catálogo de controles](references/control-catalog.csv): índice dos controles cybersecurity, não lista de requisitos ASVS copiada nem comprovação de aderência.
- `references/`: fontes oficiais, perfis, adaptação, critérios e limites.
- `scripts/`: verificadores locais de inventário, escopo, declarações de infraestrutura, relatórios de scanners já obtidos, estrutura e gate de metadados. Consulte [ferramentas de CI](references/tooling.md).
- `examples/` e `tests/`: laboratórios e regressões offline.
- `runbooks/`: procedimentos de resposta e recuperação.
- `templates/` e `checkpoints/`: documentação reutilizável e evidências do desenvolvimento.

## Limitações importantes

O código de laboratório usa contextos de identidade já verificados em fixtures, não autenticação real. Os exemplos financeiros não movimentam dinheiro, não integram PSP, não implementam todos os eventos do provedor, nem são contabilidade regulamentar. Não trate status sintético, catálogo, resultados de unidade ou metadados de review como prova de proteção de produção. A configuração de um projeto deve ser comparada com comportamento efetivo e revisão independente.

Veja a [matriz de rastreabilidade da missão](references/mission-coverage.md), o [blueprint de barreiras](references/enterprise-barriers.md) e as [fontes oficiais](references/sources.md), com [crosswalk ASVS 5.0.0](references/asvs-crosswalk.md) e [índice integral de IDs e lacunas](references/asvs-scope-guide.md). Para resposta operacional, use [exercícios de incidente](references/incident-exercises.md). Avaliação comparativa: [matriz histórica e fichas sintéticas](references/scenario-matrix-v2.md), sem execução das aplicações vulneráveis. O [avaliador de exercício de mesa](scripts/assess_incident_exercise.py) lê somente declarações locais e não autentica as evidências. Confirme as versões reais da sua aplicação e o escopo regulatório, especialmente ao trabalhar com dados financeiros, cartões ou dados pessoais. 
