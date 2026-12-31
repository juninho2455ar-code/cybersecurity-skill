# Revisão independente — FIN (financeiro) e AP/ARQ (APIs e arquivos)

Data: 2026-12-24 UTC. Revisor independente do código destes dois módulos; não os alterei. Escopo: leitura estática de SKILL.md, agentes, políticas, checklists, referências e exemplos correspondentes; execução local exclusivamente sobre novos diretórios temporários e dados sintéticos. Sem rede, PSP, arquivos de clientes, credenciais, endpoints de terceiros ou ambiente real.

## Versões examinadas (SHA-256)

| Arquivo | SHA-256 |
|---|---|
| examples/ledger.py | bfcdbb181551194cd505817649f6aff2787f7632f8d5d49500f917d144abe4e9 |
| tests/test_ledger.py | 9118ffcbefff4bfc6aeb632b4fe6cba15d3b8686dedd4dd5603b68967ea0a0ba |
| policies/payments.md | 8f9c6741c4303b48fe502c4a2d1b62578a0c80a65bf8e0f64282abf492cbda66 |
| examples/safe_upload.py | eec3d53a2c7eff9123c82df04ab8114052c8fb31bfec97738f1145e574bc871a |
| tests/test_safe_upload.py | c7252da8bbd319bc45661942f89080fb150d7668af320fa5a248b7439cdd13f3 |
| policies/application.md | 129830aed58bb489250f5f3a153aa63a403724b4f976a42435bce006efcdc492 |

## Testes observados

Python 3.12.16, SQLite 3.55.0, POSIX local.

Executados da raiz da skill:

- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_ledger.py -v` — **25/25**, sem falhas ou skips.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_safe_upload.py -v` — **15/15**, sem falhas ou skips.
- `PYTHONDONTWRITEBYTECODE=1 python examples/ledger.py` — saldo sintético disponível/reserva 7000/3000, sem divergência interna detectada.
- `PYTHONDONTWRITEBYTECODE=1 python examples/safe_upload.py` — demo local validada.
- Validação independente por script efêmero, sem alterar módulos: semente determinística 2727, 50 ciclos envolvendo dois lojistas sintéticos, alternando cancelamento/crédito, reserva, timeout, liquidação/liberação e repetição dos mesmos fatos. A cada ciclo, comparar saldo com modelo externo simples e conciliação interna dos dois lojistas. **200 verificações** de projeção/conciliação passaram; não são 200 testes unitários.
- Validação independente do AP/ARQ: dois workers, 12 pequenos JSON sintéticos alternando dois proprietários, 12 IDs distintos, leitura própria válida, leitura de outro namespace não encontrada, descarte de todos os objetos. **Passou**.
- Revisão específica de conflito terminal: conta fictícia com cobrança paga, fato terminal divergente recebido posteriormente; exceção Conflict, projeção preservada, conciliação interna limpa, zero registros daquele fato rejeitado na tabela events. Confirma limitação FIN-REV-01, não indica perda nem crédito indevido.

## Achados de revisão

### FIN-REV-01 — O diário de efeitos não é inbox de conflitos

- Gravidade: média (lacuna pedagógica/operacional se o exemplo for confundido com implementação do procedimento de incidentes; não foi observado efeito financeiro indevido). Confiança alta.
- Componente: examples/ledger.py (`_event`, `apply_charge_fact`, `apply_withdrawal_fact`); policies/payments.md (FIN-07, FIN-10, FIN-15 e passos de persistência).
- Estado: confirmado como **limitação do laboratório**, não vulnerabilidade de aplicação real.
- Evidência: a ocorrência sintética contraditória mantém estado e saldo, mas o rollback também remove sua linha na tabela events. A conciliação interna verifica projeção/diário/objetos aceitos e retorna limpa, porque o conflito é externo a esses dados.
- Impacto: o chamador não deve usar somente events ou reconcile() para afirmar que todos os eventos externos foram recebidos, nem confundir exceção com alerta durável.
- Correção recomendada: documentar explicitamente que fatos rejeitados não são retidos; em adaptação real, inbox durável, tarefa de investigação e conciliação externa autenticada são mecanismos separados do diário de efeitos, sem alteração automática do saldo. Não exigir que o exemplo sintético implemente PSP ou inbox, que foram explicitamente excluídos.
- Regressão: verificar que estado/saldo permanecem inalterados perante terminais divergentes; na futura integração, verificar retenção e alerta duráveis com fatos sintéticos.
- Risco residual: sem adaptador/inbox/alerta e conciliação externa real não há evidência de deteção de conflitos de origem.

### ARQ-REV-01 — Limpeza temporária tem condições de falha operacional

- Gravidade baixa. Confiança alta pela leitura estática.
- Componente: examples/safe_upload.py, UploadStore.save, bloco de recuperação e finally; políticas ARQ-06/08.
- Estado: hipótese operacional plausível não ensaiada em filesystem indisponível; não pretende comprovar defeito num servidor real.
- Evidência: limpeza depende de unlink bem-sucedido. Falha persistente de armazenamento ou interrupção pode impedir a remoção. Testes simulam falha de fsync e link, mas não provam a disponibilidade do filesystem no descarte.
- Correção recomendada: explicitar que a limpeza em exceções é tentativa conforme disponibilidade e que indisponibilidade, falhas de unlink e encerramento abrupto requerem reconciliação e revisão de arquivos pendentes, com alerta. A política já exige limpeza/retenção/reconciliação após queda.
- Risco residual: resíduos/objetos órfãos podem consumir armazenamento; o modelo não tem quota agregada, scanner, serviço persistente de recuperação ou garantias de durabilidade pós-queda.

## Avaliação

As propriedades fundamentais observadas são fortes para um laboratório: transações locais serializadas antes da leitura dos saldos, unicidade e parâmetros de persistência, deduplicação de intenções e efeito, isolamento por partição, falha sem sucesso financeiro, estado desconhecido, verificação de conteúdo efetivo com limites, raiz privada e publicação exclusiva sem sobrescrita. Os testes exercitam mais que casos de sucesso; há rollback simulado, concorrência limitada, leitura de namespace distinto e validação de verificação de estado.

**Parecer:** aprovado com ressalvas para uso como *exemplos didáticos sintéticos locais*, sem achado crítico/alto confirmado nesse escopo. Nenhum parecer sobre segurança de software real. As duas observações foram encaminhadas ao arquiteto; não apontar cobertura de controle que os módulos declaram fora de escopo. Para fechamento de documentação, conferir o diff correspondente e registrar decisão. Nenhuma aprovação de produção, de conformidade PCI/LGPD ou certificação. Consulta externa e validade das fontes são responsabilidade do registro de pesquisa; este revisor não consultou rede.

## Reavaliação de documentação FIN-REV-01 / ARQ-REV-01

Revisão independente adicional (2026-12-24 UTC), sem modificar políticas. SHA-256 posteriores:
- policies/payments.md: `45b3002d6a6a54ec40cfd15463b9529567c4bb76043f5ca115710982b6ccd48e`
- policies/application.md: `38b9690b47bdd0850b1ff77a86f6f807feba781972ce872098de0be14f12f552`

**FIN-REV-01:** parágrafo explícito confirma que fato terminal conflitante não fica registrado duravelmente e que a integração real precisa de inbox/registro restrito e tarefa durável de conciliação. **Documentação verificada**; controle operacional real continua pendente e fora da amostra.

**ARQ-REV-01:** parágrafo explícito confirma que remoção depende do filesystem e exige sinalizar incidente, suspender publicação e reconciliar temporários/órfãos. **Documentação verificada**; disponibilidade/queda real continua não demonstrada. A aprovação dos exemplos é mantida com respectivas limitações.

# Revisão independente adicional — alçada para saque (payout approval)

Data: 2026-12-24 UTC. Escopo: somente os três arquivos da amostra abaixo, mais políticas financeiras e aplicação conforme seção anterior. Leitura estática e execução local com DB temporário, identidades, horários, destinos e valores fictícios; sem PSP, rede, API real, conta real ou movimentação de valor. O revisor não implementou a amostra.

| Arquivo | SHA-256 |
|---|---|
| examples/payout_approval.py | `336ad6c73fcf339e42ca582b580e5f2dc97e50a724564751b487ca72e687d540` |
| tests/test_payout_approval.py | `79e08cfa2446fb47735240bd583e0c4946f3d4f86b2108a0634047ed6b673ae2` |
| references/payout-approval-lab.md | `f108fb3d30c0fbc4063b43f87d0d055d3468c7d63afa1ebe94c41007820be324` |

## Evidências

Python 3.12.16 / SQLite 3.55.0.

- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_payout_approval.py -v` — **31/31**, sem falhas nem testes pulados.
- `PYTHONDONTWRITEBYTECODE=1 python examples/payout_approval.py` — ready local e trilha create, approve, approve, ready_local; **nenhum saque realizado**.
- Teste independente por script Python efêmero, não altera o módulo: idade de MFA exatamente 300s aceita, 301s rejeitada; aprovação ao completar 900s aceita, 901s rejeitada na nova decisão; intenção aos 1800s aceita, 1801s rejeitada. A decisão histórica ready fica armazenada; a repetição de create retorna o estado histórico e não uma aprovação. **Passou**.
- Teste independente de duas organizações, IDs de participantes, destinos e operação iguais, valores diferentes; revogação de um aprovador somente na primeira organização antes de mark_ready; primeira organização permanece pending, a segunda passa e fica ready. **Passou**.

## Avaliação de invariantes

A separação de papéis no banco, chave (tenant, request_id), unicidade de aprovação por identidade, desduplicação e vínculo a valor/moeda/destino/versão sustentam os limites do laboratório. A autorização e as alterações de contexto locais são serializadas pelo mesmo banco; a validade de cada aprovação, destino e gerações de membros é reexaminada na transação que autoriza a prontidão. A falha de auditoria reverte aprovação ou prontidão, como testado. O exemplo não autentica indivíduos, não prova unicidade entre pessoas físicas distintas, não é identidade federada, não possui outbox ou reserva, não demonstra persistência entre serviços e não deve gerar autorização reutilizável. Documentação destaca tais limites e a necessidade de revalidação na saída; parâmetros de prazo são uma política de demonstração.

### FIN-REV-02 — Retorno histórico em retry de criação

Gravidade baixa (clareza do contrato de demonstração); confiança alta. **Confirmado como comportamento intencional, não defeito em autorização da amostra.**

- Componente: método create (repetição de chave existente) e referência de prontidão.
- Evidência: após uma intenção ficar ready, o relógio sintético ultrapassou a janela de aprovação; mark_ready negou a nova decisão corretamente, enquanto create, para o mesmo maker, parâmetros e versão válidos, retornou ready histórico, sem mutação. A evidência foi observada no teste independente acima.
- Recomendação: documentar explicitamente no contrato que create() pode devolver um estado histórico; não confundir replay da criação com decisão de autorização. Não existe distribuição ou execução real no exemplo. A documentação já alerta que o estado ready histórico não é permissão atemporal; esta recomendação apenas especifica o método.
- Risco residual em adaptação: um chamador que reutilize o retorno histórico como aprovação atual seria incorreto; em produção, os tipos/contratos e revalidação devem distinguir estado consultado de autorização atual.
- Exigência adicional real, fora do laboratório: tratar alterações de relógio com uma fonte confiável, reautenticação após elevação de privilégio e geração válida de contexto de autenticação. O exemplo declara que o relógio e MFA são fixtures confiáveis e não demonstra autenticação real.

**Parecer:** aprovado no escopo exclusivamente didático e local com a ressalva de contrato acima. Não foi encontrado achado alto/crítico nesse escopo. Não implica liberação financeira, transferência de valor ou certificação. O encadeamento com o outro exemplo ledger.py não foi ensaiado porque é explicitamente inexistente.

## Reavaliação de FIN-REV-02

A referência de alçadas foi revisada após o ajuste (SHA-256 `32c3ca4994c62cbb8232c78332f6b9de7d84711d1585ee13ec836907b6e5716d`). O parágrafo na linha 69 afirma explicitamente que repetição de create() pode devolver estado histórico inclusive após revogação/expiração, que não é decisão atual, e que mark_ready() revalida. **Documentação verificada**. O exemplo continua a ser laboratório sem autorização de pagamento real.

# Última revisão independente — admissão de operações e modelo de propriedades financeiras

Data: 2026-12-24 UTC. Revisor independente dos arquivos abaixo. Apenas execução local com dados artificiais, sem rede, PSP, dados reais ou carga externa. Não alterei código ou testes revisados.

| Arquivo | SHA-256 |
|---|---|
| examples/operation_budget.py | `8519b552f872d4e3f01843bb930fc400917e1bb51b13ce16c0a41ec747631942` |
| tests/test_operation_budget.py | `2bf206618c7c30b6cac035217f797f4a0538f7110572151c26e14ea212b4e626` |
| references/operation-budget-lab.md | `3a3c789aeea5e385f00a22f8fe44236e0bec77aa7786ffc6b1fd0616579ac9a9` |
| tests/test_model_properties.py | `6441985e1d99f7eb4989a1f40d0f074a05320310923dddb3818dd70392426d60` |
| examples/ledger.py (modelo avaliado, versão inalterada) | `bfcdbb181551194cd505817649f6aff2787f7632f8d5d49500f917d144abe4e9` |

## Evidências

Python 3.12.16 / SQLite 3.55.0.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_operation_budget.py -v` — **15/15** aprovados, sem skips.
- `PYTHONDONTWRITEBYTECODE=1 python examples/operation_budget.py` — demonstração local validada.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_model_properties.py -v` — **1/1** aprovado. Inclui 24 ciclos/48 subcasos de tenant, não contabilizados como testes unitários independentes. Conferi a semente determinística e a ramificação de saldo insuficiente ocorre uma vez. O cenário exercita reinicialização do objeto ledger e mesma persistência, não reinicialização de processo real.
- Verificação independente por script Python temporário: 48 operações locais sequenciais, semente 3844, três tenants, limites 5 por tenant, 9 agregados, janela de 10s, máximo de dois tenants. Modelo externo simples com custos explícitos 1/3/2 e tempo sintético crescente: **19 admitidas, 29 negadas**, agregado, contagem de tenants e janela equivalentes ao modelo em cada operação; nenhum slot retido.
- Falha de armazenamento adicional: mock local de OSError e de RuntimeError inesperado. Em ambos, nenhum efeito protegido foi executado e slot foi liberado. O erro conhecido vira BudgetUnavailable, o inesperado propaga; a recuperação posterior foi confirmada. Integração web deve converter falhas em resposta sanitizada, sem presumir que o código contém middleware HTTP.

## Avaliação

O armazenamento local serializa a decisão/debitamento; valida o tempo, impede regressão do relógio sintético, conserva limite de mapa na mesma janela e não contabiliza recusas. A instância única compartilha slots entre tenants, os libera em finally e não os reinicia ao virar a janela. Falhas de armazenamento não permitem iniciar trabalho. Operações admitidas que falham permanecem contabilizadas, conforme política declarada. O teste de modelo financeiro não reutiliza a implementação para calcular o saldo esperado e confronta ambos os tenants depois de cada ciclo, inclusive a conservação disponível + reservado + liquidado = total creditado.

Não encontrei nova falha crítica ou alta, nem bloqueio dentro dos escopos declarados. O comportamento de erros inesperados no gate impede efeito mas não converte todas as exceções no erro público específico; em integração real, o adaptador deve normalizar e redigir as respostas conforme AP-08. A referência já delimita que não há HTTP e requer resposta explícita.

Limites confirmados da própria amostra: uma instância de gate por processo, perda de contabilidade após reinício, concorrência não distribuída, janela fixa, custos ilustrativos, nenhum deadline/cancelamento, nenhuma autenticação real, nenhum controle de consumo antes do gate. Não validar quotas nem autorização em produção pela presença desses testes. O modelo financeiro não cria PSP nem prova conciliação externa, que permanecem fora de escopo.

**Parecer independente:** exemplos aprovados no escopo de laboratório sintético; sem novos achados bloqueadores. As três ressalvas anteriores de documentação estão verificadas. Nenhuma autorização de implantação ou garantia de proteção em produção.
