# IR-05 — Serviço indisponível

## Início e responsável
Sinais: latência sustentada, taxa de falhas, fila represada ou dependência sem resposta. Responsáveis: operação, dono do serviço e dependências. Não assumir causa maliciosa sem evidência.

## Procedimento
1. Registrar janela, serviços, funções indisponíveis, dependências e sintomas. Validar sinais por fontes autorizadas; verificar alterações recentes e capacidade.
2. Separar efeitos que exigem consistência/autoridade de leituras públicas. Ativar modo reduzido previamente aprovado somente se seus limites mantiverem autorização e integridade.
3. Se houver backlog, controlar admissão e processamento conforme capacidade; limitar retries. Avaliar efeitos externos em estado desconhecido antes de reprocessamento.
4. Propor reversão de implantação ou recuperação de dependência com plano de retorno, autorização e proteção de evidência. Não aplicar reinício em massa ou limpar filas/dados como diagnóstico automático.
5. Revalidar saúde, latência, erro, disponibilidade das dependências e funções críticas com dados sintéticos em local/staging. No retorno real, confirmar por observação autorizada e progressiva.
6. Atualizar status e canais aprovados; comunicar impacto observado, não prometer horário sem base.

## Pare e escale
Se ação puder eliminar registros, bloquear acesso de recuperação, gerar duplicidade financeira ou aumentar o impacto, parar e obter apoio. Se integridade estiver em dúvida, seguir [IR-06](integrity-loss.md).

## Critérios de retorno
Confirmar janela acordada de estabilidade, ausência de novos erros críticos, tratamento de backlog e estados desconhecidos, resultados dos controles específicos e aprovação do dono. Registrar objetivos reais RTO/RPO e eventuais desvios. Fontes: [IR-S01 e IR-S02](../references/incident-sources.md).
