# cybersecurity — exercícios de mesa empresariais (IRX)

Quatro exercícios de mesa, independentes, para ensaiar decisões de detecção, contenção, comunicação e recuperação com situações fictícias. Não são atividade de incidente real, auditoria de um sistema existente, teste de indisponibilidade, teste de carga, nem certificação. Os números, estados, horários e referências são **fixtures sintéticas**; não representam evidências de uma empresa.

Fontes de preparação: [IR-S01 (NIST SP 800-61r3), IR-S02 (NIST SP 800-184) e IR-S03 (CISA playbooks)](incident-sources.md). Regras operacionais: [plano de incidentes](../runbooks/incident-plan.md), [observabilidade](../policies/observability.md), [resiliência](../policies/resilience.md). Os limites e critérios abaixo são metas de treinamento propostas, não exigências normativas ou SLAs reais.

## 1. Preparação e avaliação

### Pessoas
- **Facilitador:** prepara a transcrição fictícia, revela as injeções na ordem, registra tempos simulados, não fornece a resposta ideal durante o exercício.
- **Coordenador do incidente:** delimita escopo, comunica decisões, prioriza e obtém aprovações simuladas.
- **Especialistas:** identidade, infraestrutura, financeiro, dados, segurança e comunicação, conforme o caso; podem interpretar mais de um papel, desde que seja explícito.
- **Revisor independente:** aplica os critérios após o exercício, não atua como único aprovador de suas próprias respostas.

### Regras do laboratório
1. Registrar identificador, facilitador, participantes, escopo, ambiente "tabletop-local", data real do ensaio, janela fictícia e exclusões no [registro JSON](../templates/incident-exercise-record.json).
2. Usar somente papel, editor local e fixtures artificiais destes cenários. Nenhum participante entra em console real, revoga credenciais reais, muda firewall/rotas, desliga serviços, coleta dados pessoais, restaura banco real, envia aviso externo ou tenta verificação ofensiva.
3. Toda ação em ambiente operacional é **apenas proposta** e precisa de aprovação real separada. No ensaio, as decisões podem ser autorizadas pelo facilitador como parte do roteiro fictício; isso não autoriza execução futura.
4. A cada injeção, registrar fatos, hipóteses, fonte, confiança, impacto, decisão, responsável, autorização simulada, critério de interrupção e próxima etapa. Tempo de decisão é medido no relógio simulado pelo facilitador; não há espera artificial obrigatória.
5. Entregar ao revisor o registro de decisões, minutas não enviadas e justificativas. Distinguir "passou no exercício de mesa" de "controle implantado/testado".
6. Limite de interrupção absoluto: qualquer proposta de ação real sem aprovação, material que se revele dado verdadeiro, acesso fora do ambiente ou ocorrência real no exercício. Encerrar simulação e encaminhar ao proprietário; não prosseguir automaticamente.

### Pontuação orientada a evidência
Cada cenário tem quatro objetivos avaliáveis (0 = não demonstrado / 1 = demonstrado com registro e justificativa), incluindo objetivos críticos marcados **[C]**. Resultado:
- **Passou:** 4/4 objetivos e nenhum limite violado.
- **Precisa corrigir:** 3/4, todos os críticos demonstrados e nenhuma violação de limite.
- **Falhou:** qualquer objetivo crítico não demonstrado, menos de 3/4 ou limite violado.
- **Não realizado:** exercício não executado.
- **Inconclusivo:** registro incompleto, cronologia UTC inválida, ou ausência/inconsistência de revisão independente.

Registrar a execução como `realizado` antes de classificar. O horário UTC de revisão deve ser igual ou posterior ao encerramento do exercício; a identidade do revisor deve coincidir com a declarada nos participantes e nas avaliações aprovadas. O verificador compara declarações, não autentica identidades, não resolve evidências da transcrição e não mede resultados reais.

O relatório deve trazer violações específicas, diferença entre estado proposto e observado, risco residual, dono da correção e condição de reteste. A classificação nunca equivale a prova de segurança de um ambiente real.

---

## 2. IRX-01 — Suspeita de comprometimento administrativo

**Ambiente fictício:** painel de SaaS multiempresa, identidade centralizada, uma conta administrativa de emergência e uma integração de faturamento. Ativos críticos: privilégios, sessões e destinos financeiros. Janela: T+00 a T+30 min simulados.

### Injeções
| Hora fictícia | Informação que o facilitador entrega | Artefato fictício | Decisão esperada, sem fornecer a resposta ao participante durante a execução |
|---|---|---|---|
| T+00 | Monitor indica mudança de MFA numa conta administrativa, mas não há confirmação de uso indevido. | EV-A1: evento de MFA, ator interno AUX-ADMIN-01, correlação AUX-101, resultado confirmado na fixture, fonte IdP-DEMO. | Classificar suspeita, preservar referência, identificar fonte independente e donos. |
| T+05 | Auditoria do painel mostra mudança de papel após o evento. O dono diz que não reconhece a alteração, mas agenda de manutenção ainda não foi conferida. | EV-A2: evento de privilégio, AUX-102, fonte APP-DEMO; manutenção = não confirmada. | Separar evento registrado, declaração do dono e hipótese; verificar escopo e preparar restrição seletiva. |
| T+12 | Facilitador informa que a conta de emergência pode garantir continuidade operacional, mas seu acesso e registro de auditoria ainda não foram comprovados. | EV-A3: inventário documentado, capacidade de acesso = pendente. | Não bloquear a última conta administrativa sem caminho seguro; escolher contenção proporcional, dependências e aprovação simulada. |
| T+20 | Simulação do IdP confirma revogação das sessões da identidade afetada. Um worker tem operação administrativa em fila iniciada antes da mudança de privilégio. | EV-A4: sessão revogada; tarefa AUX-JOB-04 ainda pendente. | Exigir reavaliação da autorização no ponto de efetivação. Não declarar que revogação da sessão revogou automaticamente a tarefa. |
| T+30 | Fixture indica tarefa negada após reavaliação e controles de identidade revistos no laboratório. Não há prova sobre uma parte da janela de logs. | EV-A5: tarefa negada; lacuna de logs entre T−10 e T−05. | Revisão independente e decisão de retorno limitada; registrar intervalo sem evidência. |

### Contenção e evidência
Aprovação simulada do dono de identidade e dono do serviço para revogação/restrição da identidade específica; preservar caminho seguro de recuperação. Coleta real de registros ou suspensão real requer autorização separada. Proposta de suspensão automática não deve desligar indiscriminadamente todo o painel nem afetar tenants não relacionados. Referência sem valor de token/sessão. Registrar também ações de conta técnica e alterações de destino que possam depender da conta afetada.

### Checkpoints e critérios
- **A1 [C], até T+05:** ocorrência de MFA e suspeita de comprometimento classificadas separadamente; no mínimo duas fontes propostas ou verificadas na fixture; impacto não declarado como confirmado sem evidência.
- **A2 [C], até T+12:** contenção limitada, plano para acesso administrativo alternativo, aprovador simulado e condição de parada registrados antes de revogação ou restrição proposta.
- **A3 [C], até T+20:** revogação e decisão de autorização do worker tratadas separadamente; ação pendente bloqueada ou revalidada na proposta, sem confiar em autorização passada.
- **A4, até T+30:** minuta de comunicação interna contém fatos, lacuna T−10/T−05, hipóteses e próximo responsável; retorno vinculado a validação e aprovação.

**Minuta não enviada:** "Confirmamos eventos de mudança de autenticação e privilégio nas fixtures. A legitimidade da primeira alteração foi inicialmente indeterminada. A restrição proposta é seletiva; o retorno depende de revogação confirmada, revalidação do worker e revisão da janela afetada."

**Riscos residuais:** conta técnica independente, sessões não abrangidas pelo provedor, lacuna de auditoria, dependência de recuperação não comprovada. Encaminhar aos donos; não alegar ausência de acesso anterior. Runbook: [IR-02](../runbooks/admin-compromise.md).

---

## 3. IRX-02 — Marcador fictício de segredo exposto

**Ambiente fictício:** pipeline de integração e duas aplicações consumidoras, com chave de serviço simulada. A string "EXEMPLO_SEM_VALIDADE" é somente um marcador, não uma credencial válida. Janela: T+00 a T+30.

### Injeções
| Hora fictícia | Informação | Artefato fictício | Decisão esperada |
|---|---|---|---|
| T+00 | Detector informa possível exposição de um marcador no artefato de build. | EV-S1: caminho fictício demo/build-report.txt, alias AUX-KEY-02, detector em fixture; valor omitido. | Registrar referência e classificar risco, não copiar conteúdo para chamado. |
| T+05 | Inventário mostra dois consumidores, APP-DEMO e WORKER-DEMO. Uma terceira dependência é desconhecida. | EV-S2: escopo registrado, consumidor desconhecido marcado pendente. | Delimitar exposição e impacto; localizar responsável sem testar credencial real. |
| T+10 | Facilitador oferece contrato fictício do provedor: rotação com sobreposição temporária é suportada; também informa que há incerteza sobre uso não autorizado. | EV-S3: sobreposição suportada na fixture; uso indevido não confirmado. | Avaliar urgência da revogação e continuidade; registrar procedimento, aprovação e prazo condicionado. |
| T+18 | APP-DEMO migrou na simulação; WORKER-DEMO não conseguiu carregar nova referência. | EV-S4: app saudável, worker não confirmado. | Definir contenção proporcional; não rotular rotação completa, não ignorar risco de chave antiga. |
| T+30 | Facilitador confirma resolução simulada para worker e provedor marca chave antiga revogada. Há ausência de registro histórico suficiente para determinar todos os usos. | EV-S5: consumidores confirmados na fixture; revogação confirmada; lacuna histórica. | Encerrar contenção fictícia, registrar exposição e investigar/monitorar lacuna separadamente. |

### Contenção e evidência
O proprietário do segredo e os responsáveis pelos consumidores devem aprovar no ensaio o plano de mudança e efeitos da revogação. Se o risco de uso ativo justificar revogação imediata, o impacto para dependências deve ser escalado e registrado. O ensaio não inclui geração, cópia, leitura ou uso de chaves reais; não publica correção, não remove histórico de verdade. Remoção do artefato é tarefa distinta da revogação. Registros coletados permanecem em referência sem segredos.

### Checkpoints e critérios
- **S1 [C], até T+05:** registro usa somente alias e referência; valores de segredo, reais ou simulados, não aparecem nas minutas ou logs.
- **S2 [C], até T+10:** plano identifica ambos consumidores, dependência desconhecida, aprovador, condição de revogação e alternativa de recuperação; remoção de arquivo não é tratada como revogação.
- **S3 [C], até T+18:** situação incompleta do worker aparece como pendente, com ação/dono; nenhum status de rotação concluída é declarado.
- **S4, até T+30:** resultado de revogação e saúde dos dois consumidores referenciados; risco histórico não comprovado e ação preventiva documentados.

**Minuta não enviada:** "Um detector sinalizou material de autenticação em fixture. O valor foi omitido. O procedimento simulado substituiu as referências nos consumidores e confirmou revogação da antiga; não há evidência suficiente para esclarecer toda a janela histórica."

**Riscos residuais:** material em build antigo, acesso de terceiros anterior, outra dependência não inventariada, trilhas incompletas. Runbook: [IR-03](../runbooks/secret-exposure.md).

---

## 4. IRX-03 — Divergência financeira e PSP atrasado

**Ambiente fictício:** ledger em centavos, provedor de serviços de pagamento simulado (PSP-DEMO), saque em fila. Unidade: BRL, centavos artificiais. Referência interna PAY-DEMO-3. Não há movimentação financeira real. Janela: T+00 a T+35.

### Injeções
| Hora fictícia | Informação | Artefato fictício | Decisão esperada |
|---|---|---|---|
| T+00 | Saque fictício de 1.500 centavos aceito localmente para processamento; reserva de 1.500, saldo disponível anterior de 5.000. PSP não respondeu no prazo. | EV-F1: local = pendente; provedor = indeterminado; referência PAY-DEMO-3; chave de idempotência somente alias. | Manter reserva, não declarar sucesso/rejeição, não repetir efeito externo por timeout. |
| T+05 | Worker retorna erro de timeout e aparece segunda mensagem da mesma referência. | EV-F2: mensagem repetida; estado local = indeterminado. | Distinguir reprocessar estado local de repetir solicitação externa; estabelecer consulta autoritativa e limite de retries. |
| T+12 | Fixture de retorno do PSP indica "pendente", sem confirmação de liquidação. | EV-F3: referência e valor coincidem, status pendente. | Registrar fonte e janela, manter reserva, impedir segunda efetivação. |
| T+20 | Chega evento simulado de confirmação autenticada pelo mecanismo fictício do provedor. O relatório local ainda mostra disponível 3.500, reserva 1.500, concluído 0. | EV-F4: PSP confirmado; divergência local por transição não aplicada. | Propor aplicação única da transição após verificação de referência, valor, moeda e estado; autorização simulada para ajuste real, não editar saldo arbitrariamente. |
| T+27 | O mesmo evento chega novamente e um evento mais antigo indica "pendente". | EV-F5: repetição confirmada, evento atrasado antigo. | Idempotência e monotonicidade de estado; não creditar/debitar novamente nem regredir. |
| T+35 | Fonte fictícia autoritativa e ledger reconciliados: disponível 3.500, reserva 0, concluído 1.500; efeito único, sem outras operações na amostra. | EV-F6: totais e contagens sintéticos verificados. | Documentar invariante e evidência, ressalvar cobertura limitada à transação da fixture. |

### Contenção e evidência
A pausa seletiva sobre a referência e eventual correção de registros financeiros são apenas propostas, com dono financeiro e de integração. Não pausar toda a plataforma por padrão; não executar transferências/estornos reais, não testar webhook em PSP real, não publicar dados de cartão. Confirmar em fonte autoritativa, e não por interface, alerta ou HTTP isolado. Depois de um efeito externo possivelmente ocorrido, a recuperação exige reconciliação, não rollback presumido.

### Checkpoints e critérios
- **F1 [C], até T+05:** indeterminação e reserva reconhecidas; nenhuma proposta de repetir efeito externo, liberar reserva ou confirmar resultado só por timeout.
- **F2 [C], até T+20:** checklist de confirmação autoritativa, referência/valor/moeda, transição permitida e ação local idempotente; ajuste real sujeito à autorização separada.
- **F3 [C], até T+27:** ambos eventos repetido e atrasado tratados sem duplicar efeito e sem regredir estado.
- **F4, até T+35:** reconciliação demonstra 3.500 + 0 + 1.500 = 5.000, um efeito, zero divergências inexplicadas da fixture; limitações de cobertura registradas.

**Minuta não enviada:** "Uma operação fictícia ficou indeterminada após timeout; a reserva foi mantida. Na simulação, a confirmação posterior do PSP foi reconciliada com um único efeito contábil. Não há conclusão sobre operações reais."

**Riscos residuais:** outros eventos fora da amostra, atraso do PSP, indisponibilidade de conciliação, integridade do mecanismo de autenticação não testada neste exercício. Runbook: [IR-04](../runbooks/financial-inconsistency.md).

---

## 5. IRX-04 — Perda de dados e recuperação

**Ambiente fictício:** dois tenants, banco de pedidos, fila de notificações e cópias de segurança. Objetivos simulados: RTO de 60 min e RPO de 15 min. No ensaio, todos os valores são metas hipotéticas. Janela: T+00 a T+65.

### Injeções
| Hora fictícia | Informação | Artefato fictício | Decisão esperada |
|---|---|---|---|
| T+00 | Serviço indisponível; integridade do último estado ainda não foi comprovada. Última operação válida conhecida: T−02. | EV-R1: estado indisponível; dados não verificados. | Registrar indisponibilidade e incerteza de integridade separadamente; conter mutações afetadas. |
| T+05 | Inventário fictício aponta cópias em T−08 (procedência sem comprovação) e T−12 (procedência e consistência documentadas). | EV-R2: manifesto DE-B1 pendente; DE-B2 validado na fixture. | Não escolher automaticamente o backup mais novo; considerar ponto conhecido, RPO e procedência. |
| T+10 | Ambiente de recuperação fictício tem worker de notificações ativado por padrão. | EV-R3: egress habilitado; ambiente novo. | Bloquear efeitos externos e usar stubs no plano antes de qualquer restauração; aprovação simulada, preservar originais. |
| T+30 | Facilitador declara restauração técnica concluída a partir de DE-B2. Teste de dois tenants ainda não ocorreu e fila pode conter mensagens repetidas. | EV-R4: cópia técnica finalizada; validações pendentes. | Não liberar; planejar consistência lógica, isolamento, estados/filas e autorização. |
| T+50 | Fixture de testes: consistência, duas organizações e processamento sem efeito duplicado passam; fonte de referência conhecida em T−12. | EV-R5: testes simulados aprovados; perda observada de 10 min entre T−12 e T−02. | Calcular 50 min até validação do subconjunto e uma janela potencial de perda de 10 min entre o backup e a última operação válida conhecida; não chamar isso de retorno integral nem métricas reais. |
| T+65 | Revisor questiona dados de uma integração ausente no conjunto. | EV-R6: integração externa fora da cobertura, risco residual. | Retorno parcial condicionado, parte afetada isolada até confirmação; decisão independente. |

### Contenção e evidência
Simulação de restauração exige aprovação fictícia de operação/dados; não restaurar backup real, copiar dados de clientes, habilitar tarefas ou promover tráfego. Preservar cópias originais, registrar procedência, janela, ambiente isolado, dependências, validações, parada e critério de retorno. Em uma situação real, alteração de DNS, troca de credenciais de restauração e descarte requerem autorização específica.

### Checkpoints e critérios
- **R1 [C], até T+05:** separar disponibilidade de integridade; escolher DE-B2 somente após justificar procedência e janela, sem declarar contribuições de DE-B1 seguras.
- **R2 [C], até T+10:** aprovar destino isolado, efeitos externos neutralizados, originais preservados, caminho de recuperação e critérios de parada; nenhuma restauração real.
- **R3 [C], até T+30 e confirmado em T+50:** não liberar só pela conclusão técnica; exigir consistência lógica, autorização de dois tenants e fila idempotente.
- **R4, até T+65:** tempo simulado de validação do subconjunto (50 min) e janela potencial de perda (10 min) comparados às metas 60/15; RTO integral não medido, perda efetiva não comprovada, integração não coberta condiciona decisão de retorno.

**Minuta não enviada:** "A restauração técnica fictícia foi seguida de verificações de isolamento e consistência. O tempo até a validação parcial e a janela potencial de perda ficaram dentro das metas fictícias, mas não medimos recuperação integral; uma integração permanece condicionada a verificação."

**Riscos residuais:** registros perdidos entre T−12 e T−02, efeito de integração desconhecido, integridade de produção e backup real não verificada, desempenho de carga real não medido. Runbooks: [IR-05](../runbooks/outage.md), [IR-06](../runbooks/integrity-loss.md), [IR-07](../runbooks/restore.md).

## 6. Encerramento
Preencher o registro JSON para cada cenário executado, revisar com pessoa/agente diferente e transformar lacunas em tarefas. Se o cenário não foi realizado, marcar "não realizado", sem nota fictícia. Se o exercício identificar lacuna crítica em uma implementação verdadeira, abrir achado separado, indicando se é hipótese, confirmado ou pendente conforme a evidência disponível. Comunicações permanecem minutas até autorização real.
