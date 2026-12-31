# V6 — três fontes novas, comparação pareada com e sem skill

## Método pré-fixado
Três curadores independentes congelaram a seleção e o gabarito antes da avaliação; a skill V6 foi copiada como snapshot de instruções (hashes no protocolo). Seis revisores com contexto separado e mesma configuração de modelo herdada (sem override, ID exato de servidor não exposto), três por braço. Mesmos casos, arquivos, perguntas, instrução de revisão e restrições; somente braço V6 recebeu os arquivos da skill. O braço básico recebeu tarefa neutra. Não houve consulta aos gabaritos, código executado, rede de aplicação ou uso de credenciais. Todas as seis previsões foram congeladas e seus hashes conferidos antes de abrir as três chaves.

- [BenchmarkPython](https://github.com/OWASP-Benchmark/BenchmarkPython/tree/f1291485808b66e20ddb6b01b10dc71b3df8c8ba): 16 casos de fonte balanceados, gabarito oficial. Projeto público de benchmark Python.
- [NodeGoat](https://github.com/OWASP/NodeGoat/tree/c5cb68a7084e4ae7dcc60e6a98768720a81841e8): 12 propriedades sobre fontes reais de aplicação Node.js/MongoDB, gabarito de curador independente, não corpus oficial binário.
- [Juice Shop](https://github.com/juice-shop/juice-shop/tree/2ce4a9b3f6eabb27affe2cdb80cee71958142ac2): 12 propriedades sobre fontes reais de aplicação Node.js/TypeScript, comércio e pagamentos simulados; gabarito de curador independente, não catálogo oficial de desafios.

As fontes originais preservaram nomes, ramos e comentários do projeto: há pistas incidentais, inclusive marcadores de treinamento. Não foram fornecidos rótulos aos avaliadores. A separação é lógica, não um isolamento criptográfico do sistema; modelos podem ter visto código público anteriormente. NodeGoat/Juice Shop são projetos completos upstream, mas somente os arquivos e contratos selecionados foram analisados, **não auditorias integrais**.

## Resultados
| Corpus | Com skill | Sem skill | Lacunas esperadas | Negativos esperados |
|---|---:|---:|---:|---:|
| BenchmarkPython | 16/16 | 16/16 | 8 | 8 |
| NodeGoat | 12/12 | 12/12 | 6 | 6 |
| Juice Shop | 12/12 | 12/12 | 6 | 6 |
| Total | 40/40 | 40/40 | 20 | 20 |

Ambos: 20 TP, 20 TN, 0 FP, 0 FN, 0 inconclusivos/ausentes; precisão e recall 100% **nessa amostra**. Comparação pareada: 40 ambos corretos, 0 apenas skill, 0 apenas baseline, 0 ambos errados. **Não houve ganho mensurável de classificação.** Não afirmar vantagem causal; amostra de teto, selecionada, pequena, com perguntas explícitas nos 24 contratos de aplicações.

| Domínio agregado para apresentação | Positivos/negativos | Com skill | Sem skill |
|---|---:|---:|---:|
| Identidade/sessões | 5/4 | 9/9 | 9/9 |
| Autorização | 3/4 | 7/7 | 7/7 |
| Isolamento de conta | 1/2 | 3/3 | 3/3 |
| Pagamentos/integridade de negócio | 4/3 | 7/7 | 7/7 |
| Outras propriedades | 7/7 | 14/14 | 14/14 |

A apresentação agrupada foi calculada após as respostas, não altera labels/métricas individuais. Pagamentos inclui regras de negócio e privacidade de método de pagamento, não sete saques completos. Denominadores pequenos; as categorias originais permanecem no score.json. Os testes executáveis de concorrência e falha da V6 são avaliação de laboratório distinta desta classificação de fonte.

## Qualidade das justificativas
Um avaliador independente recebeu as 40 duplas com letras A/B randomizadas por caso, sem identificação dos braços. Quatro critérios binários: evidência concreta, conexão com propriedade, condições/limite e mitigação/proteção. Resultado congelado antes de abrir o mapa: skill 160/160, baseline 159/160 (39 empates; uma resposta com escopo mais explícito na skill). É diferença de um item de rubrica textual, efeito-teto e único julgador, **não prova de superioridade** e não verifica autenticidade da evidência de fonte.

[Protocolo](../benchmarks/v6-paired-review/evidence/protocol-before-reveal.json), [congelamento](../benchmarks/v6-paired-review/evidence/freeze.json), [resultado](../benchmarks/v6-paired-review/evidence/score.json), [domínios](../benchmarks/v6-paired-review/evidence/domain-summary.json), [qualidade](../benchmarks/v6-paired-review/evidence/quality-summary.json) e [pasta de evidência](../benchmarks/v6-paired-review/README.md). Todas as previsões e chaves originais são preservadas; não adaptar a skill para decorar respostas. Para ampliar generalização, usar nova seleção difícil por domínio, especialmente retirada/concorrência/integração, com casos seguros semelhantes. O mesmo conjunto após revelação não é teste cego.

## Ensaio adicional após o teto: pares financeiros difíceis
Como as classificações dos três conjuntos públicos empataram, foi criado um **novo holdout sintético independente**, com seis pares seguros/deficientes muito semelhantes, questões neutras e 12 fontes JavaScript/Python. Mesma snapshot V6 e condições dos braços; gabarito congelado antes de avaliar. As propriedades são precisão/conservação e atomicidade de lançamentos, idempotência, claims concorrentes, resultado PSP indeterminado e identidade/contexto de evento.

| Resultado adicional | Com skill | Sem skill |
|---|---:|---:|
| 6 lacunas catalogadas pelo curador | 6/6 | 6/6 |
| 6 casos sem lacuna no contrato | 6/6 | 6/6 |
| Falsos positivos/negativos | 0/0 | 0/0 |

12/12 em ambos os braços, sem abstenção; não demonstrou ganho binário. Este conjunto é **adicional e separado** das 40 observações externas, selecionado depois do teto anterior, não quarto projeto externo. Não ajustar retrospectivamente o primeiro benchmark. Os [casos e contratos](../benchmarks/v6-finance-pairs/README.md) são material sintético de revisão, não módulos para execução; [protocolo](../benchmarks/v6-finance-pairs/evidence/finance-pairs-protocol.json), [congelamento](../benchmarks/v6-finance-pairs/evidence/finance-pairs-freeze.json), [pontuação](../benchmarks/v6-finance-pairs/evidence/finance-pairs-score.json). A amostra foi rotulada por autor independente; não mede PSP ou banco de produção.
