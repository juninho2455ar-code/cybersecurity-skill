# IR-04 — Inconsistência financeira

## Início e responsável
Sinais: saldo interno diverge do provedor, efeito repetido, estado pago sem confirmação, saque reservado incorretamente, timeout após envio ou retorno incoerente. Responsáveis: financeiro, integração, dados e coordenador.

## Procedimento
1. Delimitar referência interna, horários, moeda, tipo de operação, provedor e partição/tenant. Não exportar dados financeiros pessoais desnecessários. Preservar trilha autorizada.
2. Se a confirmação estiver indeterminada, impedir novo efeito sobre a mesma operação até resolver o estado. Propor pausa seletiva de efeitos afetados ou reservas adicionais conforme política aprovada; não parar toda a plataforma por padrão.
3. Comparar fonte autoritativa do provedor, ledger, reservas, eventos e estados locais. Separar transação realmente rejeitada, pendente, confirmada e indeterminada. Não usar navegador ou resposta HTTP isolada como prova de liquidação.
4. Verificar duplicidade, transição permitida, unidade monetária e concorrência, sem operar transações reais em testes. Corrigir código e elaborar plano de reconciliação revisável com eventos sintéticos.
5. Ajustes financeiros reais, estornos e liberações exigem aprovação específica e trilha; não sobrescrever silenciosamente totais ou apagar entradas históricas. Se necessário, preparar lançamentos compensatórios documentados conforme o sistema aprovado.
6. Reconciliar por janela: quantidade/valor de entradas e saídas por moeda, referências pendentes, divergências e justificativas; verificar efeitos antes de liberar fluxo. Suspender decisão sobre casos ainda indeterminados.

## Pare e escale
Qualquer discrepância sem fonte de confirmação, divergência que crescente ou conta comprometida exige escalada ao responsável. Nunca repetir pagamento ou saque apenas para descobrir se a primeira tentativa ocorreu.

## Retorno e evidência
- Invariantes financeiros locais testados: repetição, concorrência, reserva e falha parcial.
- Conciliação autorizada sem divergências inexplicadas na janela definida; casos ainda indeterminados isolados e com responsável.
- Decisão de retomada e plano de observação aprovado; relatório registra limitações e diferenças entre teste sintético e confirmação real.
Fontes: [IR-S01 e IR-S06](../references/incident-sources.md).
