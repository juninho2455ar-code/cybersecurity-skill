# IR-01 — Plano de resposta a incidentes

## Antes de usar
Defina donos, substitutos, canais primário e alternativo de comunicação, ambiente e fonte de verdade. Estes são procedimentos de referência; não concedem autorização de alterar produção, bloquear acesso, entrar em sistemas de terceiros ou enviar comunicações externas.

| Papel | Responsabilidade |
|---|---|
| Coordenador | Classificar incidente e impacto, obter decisões, manter linha do tempo e próximos passos. |
| Responsável técnico | Validar evidências, propor contenção específica e reversível, executar somente ações autorizadas. |
| Dono do serviço | Aprovar impacto operacional e critérios de retorno. |
| Privacidade/jurídico/comunicação | Avaliar obrigações aplicáveis e revisar comunicação necessária sem exposição adicional. |
| Responsável por evidência | Registrar origem, custódia, integridade e acesso. |
| Revisor independente | Verificar evidências e critérios de retorno; não assumir que toda correção funcionou. |

Uma pessoa pode ocupar mais de um papel em equipe pequena, mas as ações críticas exigem verificação independente quando viável. Se a evidência sugerir comprometimento ativo, priorize limitar impacto e obter ajuda competente. Evite operar pelo mesmo canal que pode estar comprometido.

## Classificação inicial orientativa
- **P1:** indício confiável de impacto ativo crítico (privilégio administrativo, integridade financeira, dados sensíveis, perda de controle ou disponibilidade importante). Acionar imediatamente o dono e responsáveis; avaliar medidas autorizadas.
- **P2:** risco relevante limitado a parte do escopo; investigar e preparar contenção, com reavaliação caso apareçam impactos adicionais.
- **P3:** alerta ou desvio ainda sem impacto demonstrado; validar hipótese, ajustar classificação e registrar.
- **Encerrado sem confirmação:** evidência suficiente aponta evento benigno; registrar justificativa e lacunas.

Tempos reais de resposta dependem da estrutura, SLA, fuso, contatos e risco. Não alegue que há plantão ou monitoramento instalado.

## Fluxo
1. **Identificar:** ID do incidente, hora UTC de detecção, fonte, serviços/contas afetados, sinais observados, informação disponível e confiança. Separar fatos de hipóteses.
2. **Preservar e classificar:** evidência original só com acesso autorizado e mínimo necessário; registrar custódia e hash quando aplicável (ver [IR-08](evidence-communication.md)). Não reproduzir segredos no chamado.
3. **Conter:** propor menor ação reversível que limite o impacto; avaliar dependências, disponibilidade, risco de perda de evidência, recuperação e aprovação. Registrar quem autorizou e quem executou. Reclassificar se novos ativos estiverem envolvidos.
4. **Corrigir:** confirmar causa ou hipóteses; aplicar correção local/staging autorizada, testar invariantes e revisar de forma independente. Implantação real depende de aprovação e plano de reversão.
5. **Recuperar:** verificar fonte de verdade, restauração ou reconciliação quando necessário, autorização e trilhas. Restabelecer por etapas aprovadas e monitorar sintomas conhecidos.
6. **Encerrar:** registrar decisão e responsáveis, impacto confirmado/indeterminado, lacunas, risco residual, ações preventivas com prazo e donos. Fazer revisão sem culpabilização; atualizar critérios e exercícios a partir da evidência.

## Roteamento
- [IR-02 Conta administrativa](admin-compromise.md)
- [IR-03 Segredo exposto](secret-exposure.md)
- [IR-04 Inconsistência financeira](financial-inconsistency.md)
- [IR-05 Indisponibilidade](outage.md)
- [IR-06 Perda de integridade](integrity-loss.md)
- [IR-07 Restauração](restore.md)
- [IR-08 Evidências e comunicação](evidence-communication.md)

## Campos obrigatórios do registro operacional
ID / status / classificação / coordenador e substituto / fonte / fatos / hipóteses / sistemas / janela UTC / impacto conhecido / risco de expansão / evidências e custódia / ações propostas / aprovadas / executadas / resultado / comunicação / próximo marco / critérios de retorno / plano de revisão / risco residual.

## Exercício de mesa
Sem acesso a produção: use um cenário fictício que começa com um alerta de privilégio não esperado e evolui para sessão revogada durante uma falha de auditoria. Peça à equipe que decida a fonte de confirmação, a contenção mínima, o estado da operação, o responsável, a prova de revogação e a decisão de retorno. Registre divergências e lacunas, mas não marque o exercício como teste de produção.

Fontes: [IR-S01 a IR-S03](../references/incident-sources.md).
