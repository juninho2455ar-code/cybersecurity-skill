# Modelagem de ameaças aplicada — exemplo empresarial fictício

Use o [registro de ameaças](../templates/threat-register.csv) depois de inventariar recursos e mapear fronteiras. Este exemplo ensina a ligar decisões de arquitetura a requisitos verificáveis; não é diagnóstico de um serviço real. Nenhuma linha está aprovada ou testada no projeto. Use os identificadores de fluxo do projeto e os IDs reais do [catálogo](control-catalog.csv).

## Da propriedade ao teste

| Ativo / fluxo fictício | Hipótese de falha | Barreira proposta | Evidência exigida | Dono sugerido |
|---|---|---|---|---|
| Relatório de organização / exportação | Trabalho em fila usa contexto de autorização antigo | Autorização por organização no pedido, worker e entrega; revogação interrompe novas operações | Teste de mudança de papel com dois tenants sintéticos; nenhum relatório entregue indevidamente | Backend + identidade |
| Conta administrativa / alterar privilégios | Provedor de identidade indisponível impede confirmação de identidade atual | Negação segura para operações sensíveis, via política explícita; recuperação independente auditada | Teste de dependência indisponível; autorização negada, caminho de recuperação registrado | Identidade + plataforma |
| Saldo / reserva de saque | Duas operações legítimas competem pelo mesmo saldo | Reserva e decisão atômicas no armazenamento; idempotência e conciliação | Teste de propriedade com duas operações simultâneas e resultado financeiro único, sem saldo negativo | Financeiro + armazenamento |
| Arquivo privado / download | Permissão removida entre geração e disponibilização | Checagem no momento da entrega; expiração e revogação conforme modelo do link | Teste após perda da permissão, validação de acesso e política de eliminação | Backend |
| Trilha de auditoria / mudança de destino | Armazenamento da auditoria indisponível durante alteração crítica | Política de falha segura e evidência durável alinhadas à transação | Teste sintético de falha parcial, garantia de ausência de efeito não rastreável | Financeiro + observabilidade |
| Release / alteração de esquema | Rollback destrutivo após migração incompatível | Migração faseada, plano de recuperação revisado, ensaio com snapshot fictício | Teste de restauração e de compatibilidade entre versões, sem dados reais | Plataforma + revisão |

## Critério defensivo
1. Antes da correção, classifique cada hipótese pela evidência existente, não pelo impacto imaginado; não invente falha confirmada.
2. Aponte a camada que controla a decisão: identidade, serviço, armazenamento, execução assíncrona, integração ou operação humana. Uma camada secundária não prova a primária.
3. Registre comportamento positivo legítimo e negação segura, degradação de dependências e resultado observado após reteste.
4. Para risco residual, descreva exposição que permanece mesmo com a barreira, responsável e condição de revisão. A ausência de achados não significa ausência de risco.
5. O arquiteto valida vínculos entre ameaça, fluxo, controles, evidência e decisão de release; o revisor não pode ser o único autor da própria correção.

Não inclua segredos, identificadores pessoais reais, URLs internas sensíveis ou dados financeiros verdadeiros em exemplos compartilhados. Mantenha os registros do projeto em armazenamento aprovado.
