# V7 — revisão de código expandida em NodeGoat e Juice Shop

Escopo: projetos de treinamento públicos, cópias locais fixadas por commit, estática defensiva sem instalar dependências, iniciar aplicações, credenciais, tráfego em instâncias públicas, exploração ou modificação. São projetos já utilizados em contratos selecionados da V6; a expansão não é novo ensaio cego, e não apura recall de vulnerabilidades desconhecidas. Não reproduzimos valores sensíveis ou respostas de desafios.

## NodeGoat
[Commit c5cb68a7084e4ae7dcc60e6a98768720a81841e8](https://github.com/OWASP/NodeGoat/tree/c5cb68a7084e4ae7dcc60e6a98768720a81841e8). Inventário de 111 caminhos rastreados no repositório. Núcleo funcional próprio definido no escopo: 31/31 arquivos revisados (server, rotas/DAOs, templates e scripts do cliente); cobertura global de 45 arquivos integralmente revisados e 66 exclusões justificadas (tutoriais/gabarito, vendor, lockfile tratado como metadado e demais artefatos não funcionais). Dependências resolvidas, avisos de segurança, configuração viva, banco, runtime e casos reais não foram validados. O domínio inclui contribuição e benefícios, não um PSP ou ledger bancário real.

Achados: 14 causas de vulnerabilidade identificadas em fonte, 7 lacunas de configuração/controles e 5 hipóteses separadas. Condições didáticas e comentários autoexplicativos limitam cegueira e não provam efeitos reais. Relatório anterior e [ampliação com ledger de arquivos](../benchmarks/v7-expanded-reviews/nodegoat-expanded.json) preservados.

## Juice Shop
[Commit 2ce4a9b3f6eabb27affe2cdb80cee71958142ac2](https://github.com/juice-shop/juice-shop/tree/2ce4a9b3f6eabb27affe2cdb80cee71958142ac2). Revisão por camadas e passes suplementares, cobrindo inventário dos arquivos selecionados como first-party backend/frontend. Não confundir arquivo lido com verificação de todo comportamento ou de todas as dependências.

| Camada | Inventário | Revisão funcional integral / fluxos rastreados | Parcial | Exclusões |
|---|---:|---:|---:|---:|
| Backend | 119 | 76 | 18 | 25 |
| Frontend | 235 | 157 | 23 | 55 |
| Soma de inventário | 354 | 233 | 41 | 80 |

Nenhum caminho do inventário ficou **sem classificação**; todos os arquivos funcionais não excluídos passaram por leitura integral ou parcial, mas os 41 parciais permanecem sem verificação de todos os fluxos/proteções. Exclusões: pedagogia/soluções, vendor e ferramentas não funcionais conforme arquivos. Não declarar auditoria integral completa. As listas de cobertura e razões individuais estão no [backend final](../benchmarks/v7-expanded-reviews/juice-backend-final.json), [frontend inicial](../benchmarks/v7-expanded-reviews/juice-frontend.json), [suplemento A](../benchmarks/v7-expanded-reviews/juice-frontend-supplement-a.json), [suplemento B](../benchmarks/v7-expanded-reviews/juice-frontend-supplement-b.json) e [cobertura consolidada](../benchmarks/v7-expanded-reviews/juice-frontend-merged-coverage.json).

Observações backend: 28 confirmações estáticas condicionais ao código/laboratório, 2 discrepâncias estáticas sem validação de impacto em runtime, 1 hipótese e 5 lacunas arquiteturais/configuração. Frontend: 9 achados estáticos e 1 hipótese, 2 observações que não são contabilizadas como vulnerabilidade; suplementos identificaram controles positivos e não agregaram causas independentes. **Não somar as 28 e 9 como vulnerabilidades distintas**, pois as fronteiras podem compartilhar causas de sessão, renderização, autorização e negócio. A evidence por função, linha e mitigação está nos arquivos JSON. Não há confirmação por testes ativos, full coverage de dependências ou teste de MongoDB real. A UI não substitui controles do servidor.

## Resultado
Esta expansão melhora cobertura de leitura de fonte comparada à seleção anterior, não é métrica de descoberta livre cega (o projeto já era conhecido); a medição prospectiva nova é feita sobre Lumen Books com chave separada. Não se atesta segurança de nenhuma das aplicações de treinamento ou de seus deployments.
