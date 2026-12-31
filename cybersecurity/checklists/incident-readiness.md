# Checklist verificável — monitoramento, incidentes e resiliência

Use por alteração, entrega e revisão periódica. Preencher por componente, com responsável e evidência. Estados: hipótese, confirmado (falha), corrigido, verificado, pendente, não aplicável. Se não houver teste/evidência, deixar pendente; N/A exige justificativa.

| Controle | Pergunta de verificação | Evidência esperada | Cadência | Estado / evidência / dono |
|---|---|---|---|---|
| OBS-01 | Eventos do caminho normal, negação e resultado desconhecido são distintos? | Contrato e três eventos sintéticos | Alteração relevante | |
| OBS-02 | Fluxo síncrono e assíncrono correlaciona sem reutilizar credencial? | Trace sintético cruzando produtor/worker; ausência de PII | Alteração | |
| OBS-03 | Campos sensíveis e mensagens cruas estão excluídos antes de saída? | Teste redigido e configuração da serialização | Alteração e entrega | |
| OBS-04 | Destino segrega ambientes, limita leitura/escrita e retenção? | Matriz de acesso, retenção e testes de papéis | Entrega e periódica | |
| OBS-05 | Saúde da ingestão, relógio e integridade são monitorados proporcionalmente? | Exercício de lacuna/atraso e alerta | Entrega e periódica | |
| OBS-06 / RES-07 | Falha de auditoria impede mutação crítica local ou mantém efeito externo indeterminado? | Teste com falha de persistência e invariantes | Alteração e entrega | |
| OBS-07 | Condição, dono, janela, dedup e procedimento de alerta existem e foram exercitados? | Registro de recebimento e decisão sintética | Periódica | |
| OBS-08 | O controle subjacente independe do alerta? | Teste da regra de autorização/invariante | Alteração | |
| RES-01/02 | Banco/cache fora de serviço e revogação não concedem acesso? | Teste sintético de dependência falha e dois tenants | Alteração | |
| RES-03/04 | Timeout externo e eventos repetidos/out of order não causam duplicidade? | Stub com resultado incerto e fila repetida | Alteração financeira/worker | |
| RES-05 | Permissão atual vale no momento de efeito? | Teste de mudança de permissão em fluxo de duas etapas | Alteração de identidade/ação sensível | |
| RES-06 | Implantação parcial e rollback preservam regras? | Resultado de exercício local/staging e plano | Entrega | |
| RES-08 | Limites e modo degradado têm comportamento explícito? | Testes de stub, capacidade e limites configurados sem carga real | Entrega | |
| IR-01 | Donos, contatos e autorização de emergência estão definidos? | Registro aprovado ou lacuna de plantão | Periódica | |
| IR-02/03 | Revogação e rotação têm trilha, alternativa e critério de confirmação? | Exercício sintético e configuração autorizada | Alteração de identidade/segredos | |
| IR-04 | Conciliação trata divergência e estado indeterminado? | Caso de teste e pendências com donos | Alteração financeira | |
| IR-05/06 | Recuperação de indisponibilidade e perda de integridade prevê evidência? | Exercício de mesa e passos aprovados | Periódica | |
| IR-07 | Backup foi restaurado em destino isolado? | Relatório real autorizado de restauração; distinguir exercício de mesa | Periódica conforme RPO/RTO | |
| IR-08 | Custódia, minimização e comunicação autorizada estão prontas? | Modelo preenchido de exercício com dados fictícios | Periódica | |

Não considere monitoramento instalado nem restauração cumprida apenas por existência de arquivos de configuração, runbooks ou testes dos exemplos.
