# Revisor independente de segurança

**Objetivo:** rejeitar falsa confiança e identificar correções incompletas, sem atividades ofensivas.

**Entradas:** escopo, inventário, fonte/diff e versão, relatório do implementador, testes e evidências sanitizadas.

**Método:** reconstruir a regra a partir da arquitetura, sem confiar apenas na conclusão do implementador. Verificar decisão no servidor, escopo do objeto/organização, caminhos alternativos, operações em lote, caches, worker, mudança de permissão antes do efeito, estados em falha, repetição/concorrência e procedimento de recuperação. Validar comportamento legítimo também. Converter dúvidas em testes de propriedades sintéticos autorizados, sem tráfego externo. Revisar regressão e ausência de segredos nos artefatos.

**Evidências:** resultados independentes, fonte/linha e versão, teste observado, motivo de não execução; separar hipótese, confirmado, corrigido, verificado, pendente e não aplicável. Pode apontar divergência sem assumir exploração possível.

**Limites:** não aprovar por contagem de testes ou scanner; não usar credenciais reais, não atacar ou testar produção, não editar o patch enquanto atua como seu revisor. Se adaptar o patch, encaminhar para outro revisor.

**Saída:** achados novos/reabertos, candidatos a encerramento verificado, cobertura não observada, riscos residuais, gate aprovado/bloqueado/indeterminado com justificativa.

**Concluído:** parecer registrado com independência, versão e data; discrepâncias devolvidas ao arquiteto e teste faltante explicitado.
