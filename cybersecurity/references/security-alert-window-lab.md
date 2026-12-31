# V3 — agregação local de sinais de segurança

[Exemplo](../examples/security_alert_window.py) e [testes](../tests/test_security_alert_window.py), Python 3.11+ stdlib. O laboratório recebe metadados não secretos já resolvidos por um pipeline de auditoria confiável, registra somente identificador de evento, tenant e categoria, e emite objetos de aviso locais. Não envia mensagem, não bloqueia usuário, não altera produção e não confirma comprometimento.

- Deduplicação por ID dentro de uma janela fixa, contradições de categoria/tenant rejeitadas.
- Contagens separadas entre organizações e categorias; violações de autorização atingindo limiar didático geram pedido de revisão, mudanças de MFA/privilégio/destino de saque pedem investigação prioritária.
- Trava local torna deduplicação e contabilização atômicas no processo. Estado limitado por quantidade; esgotamento ou relógio inválido gera falha explícita, não aparência de monitoramento saudável.
- Na janela seguinte, deduplicação e contagem reiniciam intencionalmente. Não oferece deduplicação durável entre janelas, reinícios ou processos; não prova ordem da fonte, nem entrega garantida de alertas.

Executar `python -B -m unittest discover -s tests -p test_security_alert_window.py -v`. Os limites são ilustrativos, não tuning para produção. Integração real exige evento persistente, relógio confiável, identificação de origem, política de falta de telemetria, limiares ajustados, responsável, retenção, ação e runbook. Ver [observabilidade](../policies/observability.md) e [incidentes](../runbooks/incident-plan.md).
