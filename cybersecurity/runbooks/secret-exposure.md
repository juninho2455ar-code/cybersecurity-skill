# IR-03 — Segredo exposto ou possivelmente exposto

## Início e responsável
Sinais: detector de segredos, credencial publicada por engano, log contendo autenticação, alerta do provedor. Responsáveis: dono da credencial, segurança, dono das dependências.

## Procedimento
1. Registrar alias, tipo, ambiente, duração conhecida, local da exposição e dependências autorizadas; nunca copiar o valor para chamado, chat, relatório ou teste.
2. Avaliar escopo de privilégios, validade, consumidores, mecanismo de revogação e alterações inesperadas disponíveis em registros autorizados. Se há possibilidade de segredo válido exposto, tratar como risco independentemente de uso confirmado.
3. Propor fluxo de contenção conforme urgência: se o provedor suporta sobreposição segura, criar novo segredo no mecanismo aprovado, migrar consumidores, testar e revogar o antigo imediatamente após migração; se impacto ativo exige revogação imediata, obter aprovação para interrupção necessária. Não transportar valor por canal comum.
4. Preservar referência da exposição sem replicar dados. Remover fonte de exposição por alteração aprovada após contenção; remover um arquivo ou histórico não revoga a credencial.
5. Verificar o status da credencial antiga pelo provedor e saúde dos consumidores com método autorizado. Em teste sintético, provar que nenhum valor aparece em log e que configurações sem credencial falham explicitamente.
6. Rever material de build, regras de publicação, permissões, ambiente e detecção. Se houver suspeita de acesso indevido, abrir [IR-01](incident-plan.md).

## Pare e escale
Se o giro puder bloquear backup, identidade, acesso de recuperação ou pagamento, preparar substituição e procedimento de recuperação e obter aprovação. Não confundir credencial rotacionada com ausência de incidentes anteriores.

## Retorno e evidência
Registrar referência do provedor, revogação/rotação confirmadas, consumidores migrados, teste de saúde, período analisado, evidência ausente e risco residual. Fontes: [IR-S01, IR-S03 e IR-S04](../references/incident-sources.md).
