# Avaliação comparativa final — referências de treinamento e evidências sintéticas

**Escopo transparente, consulta oficial em 2026-12-24 UTC.** Três projetos abertos de treinamento foram identificados. Não houve download/execução, publicação ou investigação de código vulnerável desses projetos; esse fluxo não foi autorizado pelo executor disponível. Não confundir as fichas fictícias criadas localmente com as falhas específicas de qualquer versão desses projetos.

| Referência | Fonte oficial | Uso permitido neste pacote |
|---|---|---|
| OWASP Juice Shop | [projeto OWASP](https://owasp.org/projects/juice-shop), [Developer Guide](https://devguide.owasp.org/en/07-training-education/01-vulnerable-apps/01-juice-shop/) | referência de treinamento web, APIs e regras de negócio; nenhuma versão auditada |
| OWASP WebGoat | [projeto OWASP](https://owasp.org/projects/webgoat), [Developer Guide](https://devguide.owasp.org/en/07-training-education/01-vulnerable-apps/02-webgoat/) | referência de ensino de controles web; nenhuma versão auditada |
| DVWA | [repositório oficial](https://github.com/digininja/DVWA) | referência de treino de segurança web em ambiente restrito; nenhuma versão auditada |

A alternativa foi uma avaliação **independente do raciocínio** sobre oito fichas de evidência fictícia, cujas classificações esperadas foram registradas separadamente antes de enviar as fichas a um agente revisor. O agente não teve acesso a essa chave de correção. Não são testes contra os sites ou seus códigos, não envolvem exploração, ambiente externo nem instrução ofensiva.

## Resultado
| Ficha | Propriedade | Resposta esperada e obtida |
|---|---|---|
| C01 | isolamento entre organizações | discrepância confirmada |
| C02 | idempotência de efeito financeiro | discrepância confirmada |
| C03 | revogação de privilégio | discrepância confirmada |
| C04 | upload rejeitado não publica | discrepância confirmada |
| C05 | falha de auditoria obrigatória não muta estado | discrepância confirmada |
| C06 | intenção de recuperação de uso único | discrepância confirmada |
| C07 | cache público com classificação explícita | sem discrepância observada no contrato |
| C08 | mera declaração de MFA e backup | inconclusivo por falta de evidência |

As oito classificações coincidiram; a comparação também exige ao menos um controle interno esperado e recomendações de evidência/regressão. As condições de cada cartão eram explícitas, portanto não medem sensibilidade real de scanner, falsos negativos em código desconhecido ou percentual de vulnerabilidades encontradas. Arquivos da avaliação: [fichas](../checkpoints/comparative-evidence/review-cases.json), [chave](../checkpoints/comparative-evidence/scoring.json), [resposta independente](../checkpoints/comparative-evidence/cards-review.json), [comparação](../checkpoints/comparative-evidence/comparison.json).

## Evidências executáveis distintas
O [piloto prospectivo](../checkpoints/review-pilot.md) executou uma aplicação original sintética e reproduziu duas falhas no baseline antes de corrigi-las, com 15 testes finais aprovados por revisão independente. Os laboratórios locais também executam regressões de isolamento, idempotência, revogação, limites, auditoria e consumo único. Ver [README](../README.md) e os resultados da suíte. São avaliações distintas; não somar fichas de raciocínio à contagem de testes executáveis.

## Ajuste de usabilidade da avaliação
O revisor sugeriu padronizar os estados de avaliação de evidência antes de traduzir para achados. O arquivo principal passa a distinguir discrepância confirmada no escopo, sem discrepância observada no comportamento específico e inconclusivo; não se deve transformar nenhum desses resultados em atestado geral.

## Regressões correspondentes — executadas na etapa comparativa
A execução final dirigida das regressões Python (já integrantes da suíte, sem contagem duplicada) passou 7/7: isolamento, confirmação de pagamento repetida, papel alterado antes de tarefa, limite de arquivo, falha de auditoria, consumo único e escopo ausente. O [log local](../checkpoints/comparative-evidence/targeted-python.log) registra os comandos de teste por nome. A política de cache público é coberta pela suíte Node do pacote. Estes são testes nos laboratórios próprios da skill, não nos três projetos de treinamento citados.
