# Política de observabilidade de segurança

Aplicabilidade: serviços de aplicação, workers, banco, infraestrutura, provedor de identidade e integrações financeiras no escopo. Se um produtor não puder gerar determinado evento, documentar camada compensatória, cobertura, proprietário e risco residual; não afirmar cobertura total.

## Controles e evidência mínima

| ID | Regra | Onde / responsável | Verificação e teste de regressão |
|---|---|---|---|
| OBS-01 | Eventos com semântica explícita: nome, versão, identificador, momento UTC, produtor, resultado e motivo categórico. Distinguir intenção, execução e confirmação. | Backend e workers / donos de serviços | Inspecionar contrato e produtor; emitir sucesso, falha e estado indeterminado sintéticos e validar esquema. |
| OBS-02 | Correlação interna com identificador não secreto, criado/validado em fronteira confiável; contexto de ator e organização só se necessário. Não usar cookie, token ou identificador de sessão que autentica. | Aplicação, filas e integrações / arquitetura de serviços | Verificar propagação em fluxo completo, isolamento entre tenants e eventos distintos correlacionados. |
| OBS-03 | Coleta por allowlist de campos antes de persistir ou transmitir. Proibir segredos, credenciais, cabeçalhos/corpos integrais, dados de cartão, payloads de usuários, mensagens livres de exceções e URLs completas com query. | Emissores/SDK de telemetria / donos dos serviços | Dados sintéticos sensíveis em campos extras e erros de processamento não podem aparecer nas saídas; testar caracteres de controle e tamanho. |
| OBS-04 | Restringir gravação, leitura, exportação e administração. Escritores não precisam poder ler/apagar. Separar logs por ambiente, limitar retenção, controlar cópias e descarte. | Pipeline e armazenamento / infraestrutura e dados | Revisar políticas de acesso e retenção mais recentes; testar com papéis sintéticos; verificar trilhas de leitura, exportação e mudança de retenção. |
| OBS-05 | Integridade proporcional ao risco. Preservar ordem observável e origem; detectar lacunas, atrasos, relógio divergente e alterações não autorizadas; optar por armazenamento independente/protegido quando o produtor tiver alto privilégio. | Pipeline / segurança e infraestrutura | Simular perda de ingestão, falha de armazenamento e diferença de relógio em local; verificar sinal independente e procedimento de recuperação. |
| OBS-06 | Auditoria obrigatória de ações críticas não pode sumir silenciosamente. Vincular à mesma transação local (registro/outbox durável) ou definir resultado indeterminado e recuperação se o efeito externo não for transacional. | Backend transacional / dono da operação | Induzir falha local de persistência; confirmar rollback para ação local e estado indeterminado/reconciliação para ação externa; nunca repetir efeito às cegas. |
| OBS-07 | Alertas acionáveis com condição contextual, prioridade, dono, destino, tempo esperado, procedimento de escalada, deduplicação e janela. | Monitoramento / responsável operacional | Exercício com evento sintético autorizado, repetição e resolução; verificar rota de escalada e saúde do pipeline. |
| OBS-08 | Telemetria de segurança não substitui autorização, validação, idempotência ou integridade financeira. Relatar lacunas e cobertura real. | Arquiteto Principal | Revisar testes das regras subjacentes; se o alerta funcionar mas a regra falhar, registrar falha da regra. |

## Catálogo mínimo de eventos
O resultado deve distinguir negado, confirmado, falho e indeterminado, conforme a operação. Nunca grave senha, token de recuperação, valor de chave, número completo de cartão, código de segurança, conteúdo de documentos ou carga de webhook.

| Evento | Origem mínima | Dados opcionais justificáveis, sem segredos | Alerta sugerido |
|---|---|---|---|
| Privilégio concedido/revogado | Serviço de autorização e IAM | Papel e identificador interno do ator/alvo | Alta para novo privilégio administrativo, mudança fora de janela aprovada |
| MFA inscrito, substituído ou removido | IdP e fluxo de recuperação | Categoria do autenticador, referência de autorização | Alta para remoção/reset privilegiado |
| Login negado e sessão revogada | IdP e backend | Classe de resultado, identificador não credencial, motivo categórico | Contextual para anomalia, não todo erro individual |
| Chave criada/rotacionada/revogada | Gestor de segredos, conta de serviço | Alias não secreto da chave, ator, status | Alta para criação não esperada ou uso após revogação |
| Destino de saque alterado | Backend financeiro | Identificador interno do destino, decisão de aprovação | Alta, exigir verificação independente |
| Operação administrativa solicitada/concluída | API admin e executor | Código de ação e objeto interno | Alta conforme impacto, fora de janela ou sem vínculo com autorização |
| Autorização negada | Todas as fronteiras | Código de operação, categoria de recurso, tenant próprio quando aplicável | Taxa anormal considerando histórico e contexto |
| Configuração relevante alterada | Pipeline, serviço de configuração, IAM | Identificador de versão e alteração aprovada | Alta para mudança inesperada de política |
| Ação relevante de conta de serviço | Backend/worker/cloud | Identidade técnica não secreta, tarefa, resultado | Anormalidade conforme rotina |
| Conciliação divergente / resultado externo desconhecido | Serviço financeiro e reconciliação | Referência interna da transação e categoria de divergência | Alta conforme valor/risco; nunca afirmar sucesso pelo log |
| Auditoria ou ingestão indisponível | Monitor independente | Serviço, janela, contagem agregada | Alta para perda de trilha crítica |
| Restauração iniciada/concluída/verificada | Fluxo de recuperação | ID de conjunto de backup, teste e decisão | Alertar falha do teste ou objetivo não alcançado |

## Configurar alertas
Defina baseline por operação e ambiente. Não fixe um único limite por IP para todos os serviços; usuários legítimos podem compartilhar rede. Registre justificativa, janela, amostra, estágio de teste e responsável. Exemplos ilustrativos para adaptar:

| Condição | Prioridade e ação | Dono | Redução de ruído |
|---|---|---|---|
| Remoção de MFA de administrador sem aprovação correlacionada | Alta: confirmar fonte, preservar trilha, avaliar revogação de acesso autorizada | Identidade | Deduplicar pelo evento; exceção de manutenção com expiração e evento auditado |
| Ações administrativas inesperadas de serviço | Alta: verificar identidade e alterações aprovadas, limitar acesso com autorização | Infra e dono do serviço | Comparar por tipo de tarefa e janela; não excluir todas as contas técnicas |
| Divergência de conciliação ou processamento financeiro indeterminado | Alta: suspender somente efeitos afetados, reconciliar fonte autoritativa | Financeiro | Correlacionar mesma referência interna, manter estado pendente até fechamento |
| Volume de negações acima da baseline de uma operação | Média/alta conforme contexto: investigar impacto legítimo antes de bloquear | Aplicação | Janela temporal, deduplicação por serviço/tenant, considerar deploy |
| Ingestão de auditoria crítica atrasada ou interrompida | Alta: revisar fila, capacidade, destino e modo reduzido do serviço | Infra | Sinal independente, distinguir baixa atividade de falha de ingestão |

Para cada regra publicada: id, ambiente, filtro, janela, baseline, limite, prioridade, owner, contato alternativo, runbook, ação esperada, supressão, expiração da supressão, teste e última revisão. Ausência de alerta não é evidência de ausência de incidentes.

## Implementação e limitações
A amostra [audit_events.py](../examples/audit_events.py) demonstra IDs tipados, metadados categóricos e gravação local transacional. O horário do evento é fixado na sua criação; a entrega de telemetria opcional só aceita evento de saúde operacional e a confirmação significa retorno bem-sucedido do sink, não durabilidade remota. Falha de entrega não deve acionar repetição do efeito de negócio. Não implanta SIEM, armazenamento append-only, controle de acesso, relógio confiável, transporte, retenção ou uma arquitetura de logs de produção. Valide esses itens na arquitetura real. Fontes: [IR-S01, IR-S04 a IR-S06](../references/incident-sources.md).
