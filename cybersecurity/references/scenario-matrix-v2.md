# V2: matriz executável de 30 contextos empresariais fictícios

O usuário pediu comparação em sites destinados a treinamento de segurança. Referências públicas reconhecidas incluem [OWASP VWAD](https://vwad.owasp.org/) e [guia educacional OWASP](https://devguide.owasp.org/en/07-training-education/01-vulnerable-apps/), consultados em 2026-12-24 UTC. No ambiente disponível, nenhuma aplicação desses catálogos foi executada, acessada para encontrar falhas ou varrida. A matriz local é alternativa defensiva, **não 30 sites executados**.

A [matriz](../benchmarks/scenario-matrix.json) traz 30 contextos de negócios de aplicação web (30 propriedades distintas, cada uma ligada a método de regressão). Executa somente testes existentes no pacote, sem parâmetros de alvo ou tráfego. Para repetir após alterações pertinentes:
```sh
python -B scripts/run_scenario_matrix.py
```
O [resultado](../benchmarks/scenario-results.json) documenta os métodos executados e seu status. Não somar novamente testes existentes na contagem global. Esses cenários verificam regras de negócios e falhas específicas dos modelos em processos locais; não medem sensibilidade de um scanner nem uma instância de produção. A avaliação qualitativa separada foi realizada por revisor a partir de fichas, sem consultar a chave esperada antes de responder; os resultados constam abaixo.

## Cinco referências educacionais identificadas (leitura pública apenas)
- [OWASP Juice Shop](https://owasp.org/projects/juice-shop): treinamento web.
- [OWASP WebGoat](https://owasp.org/projects/webgoat): treinamento de segurança em aplicações Java.
- [DVWA](https://github.com/digininja/DVWA): projeto aberto de treinamento com isolamento recomendado.
- [OWASP NodeGoat](https://owasp.org/projects/nodejs-goat): aprendizado de controles em Node.js.
- [OWASP Security Shepherd](https://owasp.org/projects/security-shepherd?tab=overview): treinamento web/mobile.
Consultadas as páginas oficiais de apresentação em 2026-12-24 UTC; nenhuma versão dos cinco projetos foi executada, auditada ou varrida. Links educacionais não concedem autorização automática para testes em instâncias públicas. O foco do pacote é engenharia de controles e testes próprios em ambiente local. 

## Qualidade de avaliação de evidência
A avaliação qualitativa de 30 fichas é separada de testes executáveis; a chave inicial foi fixada antes da leitura independente. Não alterar retrospectivamente a chave para produzir 100%. Uma classificação pode estar correta e ainda referenciar um controle genérico em vez do mais específico. Em caso de discordância, registrar resultados brutos e a decisão contextual do arquiteto; quando aplicável, reforçar no roteamento que limites de mensagens gerais (AP-07) e arquivos (ARQ-03) se sobrepõem, e não inferir upload onde a evidência não o especifica. Uma nova série de fichas ambíguas, com evidência incompleta e casos legítimos, é útil para avaliar falso positivo sem ensinar exploração.

## Resultado das avaliações independentes V2
- 30 fichas gerais: 30/30 classificações, 29/30 correspondências à chave de controle original, 30/30 campos completos. B17 descrevia tamanho de entrada sem indicar explicitamente arquivo; AP-03/AP-07/AP-10 são referências legítimas à validação geral, enquanto a chave só aceitava ARQ-03. Mantemos o resultado bruto 29/30 e esclarecemos a distinção no manual, sem alterar retroativamente a chave.
- 12 fichas ambíguas adicionais: 12/12 classificações e 12/12 correspondências ao menos a um controle esperado. Incluíram cinco contratos sem discrepância observada, quatro inconclusivos e três discrepâncias. O caso de gate só demonstra falha do gate, não comprometimento de um produto.
- As fichas são evidência escrita por fixtures e avaliadas por revisor sem abrir a chave antes de responder. Nenhuma vulnerabilidade em aplicação externa foi descoberta/testada e não há estatística de sensibilidade de scanner. 

Arquivos completos: [fichas gerais](../checkpoints/v2-comparative/cases.json), [chave geral](../checkpoints/v2-comparative/expected.json), [revisão geral](../checkpoints/v2-comparative/review.json), [resultado geral](../checkpoints/v2-comparative/comparison.json), [fichas ambíguas](../checkpoints/v2-comparative/hard-cases.json), [chave ambígua](../checkpoints/v2-comparative/hard-expected.json), [revisão ambígua](../checkpoints/v2-comparative/hard-review.json), [resultado ambíguo](../checkpoints/v2-comparative/hard-comparison.json).

### Segunda avaliação de qualidade
Uma revisão independente substantiva dos 42 resultados originais apontou dois pontos que precisavam de correção (saldo líquido vs bruto em B10; falta de prova de conflito de retenção *não resolvido* em B24), além de oito ressalvas de escopo. [Relatório integral](../checkpoints/v2-review-evidence-quality.md). Não reescrevemos os resultados nem a chave original. Corrigimos a política de saldo e o runbook de retenção e produzimos quatro novos casos de rechecagem, inclusive cenário explícito de upload (R17) e conflito de retenção que distingue inconclusivo de confirmado. O revisor independente classificou 4/4 e ligou 4/4 a controles esperados. Materiais: [casos](../checkpoints/v2-comparative/recheck-cases.json), [chave](../checkpoints/v2-comparative/recheck-expected.json), [resposta](../checkpoints/v2-comparative/recheck-review.json), [comparação](../checkpoints/v2-comparative/recheck-comparison.json). O resultado de rechecagem não apaga os problemas de qualidade da primeira rodada.
