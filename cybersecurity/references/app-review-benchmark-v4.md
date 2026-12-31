# V4 — avaliação prospectiva de revisão de fonte

Um agente separado preparou três projetos de domínio ficcionais e a chave de 18 contratos defensivos, em arquivos distintos da skill. As fontes são pequenos módulos Python e contratos, não aplicações web completas: Folio Reports (isolamento/projeção), Harbor Billing (integridade de pontos fictícios) e Orchard Accounts (decisões de contexto). Não executamos esses módulos e não existem serviços, credenciais ou dinheiro.

Outro agente recebeu SKILL.md, políticas pertinentes e os módulos/contratos, com instrução para não abrir a chave. Ele registrou evidência e justificativa por caso; previsões congeladas antes da comparação. SHA-256 do registro congelado: ba094913c22f98d76890914e40c2a71d88a0409650b2d50fa083bbee7e5a70cc.

## Resultado específico
| Métrica | Valor |
|---|---:|
| Casos | 18 |
| Lacunas esperadas e reconhecidas (TP) | 6 |
| Conformidades esperadas e reconhecidas (TN) | 9 |
| Inconclusivos reconhecidos | 3 |
| Falsos positivos | 0 |
| Falsos negativos | 0 |
| Previsões ausentes | 0 |

Precisão e recall nos 15 casos determináveis: 1,0; não extrapolar para outras aplicações. Os três projetos são pequenos e os contratos explícitos. É teste prospectivo de raciocínio sobre fonte, não benchmark estatístico de busca aberta por vulnerabilidades desconhecidas, nem auditoria de 3 sites. As anotações e pontuação não certificam as evidências. Um projeto externo com escopo real e revisão independente continua sendo necessário para avaliar desempenho prático.

Reprodução: [projetos e instruções](../benchmarks/app-holdout/README.md), [chave](../benchmarks/app-holdout/evidence/key.json), [previsões](../benchmarks/app-holdout/evidence/review-frozen.json), [pontuação](../benchmarks/app-holdout/evidence/scoring.json), [script](../scripts/score_app_review.py). Após ler a chave, os mesmos casos são regressão, não novo teste cego.

Em nova avaliação, separar autor do projeto/contrato, avaliador da skill e julgador; congelar versão, IDs, critérios, previsões e limitações antes da comparação. Não ajustar gabarito para elevar nota. Guardar erros e divergências, corrigir a orientação apenas com evidência e construir conjunto novo para reavaliação. Não executar código desconhecido nem teste de instância externa. Não contar as avaliações qualitativas como testes unitários.
