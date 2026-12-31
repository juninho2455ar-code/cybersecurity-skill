# IR-07 — Restauração segura e exercício de recuperação

## Pré-condições
Inventário e prioridades; donos; autorização específica para cada restauração; ambiente isolado; ponto de recuperação; backup e chaves disponíveis por mecanismo legítimo; planos de reversão; orçamento; objetivos RTO/RPO definidos. Um backup de produção não é dado sintético e exige autorização específica, tratamento de dados e ambiente adequado; não é necessário para validar os exemplos desta skill.

## Procedimento
1. Selecionar conjunto de recuperação com procedência, data, janela, dependências, consistência e acesso verificados. Identificar sinais de contaminação ou corrupção. Não escolher apenas pelo backup mais recente.
2. Preparar destino isolado com rede/integrações externas desabilitadas ou substituídas por stubs e credenciais diferentes. Não executar jobs que possam disparar pagamentos ou mensagens reais.
3. Restaurar em ambiente autorizado, com evidência de início/fim, versão, resultado técnico e erros categóricos; nunca em cima da única cópia disponível. Preservar origem e separar destino.
4. Verificar presença e consistência dos dados esperados; rodar testes de leitura, autorização, isolamento, integridade, filas, sessão e finanças conforme escopo. Comparar com fonte conhecida, sem expor dados nos relatórios.
5. Calcular RTO observado (tempo desde o marco inicial definido até validação de recuperação) e janela de perda observada para RPO. Se não houver marco confiável, registrar não medido. Incluir o tempo para verificação, não apenas duração da cópia.
6. Decisão independente antes de qualquer retorno real: integridade e regras críticas confirmadas, credenciais e dependências confiáveis, efeitos externos sob controle, desvio de RPO/RTO aceito explicitamente. Restauração de produção, corte de tráfego e descarte exigem autorização específica.
7. Registrar destino, resultado, impacto, pendências, evidência de reversão e atualização do plano. Descartar dados de exercício segundo regras aprovadas, sem apagar evidência necessária.

## Exercício de mesa (não é restauração real)
Simular perda de um banco contendo duas organizações e uma fila fictícia. Definir recuperação de aplicação e estados pendentes em ordem, indicar isolamento de saída e listar testes de tenant e idempotência. O resultado mede preparo do plano, não RTO/RPO real.

Fontes: [IR-S01 a IR-S03](../references/incident-sources.md).

**Precisão de evidência (V2):** uma colisão aparente entre retenção legal e exclusão não prova, por si só, restauração incorreta. Solicitar decisão vigente/autorizada, precedência aplicável, registro da reconciliação e efeito efetivamente promovido. Conflito comprovadamente não resolvido não autoriza promoção. Se a resolução e a aplicação não forem observadas, manter o achado como hipótese/pendente, não confirmar vazamento ou infração. A decisão de retenção exige responsáveis jurídico/dados quando aplicável; o laboratório não determina obrigações legais.
