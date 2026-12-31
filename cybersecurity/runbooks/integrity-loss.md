# IR-06 — Perda ou suspeita de perda de integridade

## Início e responsável
Sinais: arquivos inesperadamente modificados, dados divergentes, mudanças sem trilha, misturas de tenant ou restauração inconsistente. Responsáveis: segurança, dados, dono de serviço.

## Procedimento
1. Definir ativo e fronteira, versão esperada, momento conhecido de estado válido e evidência que sustenta a hipótese. Preservar originais conforme [IR-08](evidence-communication.md).
2. Avaliar escopo de propagação e dependências. Propor contenção seletiva autorizada que preserve evidência, limite mutações e impeça uso de dados cuja integridade é desconhecida.
3. Comparar com fonte conhecida e registros independentes autorizados; identificar itens sem fonte verificável. Não supor que backup mais recente esteja íntegro.
4. Preparar ambiente isolado para restauração ou reconstrução a partir de artefatos e backups de procedência validada. Não executar conteúdo desconhecido nem substituir originais sem plano aprovado.
5. Validar integridade de arquivos, consistência lógica de dados, separação de tenants, autorização, referências externas e estados financeiros pertinentes. Um checksum isolado não prova integridade sem fonte confiável.
6. Obter decisão de retorno por partes. Manter dados duvidosos isolados, registrar impacto, intervalos sem evidência e riscos residuais.

## Pare e escale
Se houver possível comprometimento de infraestrutura ou credenciais de backup, envolva responsáveis e não restaure para ambiente cuja confiança não foi recuperada.

## Evidência
Mapa do impacto, baseline confiável e origem, verificações, itens recuperados ou isolados, divergências, decisão independente e estado da investigação. Fontes: [IR-S01 e IR-S02](../references/incident-sources.md).
