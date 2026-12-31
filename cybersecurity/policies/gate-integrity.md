# GATE — integridade da decisão de aprovação e evidência

Uma aprovação automatizada jamais deve ser confundida com autorização de deploy ou certificado. O gate é uma decisão técnica de escopo, feita sobre evidências específicas, atuais e revisadas. Não deve inventar resultado, aceitar autoaprovação ou ignorar nova evidência. A assinatura, procedência, execução real e vínculo de identidade dependem de sistemas autorizados e revisão independente.

| ID | Regra | Evidência e regressão | Responsável |
|---|---|---|---|
| GATE-01 | Revisão independente da alteração. Mesmo sujeito não pode aprovar sua própria correção; papel e contexto do revisor são revalidados. | fixture autor/revisor distinto; autoaprovação, revogação e papel alterado negados. | Arquiteto/CI |
| GATE-02 | Evidência vinculada a artefato, versão, escopo, configuração, critérios de teste e instante observado. Mudança invalida decisão anterior. | alterar digest ou metadados revisados; nova aprovação não pode reutilizar hash anterior. | CI/Revisor |
| GATE-03 | Requer resultado observado atual e inventário canônico dos testes exigidos. Não escolher resultado antigo aprovado e ocultar falha mais recente; empate ambíguo requer revisão. | fixture dois resultados em ordem temporal, falha posterior, sucesso posterior sem revisão e empate. | CI |
| GATE-04 | Rollback necessário e verificado para mudança crítica; sua evidência também precisa ser atual/canônica para o alvo de restauração. | fixture falha posterior e empate de evidência de rollback bloqueiam prontidão. | Operação/CI |
| GATE-05 | Ausência de evidência, teste ignorado, resultado desconhecido ou escopo indefinido não é aprovação. | relatórios fictícios vazios/incompletos, status inválido e não aplicável contraditório são bloqueados/indeterminados. | Revisor |
| GATE-06 | Risco alto/crítico em aberto impede aprovação técnica; exceções de baixo/médio risco não excepcionáveis também não são permitidas. Exceção elegível tem responsável autorizado, justificativa, prazo, compensação e reavaliação. | fixtures de risco aberto, exceção vencida, revogada, sem dono e mudança de papel. | Segurança/Negócio |
| GATE-07 | Contagem de testes, scanner sem alertas ou digest não autentica execução nem prova ausência de falha. Relatar cobertura e resultados não verificados. | análise de saída local, status de ferramenta, revisão de evidências, discrepâncias e teste independente. | Arquiteto |
| GATE-08 | Separar decisão de release de promoção real. Revalidar no ponto de mudança com política atual; efeito externo desconhecido nunca é sucesso fictício. | teste local de revogação e mudança de artefato; verificação de deploy separada e autorizada. | CI/Operação |
| GATE-09 | Medir a correção em suíte congelada com estado antes/depois e preservar testes legítimos. | Falha para sucesso, regressão, persistência e inconclusivos separados; mudança de suíte invalida comparação. | Revisor/QA |

Laboratórios: [gate de release](../references/release-decision-lab.md), [regras de evidência](../references/review-gates.md) e [avaliação V2](../references/scenario-matrix-v2.md). Nenhum instala workflow, publica código, valida identidade real ou comprova que um artefato é seguro.
