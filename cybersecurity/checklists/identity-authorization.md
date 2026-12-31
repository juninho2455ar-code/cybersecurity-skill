# Roteiro de verificação conjunta: identidade, sessão e autorização

Use com os agentes [A](../agents/identity-sessions.md) e [B](../agents/authorization-isolation.md), políticas [IAM](../policies/identity.md) e [AUTHZ](../policies/authorization.md). Nenhuma caixa marcada por inferência: preencher status, referência à evidência/arquivo, dono, limite de validação e teste observado. Sem projeto, esta tabela é procedimento, não achado. Sem autorização explícita local/staging, não fazer testes ativos.

## 1. Preparação de evidência
- [ ] Inventário de entrada, login, recuperação, suporte, MFA, tokens, endpoints de todas as versões e consumidores internos.
- [ ] Identidades/tenants sintéticos confirmados: A1 (member), A2 (member), A3 (admin), B1 (member), B2 (admin); adicionar viewer/conta de serviço quando aplicável.
- [ ] Dados sintéticos: objeto próprio, outro owner no mesmo tenant, outro tenant, IDs locais iguais em tenants distintos, objeto privado e público, objeto após mudança de estado.
- [ ] Acordar semântica autorizada para revogação, job, sessão, MFA e logout; registrar regras e SLA de propagação.
- [ ] Ambientes, exclusões, duração, limites, credenciais de teste, mocks de falha, nenhum envio real, restauração e condições de interrupção definidos.
- [ ] Evidências sem tokens/segredos/documentos reais; relógio controlado quando apropriado.

## 2. Sessões e identidade

| Controle | Caso permitido e observação | Caso recusado e observação |
|---|---|---|
| IAM-01 | convite válido e identidade de teste ativada sem privilégio indevido | convite vencido/reutilizado ou conta desativada não produz sessão |
| IAM-02 | tentativa legítima dentro da política e recuperação com envio mockado | abuso simulado limitado, resposta uniforme no contrato de recuperação; não inferir latência sem medir |
| IAM-03 | admin com fator válido do IdP autorizado; reautenticação recente quando exigida | ausência de MFA, fator não verificado ou idade do desafio fora da janela não concede privilégio |
| IAM-04 | reset de teste válido consumido uma vez atomicamente, notificação sanitizada | token já usado/vencido ou finalidade diferente não altera autenticador; suporte incapaz de contornar prova |
| IAM-05 | nova sessão opaca/validada pelo backend | sessão prévia após rotação, token inválido ou contexto incorreto negado |
| IAM-06 | navegador de teste legítimo com cookies e CSRF no formato do framework | requisição mutável sem prova necessária de CSRF não gera efeito, cookies inexistentes/errados sem autorização |
| IAM-07 | antes de expiração sessão legítima funciona; usuário consegue encerrar as próprias sessões | relógio no limite absoluto/inatividade, logout, desativação e mudança de privilégio revogam sessão conforme SLA |
| IAM-08 | asserção destinada ao RP correto; identidade de serviço escopada | asserção inválida/fora da finalidade ou serviço sem escopo recusado por biblioteca real ou mock claramente rotulado |
| IAM-09 | acesso emergencial simulado justificado, auditado e restrito | acesso sem aprovação exigida ou fora do prazo negado; suporte sem prova não modifica identidade |
| IAM-10 | estado válido autoriza e gera audit trail conforme risco | indisponibilidade simulada do verificador/store impede mutação; logs sem segredo |

## 3. Autorização e tenant

| Controle | Caso permitido e observação | Caso recusado e observação |
|---|---|---|
| AUTHZ-01 | papel adequado conclui ação específica no backend | papel ausente/inadequado não altera estado em qualquer entrypoint |
| AUTHZ-02 | A1 lê próprio objeto; B1 lê o objeto de B | A1 não lê/edita de A2 nem de B; IDs iguais não unem namespaces |
| AUTHZ-03 | atualização de campo explicitamente permitido | envio de campo não autorizado falha ou é descartado sem efeito indevido; saída não contém campo privado |
| AUTHZ-04 | busca/lote/total/exportação legítimos com escopo | lote misto/relatório não revela objetos recusados, nem por contagem/metadado |
| AUTHZ-05 | job legítimo executado com contexto e efeitos esperados | revogação anterior à execução cancela tarefa se política assim determina; duplicata não aplica efeito duas vezes |
| AUTHZ-06 | cache/canal/storage legítimo dentro da associação | troca A→B, alteração de permissão ou link expirado não disponibiliza objeto indevido |
| AUTHZ-07 | conta de dados mínima e contexto correto acessam recurso permitido | contexto de tenant ausente/incorreto negado por camada de banco quando prevista; pool não retém contexto indevido |
| AUTHZ-08 | transação autorizada no estado correto e no instante definido na política | mudança de permissão/estado em ponto controlado impede efeito ilegítimo; corrida não viola invariantes |
| AUTHZ-09 | ação admin explicitamente escopada, com reautenticação quando exigida | membro e admin de outro tenant sem delegação negados; suporte não amplia privilégio |
| AUTHZ-10 | estado final e auditoria confirmam decisão legítima | erro/dependência indisponível não permite ação; negação comprovada por estado final, não apenas resposta |

## 4. Cobertura do exemplo incluído
[Exemplo](../examples/identity_access.py) e [testes](../tests/test_identity_access.py), executar em raiz:

    python -m unittest discover -s tests -p 'test_identity_access.py' -v

Observações válidas apenas no modelo de memória local.

| Controle | Evidência sintética disponível | O que permanece não demonstrado |
|---|---|---|
| IAM-03 | login admin sem flag de MFA negado, exportação exige MFA recente, reautenticação rotaciona | autenticador real, resistência a phishing, recuperação |
| IAM-05 | armazenamento de digest de bearer opaco aleatório, tokens malformados e antigos recusados | HTTP, assinatura JWT, OIDC, cookies e segredo no ambiente |
| IAM-07 | revogação via logout/papel/desativação, limites temporais, worker não renova inatividade | revogação entre processos, SLA, persistência, refresh token, sessões do IdP |
| IAM-10 | decisão negada e indisponibilidade simulada da consulta de papel, documentos sem alteração | auditoria, falha de dependências reais e alerta |
| AUTHZ-01–03 | casos owner, viewer, member, admin, escopo e projeção de campos | endpoints reais, outros canais, storage |
| AUTHZ-04 | lote limitado, lista/exports escopados, negação sem entrega parcial | paginação e agregações de banco, download |
| AUTHZ-05 | job local de atualização invocado uma vez, revogação e expiração revalidadas, colisão de ID não substitui tarefa | fila durável, retries, confirmação transacional financeira |
| AUTHZ-08 | lock single-process, execução concorrente do mesmo job uma vez | atomicidade distribuída, lock de banco, concorrência entre processos |
| AUTHZ-09/10 | admin apenas no tenant, negação sem mutação, exportação condicionada | suporte, delegação real, auditoria/disponibilidade |

Todos os outros controles da política exigem projeto ou integração de teste própria. O resultado do laboratório não autoriza publicar ou implantar a skill em produção.

## 5. Gate de conclusão
- [ ] Casos positivos e negativos previstos com evidência real do ambiente permitido, alterações do estado observadas, regressões preservadas.
- [ ] Lacunas e não aplicáveis têm justificativa, risco, dono e próxima verificação.
- [ ] Se há achado crítico de acesso indevido ou revogação com risco incompatível, não aprovar.
- [ ] Revisor independente conferiu as decisões e evidências sanitizadas; quem implementou não é a única aprovação.
