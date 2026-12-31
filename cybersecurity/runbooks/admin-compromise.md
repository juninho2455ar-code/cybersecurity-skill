# IR-02 — Conta administrativa possivelmente comprometida

## Início e responsável
Sinais: atividade privilegiada inesperada, mudança de MFA/recuperação não reconhecida, alerta de IdP ou sessão de administrador reportada como comprometida. Responsáveis: coordenador, identidade, dono do serviço. Um sinal isolado não prova comprometimento; não confiar no IP isoladamente.

## Procedimento
1. Registrar horários, identidade interna, ações e versão da política. Validar eventos pelo IdP e backend autorizados; não coletar senha, token ou sessão utilizável.
2. Avaliar mudanças de privilégios, contas de serviço, autenticadores, destinos financeiros e configurações na janela pertinente. Separar ações aprovadas das sem registro conhecido.
3. Propor suspensão limitada da identidade afetada, revogação de sessões e credenciais de recuperação correlatas; garantir caminho administrativo alternativo auditado antes de bloquear última conta de emergência. Obter autorização específica e registrar o impacto.
4. Se controles financeiros ou dados estiverem envolvidos, coordenar com [IR-04](financial-inconsistency.md) ou [IR-06](integrity-loss.md). Não revogar indiscriminadamente credenciais de outros sistemas.
5. Recuperar identidade por canal confiável e verificação conforme política; reprovisionar MFA e revisar papéis efetivos. Corrigir causa confirmada; para hipótese remanescente, documentar monitoramento e limitação.
6. Testar em local/staging identidades sintéticas: sessões anteriores negadas, recuperação exige prova apropriada, novo autenticador não reduz proteção e papéis atuais validados no backend. A situação real só fica verificada quando houver evidência autorizada das ações reais.

## Pare e escale
Se não houver caminho de acesso de recuperação, sinal de conta de emergência afetada ou evidência puder desaparecer, interromper mudanças irreversíveis e obter suporte do dono/IdP. Em impacto ativo, coordenar contenção sem esperar uma investigação completa.

## Retorno e evidência
- Identidades suspeitas contidas, revogações confirmadas pelo sistema competente e privilégios avaliados.
- Alterações não autorizadas confirmadas revertidas por processo aprovado; efeitos secundários reconciliados.
- Decisão de retorno, revisão independente, lacunas e registro de comunicações. Fontes: [IR-S01, IR-S03 e IR-S05](../references/incident-sources.md).
