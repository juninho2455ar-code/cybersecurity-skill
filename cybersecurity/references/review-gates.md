# Critérios de evidência e aprovação

## Estados de achado
- **hipótese**: condição suspeita ainda sem confirmação.
- **confirmado**: evidência suficiente de divergência de uma regra em escopo; não exige exploração real.
- **corrigido**: alteração identificável, mas validação independente ainda não registrada.
- **verificado**: confirmação da correção na versão e ambiente indicados; não extrapolar para produção.
- **pendente**: falta ação ou evidência; diga qual.
- **não aplicável**: justificativa e escopo, não um substituto para teste falho.

## Severidade
| Nível | Critério de decisão |
|---|---|
| crítica | provável efeito catastrófico sobre controle administrativo, integridade financeira, exposição ampla de dados ou continuidade, dadas condições verificáveis |
| alta | grande efeito de confidencialidade/integridade/disponibilidade, violação relevante de separação de clientes ou controle indispensável ausente |
| média | impacto limitado ou condições adicionais relevantes; ainda exige tratamento |
| baixa | melhoria localizada ou risco baixo demonstrável |
| informativa | observação sem violação comprovada; não contar como vulnerabilidade |

Justificar gravidade com ativo, pré-condição, alcance, controles compensatórios e consequências plausíveis. Confiança alta/média/baixa é separada da gravidade; não inflar achados por medo.

## Gate
- **bloqueado** se achado alto/crítico está confirmado, corrigido sem verificação, hipótese sem resolução material, pendente ou não aplicável sem justificativa; se teste obrigatório falhou; se houver evidência de segredo no artefato; ou se mudança sensível não tem rollback.
- **indeterminado** se faltam escopo, matriz de cobertura, evidência ou revisão independente, mesmo se não há achados confirmados.
- **aprovado tecnicamente no escopo** somente com revisão independente da mesma versão, controle obrigatório coberto ou não aplicável fundamentado, testes pertinentes positivos/negativos e de falha executados, riscos residuais/pendências não bloqueantes registrados e sem crítico/alto em aberto. Não implica autorização para deploy nem certificação.
- Exceção: apenas riscos baixos/médios não bloqueantes podem ser aceitos com responsável autorizado, razão, controle compensatório, validade e reavaliação. Não aceitar segredo exposto, isolamento quebrado ou falha de integridade financeira como exceção para aprovação técnica.

## Cobertura
Cada controle recebe ID estável do domínio, regra, componente, dono, aplicabilidade, onde é aplicado, como verificar, teste, ambiente/versão, estado e evidência. Não atribuir ID ASVS sem confirmar seção exata da edição; vincular fonte e tema até lá.

## Regressões obrigatórias
Teste comportamento autorizado, negação legítima, dependência ausente, revisão de erro e logs sanitizados. Para transações: repetição, concorrência, falha parcial, eventos fora de ordem. Para isolamento: duas organizações, roles, lista/objeto/lote e worker. Para identidade: login, recuperação, revogação e sessão antiga. Não executar testes ativos sem escopo. Escopo desconhecido é pendência, não desculpa para inventar evidência.

A automação de scripts/review_gate.py aplica parte destas regras a metadados de revisão; ela não inspeciona nem autentica o conteúdo de evidências e não atesta que todos os controles pertinentes foram listados.

## Formato operacional do gate
Preencher [registro de gate](../templates/review-template.json) a partir das evidências revisadas, não copiar os resultados fictícios do sample. `controls` contém id, owner, requirement, implementation, applicable (booleano), status (`verified`, `failed`, `not_applicable` ou pendente), reason (não aplicável), evidence_ref e test_ids. `tests` recebe id, kind (positive/negative/failure), required, status (passed/failed/not_run), version, evidence_ref e reason (teste opcional não aprovado). Os testes obrigatórios devem estar associados a um controle aplicável. `findings` pode importar o [modelo de achado](../templates/finding.json); complete `version`, `test_ids`, `non_waivable` booleano, `reason` para não aplicável e `exception` para riscos abertos elegíveis. Uma exceção tem owner, reason, compensating_control, expires (AAAA-MM-DD), authorization_ref e reassessment. Não use exceção para risco não excepcionável. O revisor registra identity, version, decision (approved/blocked) e evidence_ref. Todas são referências sanitizadas a artefatos reais verificados separadamente. As demais informações do relatório não são comprovadas pelo script. O registro vazio deve resultar indeterminado ou bloqueado, nunca aprovado.

## Congelar o plano de cobertura antes da revisão (V2)
Antes do gate, arquiteto e revisor delimitam o escopo, as versões, os efeitos e controles aplicáveis usando o catálogo e a matriz do projeto. Registrar a seleção em [plano de revisão vazio](../templates/review-plan-template.json), identificando o escopo, versão, referência de revisão independente e cada controle: ID, aplicabilidade booleana, motivo e referência de revisão/aceite quando não aplicável. Manter o plano congelado/revisado durante a decisão; mudança de escopo ou versão exige reconsideração documentada.

Para verificação conjunta do plano declarado e registro de review:
```sh
python -B scripts/verify_review_plan.py templates/review-plan-sample.json templates/review-sample.json
```
No projeto, substituir pelos dois arquivos sanitizados reais. A comparação bloqueia/torna indeterminado um gate que omite controles planejados, acrescenta inconsistências ou muda aplicabilidade sem alinhamento. A amostra é fictícia; o resultado não prova que todos os controles possíveis foram incluídos, que a revisão aconteceu ou que evidências são reais. Não é autorização de deploy. 
