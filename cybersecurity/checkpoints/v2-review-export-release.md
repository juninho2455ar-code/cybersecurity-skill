# V2 — revisão independente de exportação e decisão de release

Data UTC: 2026-12-24T05:25:55Z. Revisão independente da implementação, com fixtures locais em memória; sem acesso a produção, rede, credenciais, arquivos/dados reais ou serviço externo. Nenhum arquivo revisado foi modificado. Este checkpoint descreve a revisão inicial, antes de eventuais correções por outro implementador.

## Versão examinada

| Arquivo | SHA-256 |
|---|---|
| examples/data_export.py | beb42d5a692fad7f449c814a2720a1a26fa10f91964c55656b6e32aa9e161cb6 |
| examples/release_decision.py | bc7e18a5b61e7f92c844ed072fc54bcbb916668825397ea3e790aa2a56d437ab |
| tests/test_data_export.py | 7e34b94ea3e6cfd48d8591fa46723d98b0cc1cde2a362287c4f25185ff3f1c82 |
| tests/test_release_decision.py | fdd7e4a16dc33022504b27861191c19bf77bb6b6d264740df23aee7266784c08 |
| references/data-export-lab.md | 21120074f1fab5ec1b893cca053aa8bee615861b8962094920655daa639c434c |
| references/release-decision-lab.md | 13bb34f9182ec9e30ab5247f3c016240b2aa6eb79b18cc752b43df046f9a4441 |

## Evidência observada

Comandos executados na raiz da skill:

- `python -B -m unittest discover -s tests -p test_data_export.py -v` — 13/13 métodos aprovados.
- `python -B -m unittest discover -s tests -p test_release_decision.py -v` — 38/38 métodos aprovados.

Exportação: escopo de consulta fixo por tenant e parâmetros SQL, seleção em allowlist com projeção explícita, regras de finalidade/role, associação do mesmo solicitante, reemissão da geração, revogação preventiva + reavaliação, exclusão/consumo/auditoria numa transação SQLite com lock local. Testes existentes confirmam limite de linhas, preparações concorrentes limitadas, unicidade de retirada, falha de auditoria revertendo efeito e expurgo controlado. Limites de volume total/bytes e ambiente distribuído estão declarados pendentes; a identidade é um pressuposto do adapter.

Release: digest dos bytes e binding do manifesto aos registros selecionados, verificação de referências, estados observados, frescor das evidências, revisão distinta do autor/época vigente, revogação, rollback requerido, inventário canônico de achados, exceções temporárias de baixa/média e bloqueio alto/crítico. Não há deploy; a confiança nos registradores e a ausência de garantia transacional entre decisão/promoção estão expressas.

## Gaps confirmados em verificações adicionais

### EXP-REV-01 — relógio inválido não é tratado como dependência indisponível

- **Gravidade proposta:** média no laboratório, potencial maior em sistema de entrega sensível; confiança alta.
- **Regra:** retirada expirada não passa; expurgo respeita prazo; falha de uma dependência crítica deve negar a operação em vez de promover disponibilização ou descarte.
- **Local:** examples/data_export.py, `_transaction()`, atribuição de highwater por `max()` sem validar relógio.
- **Condição sintética observada:** preparar relatório em t=0; o relógio injetado retorna NaN. A chamada de retirada retorna bytes, pois a comparação não avança o highwater. Em outro caso, após preparar relatório com dois eventos novos, relógio retorna +infinito; expurgo remove uma preparação e dois eventos antes do prazo, com highwater infinito.
- **Resultado observado:** `clock_invalid_claim_released_bytes=True` e `invalid_positive_infinity_sweep_counts=(1,2)`. Nenhum dado real ou arquivo persistente envolvido.
- **Correção recomendada:** validar valor interno como número finito, não booleano e com representação segura, antes de alterar highwater ou executar qualquer mutação. Falha inválida impede retirada, preparação, alterações e expurgo; highwater válido anterior preservado. Adicionar regressões de NaN, +inf e -inf, tanto para retirada quanto expurgo, confirmando nenhum consumo nem descarte. Não confundir contrato de monotonicidade no processo com validação da dependência ou segurança de relógio distribuído.
- **Estado:** confirmado, correção a cargo do implementador. Sem efeito em serviço real.

### REL-REV-01 — resultado posterior conflitante conhecido pode ficar fora das referências revisadas

- **Gravidade proposta:** média no laboratório; potencial alto em um gate real se aceitar evidência passada quando há falha posterior conhecida do mesmo check/digest. Confiança alta para comportamento observado.
- **Regra:** teste obrigatório precisa refletir evidência atual; revisão vinculada a evidência não deve continuar positiva quando o resultado relevante do CI muda.
- **Local:** examples/release_decision.py `evaluate()` e `review_binding()`: ambos consomem somente IDs selecionados por release.tests, enquanto inventário canônico completo é aplicado a findings.
- **Condição sintética observada:** fixture válida com evidências observadas em t=950, revisão em t=980, avaliação t=1000. Inserir no registrador confiável nova evidência observada de falha do mesmo check authorization/digest em t=990 sob nova referência, sem alterar referências do manifesto anterior.
- **Resultado observado:** baseline elegível, e depois do resultado posterior conflitante ainda elegível. O binding não muda. Trata-se de seleção de metadados no laboratório, não demonstra uma forma de modificar CI/CD real.
- **Correção recomendada:** definir uma política canônica de tentativa/resultados por digest e check no registrador confiável (por exemplo, resultado mais recente observado e conflitos de mesma ordem bloqueando quando a ordem não é inequívoca). Confrontar referências do manifesto com esse resultado canônico; vincular a revisão à versão relevante da evidência de modo que nova tentativa útil exija reavaliação/revisão. Se uma organização permite repetir uma verificação falha, documentar quais resultados podem substituí-la e preservar trilha. Adicionar teste de falha posterior omitida, conflito/tie, tentativa posterior bem-sucedida legitimamente revisada, e tentativa de digest distinto que não altera gate corrente.
- **Estado:** confirmado para o comportamento do modelo. A documentação explica que adaptadores são confiáveis e que qualidade real da evidência não é demonstrada; o gap se refere à seleção entre registros que já existem, não à capacidade de fabricar registros.

## Decisão

Funções centrais de autorização/consumo transacional/retencão e avaliação de evidência passaram pelas suites observadas. As duas lacunas de robustez e coerência são acionáveis, portanto **revisão ainda condicionada à correção e validação** destas propriedades, não certificação. Não há achado crítico/alto confirmado em produção; nenhuma aplicação real foi analisada. Após correções, repetir somente suites e propriedades afetadas, atualizar hashes e registrar resultados pós-correção. Testes e documentação devem manter limitações: autoridade de identidade e evidência externas, ausência de deploy, retenção não legal, segurança distribuída e recuperação não demonstradas.

## Revalidação após correções — 2026-12-24T05:27:25Z

Versões independentes observadas:

| Arquivo | SHA-256 após correção |
|---|---|
| examples/data_export.py | 0f9d9b2f45a94e1d43ce0b887745a9f6b50098567c5ce1fd5c96848fd6b7562c |
| tests/test_data_export.py | 0c48d1ca96cb31cfc32b209017320700f9fd59cc33973eb87dd0d2c983fec92b |
| examples/release_decision.py | b5fcfd2aae1de02b0ce3b7c8827683f32b104949325b34f6298754b366d96199 |
| tests/test_release_decision.py | 58f1135bcc5d550176e369e603525981d6fa5df80b3f5027786df62fc564896c |

Mesmos comandos anteriores: exportação **14/14**, release **41/41**, todos aprovados. Nenhum código revisado alterado pelo revisor.

- EXP-REV-01 original: **verificado corrigido para NaN, ±inf, booleano e número negativo**. Verificação independente comparou o conteúdo integral de staging, auditoria e highwater antes/depois da retirada e do expurgo com cada valor; todos inalterados. Restabelecimento de relógio válido permitiu retirada legítima.
- REL-REV-01: **verificado corrigido quanto aos registros de teste obrigatórios**. Verificações independentes demonstraram: falha posterior de mesmo digest/check negada; novo resultado aprovado exige atualizar manifesto e revisão; empate temporal é negado mesmo com dois resultados positivos; resultado futuro não autoriza; falha de digest diferente não interfere no candidato.
- Documentação de ambos tinha hashes iguais aos da revisão inicial no momento deste reteste; atualizar a contagem e especificar a regra canônica/validação do relógio quando registrar a versão final.

### Observações adicionais acionáveis

**REL-REV-02, coerência de rollback (média no laboratório, confiança alta):** a mesma lógica canônica foi acrescentada aos testes obrigatórios, mas não aos registros separados de rollback. Uma fixture válida continuou elegível após o registrador receber uma falha posterior observada com mesmo digest candidato e mesmo digest de destino, sob novo ID. Outro destino de rollback pode ser legitimamente distinto; a observação se limita ao mesmo par candidato/destino. Recomenda-se definir seleção canônica para o par, exigir a referência mais recente inequívoca e revalidação da revisão; testar resultado posterior falho e recuperação por novo ensaio aprovado/revisado.

**EXP-REV-02, robustez de tipo/representação do relógio (baixa, confiança alta):** o inteiro finito sintético 10^30 passa pelo filtro atual, entra no highwater e depois falha ao ser vinculado ao SQLite (OverflowError). Uma tentativa posterior com relógio válido continua falhando por highwater fora da representação suportada. Não houve liberação nem descarte nessa verificação; é uma indisponibilidade residual de fixture causada por dependência interna anômala. Recomenda-se validar representabilidade segura e limites plausíveis antes de atualizar highwater, e registrar falha no contrato de indisponibilidade. Um projeto deve definir limites de relógio e precisão com base no contrato da sua autoridade temporal.

Decisão: os achados originais foram revalidados e as duas novas condições residuais encaminhadas. Nenhuma rede ou produção foi envolvida. Os resultados não atestam comportamento do CI ou banco distribuído real.

## Revalidação final das correções residuais — 2026-12-24T05:28:29Z

| Arquivo | SHA-256 observado |
|---|---|
| examples/data_export.py | abca1f6c2611761a3602cdbf214b81452ef7321ae68729dff027c009344d70ec |
| tests/test_data_export.py | 7eb7ca56363f471a264f2eff5a51d3b1ac33ddf5600fca6b15b772f34078deac |
| references/data-export-lab.md | 14c9a7efe41f5944e191ff639d42a7c2635f457d6eefb360b90eb9e12b5a43e4 |
| examples/release_decision.py | 08cb7622f6bff37b35f2848a6a6ec08aeb23b109222fe149244d643f72e876ce |
| tests/test_release_decision.py | 32e1e0582f15884a9983635caf8353399f2bceb3fa71b2443b0dda7bf8d42808 |
| references/release-decision-lab.md | f87964332f621fda6447ec2d83b99ccd70f13017a0b4200e506f69bb6ca2ad8d |

Comandos anteriores reexecutados: **14/14** métodos de exportação e **44/44** métodos de release, sem falhas.

- **EXP-REV-02 verificado corrigido:** teste independente com 10^12+1, 10^30, 10^400, NaN, ±inf, booleano e número negativo, aplicado a todas as quatro operações (retirar, preparar, expurgar, revogar via adapter administrativo). Cada chamada recusada com Unavailable; conteúdo integral de staging, auditoria e highwater preservado. Relógio válido em seguida permite retirada original. Limite numérico ajuda a evitar falha de representação; não prova integridade de relógio real nem define a detecção de saltos anormais em produção.
- **REL-REV-02 verificado corrigido:** teste independente confirma falha posterior do mesmo par candidato/destino negada; resultado posterior positivo exige seleção canônica nova e revisão nova; empate de resultados mesmo se ambos positivos bloqueia; futuro bloqueia; falha de destino diferente não altera a validade da opção de recuperação escolhida e previamente ensaiada.
- Correções preservam confiança explícita nos adapters e evidências internas; o laboratório não integra fontes reais de relógio/identidade/CI nem promove artefatos.

**Parecer final de escopo:** os quatro gaps reproduzidos nas versões anteriores estão corrigidos e verificados nas propriedades descritas, sem defeito significativo adicional observado nesta revisão limitada. Os exemplos podem seguir para composição e gate geral do pacote, sujeitos às limitações já descritas (identidade/evidência externa, ausência de deploy, garantias distribuídas e retenção legal não demonstradas). Não equivale a uma aprovação de sistema real.
