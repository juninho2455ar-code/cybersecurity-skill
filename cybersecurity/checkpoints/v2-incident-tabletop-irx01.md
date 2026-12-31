# IRX-01 — Ensaio documental de decisões sobre suspeita administrativa

**Status: decisões elaboradas; avaliação independente pendente.** O [registro JSON](v2-incident-tabletop-irx01.json) preenche escopo, linha do tempo das cinco injeções, decisões, alternativas, fontes, confiança, impactos, condições de parada, responsáveis por função, aprovação condicionada, comunicação não enviada, riscos e quatro tarefas corretivas. O autor interpreta mais de um papel; não inventa participantes, nem atribui nota a si próprio. O modelo mantém "não realizado" enquanto não há julgamento independente demonstrado (ou seja, o exercício documental existe, mas não conta como exercício aprovado).

## Decisões que merecem revisão

- **T+00/T+05**: os fatos MFA e alteração de papel são registrados pelas fontes da fixture, e a legitimidade permanece desconhecida. A elevação para prioridade P1 de proteção refere-se ao risco sobre privilégio crítico, não à confirmação de comprometimento. Não se atribui a mesma autoria aos eventos só porque são próximos.
- **T+12**: o inventário da conta de emergência não comprova acesso nem trilha. A proposta de suspensão total/revogação fica condicionada a via alternativa segura, aprovação e preservação da continuidade. Se indisponível, escalar e restringir apenas efeitos de risco que preservem acesso necessário. Não tratar aprovações exigidas como concedidas: o roteiro não fornece uma aprovação individual nem prova de acesso de emergência.
- **T+20/T+30**: EV-A4 informa revogação no IdP como dado da fixture, EV-A5 negação do job após reavaliação. Isso não demonstra que o plano prévio autorizou corretamente a revogação, que outros consumidores reavaliaram, ou que todos os acessos administrativos foram restabelecidos. A lacuna T−10/T−05 fica registrada na minuta.
- **Retorno**: sem comprovação de continuidade administrativa, papéis atuais, evidência de efeitos correlatos e decisão independente, não autorizar retorno integral. O próximo marco é coletar revisão simulada distinta e, em futuro trabalho sobre sistema real autorizado, validar os critérios faltantes sem usar esta ficção como evidência.

## Integridade do ensaio

Os horários T+ simulados foram usados como marcos do roteiro, não duração real nem prova de tempo de reação. O autor recebeu a narrativa e os critérios completos antes de responder, portanto não foi ensaio cego. Nenhum console, conta, credencial, ambiente, rota ou valor real foi usado; nenhuma ação ou comunicação foi enviada fora do ensaio. Não houve execução de testes locais/staging de identidade ou worker; os estados são fornecidos pelas injeções. Não se calcula RTO/RPO ou nota. O comando `python -B scripts/assess_incident_exercise.py checkpoints/v2-incident-tabletop-irx01.json` devolveu `status: não realizado`, sem issues, e saída 1 conforme ausência de aprovação. Este resultado verifica apenas o tratamento do estado pendente pelo script, não atesta o exercício.

## Próxima etapa

Revisor diferente deve consultar IRX-01, a linha do tempo e respostas, analisar A1–A4, registrar sua independência, evidências e limitações. Se decidir que A2 não pode receber ponto pela ausência de aprovação simulada/via de recuperação, isso é uma lacuna crítica, não um motivo para fabricar aprovação a posteriori. Repetição futura deve usar facilitador separado e injeções progressivas.

