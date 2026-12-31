# Rastreabilidade da missão

Esta matriz verifica o conteúdo entregue, não a segurança de qualquer aplicação real. Todos os itens de infraestrutura, identidade e pagamentos reais ainda dependem de projeto, permissão, versão e evidência específicos.

| Parte da missão | Entrega operacional | Verificação |
|---|---|---|
| 1. Dedicação/checkpoints | checkpoints e relatório final | registro de fases, mudanças e resultados reais |
| 2. Arquiteto | agents/principal.md | decisões e critérios de risco |
| 3. Nove especialistas | agents/ | responsabilidades, contrato de saída, revisão separada |
| 4. Fontes oficiais | references/sources.md e fontes de domínio | edições/data/aplicabilidade documentadas |
| 5. Escopo | templates/scope.json, scripts/check_scope.py | validação de declaração, sem concessão automática |
| 6. Inventário | templates/inventory.json, scripts/check_inventory.py, flows.csv, roles.csv | consistência de declarações, não descoberta automática |
| 7. Regras obrigatórias | políticas e catálogo | IDs internos e verificação/regressão |
| 8. Identidade/recuperação | políticas IAM e laboratórios | identidade simulada; consumo e revogação local |
| 9. Sessões | IAM, identity_access.py | expiração, MFA simulada, revogação |
| 10. Isolamento | AUTHZ e identity_access.py | tenants, lote, worker e campos |
| 11–13. Entradas, arquivos e API | AP/ARQ e safe_upload | schema, limites, publicação/limpeza |
| 14. Pagamentos | FIN, ledger e aprovação | idempotência, reserva, estado, concorrência e separação |
| 15–17. Infra, segredos e CI | INF/SEC/SUP, check_config e CI exemplo | revisão de configuração declarada, YAML não implantado |
| 18–19. Observabilidade e resiliência | OBS/RES e runbooks | auditoria sintética e falha transacional |
| 20. Revisão controlada | revisor, revisão independente e piloto | propriedades sem rede/ataque |
| 21. Proibições | SKILL e regras dos domínios | limites e gate |
| 22. Recorrência | checklists/release.md e checklists específicos | cadência sugerida sem monitoramento instalado |
| 23. Achados | finding.json, report.md, review_gate.py | estado, gravidade, evidência e gate |
| 24. Pacote | README e todas as pastas pedidas | validador de estrutura, ZIP e hash |
| 25. Aprovação | testes, revisão independente, relatório de entrega | escopo sintético; pendências explícitas |
