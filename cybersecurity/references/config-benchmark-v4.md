# V4 — avaliação independente de inspeção estática

Cinco projetos de configuração separados, escritos por avaliador independente: serviços fictícios de faturamento, reservas, documentos, logística e métricas. 15 arquivos reais no pacote de benchmark (Dockerfile, unit systemd, Compose JSON), não sites reais, serviços executados ou projetos de terceiros. O avaliador preparou a chave de 70 observações antes da execução. O desenvolvimento do parser conhecia os contratos das dez regras, não os rótulos das observações. A previsão original foi congelada antes de abrir o gabarito; SHA-256 da previsão original: eaee65d7f5b006eb4ac433e8240ee93e6f827b5f9e2726556f7da66467911f01.

Resultado original e rechecagem após revisão: 24 lacunas corretamente classificadas, 42 conformidades corretamente classificadas, 4 inconclusivos corretamente preservados; 0 falsos positivos, 0 falsos negativos, 0 ausentes. Este resultado é **específico das 70 observações**, não sensibilidade a vulnerabilidades de aplicações, nem permite extrapolar desempenho a sites desconhecidos. Os critérios e dados foram construídos para este ensaio, não amostra aleatória.

Materiais:
- [chave](../benchmarks/config-holdout/evidence/key.json), [previsões congeladas](../benchmarks/config-holdout/evidence/predictions-frozen.json) e [pontuação original](../benchmarks/config-holdout/evidence/scoring-original.json)
- [previsões recheck](../benchmarks/config-holdout/evidence/predictions-recheck.json) e [pontuação recheck](../benchmarks/config-holdout/evidence/scoring-recheck.json)
- [executor local](../scripts/run_config_benchmark.py), [pontuador](../scripts/score_config_benchmark.py)

Métricas: TP = gap previsto e rotulado; FP = gap previsto em caso rotulado pass; TN = pass previsto em pass; FN = pass previsto em gap; abstidos esperados gap/pass são separados e entram no denominador de recall/cobertura. Overclaims em inconclusivos separados. Ausência de previsão não conta como acerto, mesmo se o gabarito for inconclusivo. Nenhum denominador vazio é tratado como perfeição.

## Fonte de treinamento externa

O [WattzGOAT](https://github.com/wattzgoat/wattzgoat-web) se apresenta como aplicação de treinamento intencionalmente vulnerável. Inspecionamos apenas os arquivos públicos Dockerfile e docker-compose.instructor.yml, sem clonar/executar a aplicação, testar instâncias públicas, buscar exploits ou acessar contas. Observamos dez critérios declarados entre os dois arquivos; [registro agregado](../benchmarks/wattzgoat-config-observation.json) conserva SHAs de blobs e SHA-256. O resultado não comprova vulnerabilidades nem segurança de runtime; o laboratório tem finalidade educacional. Não contamos essas dez observações como resultados de teste cego, pois não existe chave independente específica para elas.
