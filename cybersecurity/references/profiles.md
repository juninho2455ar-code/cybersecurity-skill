# Perfis de aplicação

Selecione camadas **cumulativas** conforme dados, ameaças e efeitos. Não são classificações oficiais ASVS e não garantem conformidade. Nenhum perfil desobriga controles aplicáveis.

| Perfil | Exemplo | Camadas adicionais |
|---|---|---|
| WEB | site empresarial, catálogo, formulários | transporte, validação servidor, segredos, minimização de dados, logs, dependências, proteção de abuso, implantação e restauração |
| SAAS | painel de clientes, gestão multiempresa | WEB + isolamento por organização em todas as interfaces, autenticação forte para administração, revogação, exportações, cache e filas isolados |
| FIN | plataforma de pagamento, saldo, painel financeiro | SAAS + integridade financeira, transações, reserva, idempotência, autenticação de eventos, reconciliação, segregação de funções, reautenticação e aprovações adicionais, monitoramento nível operação |
| SENS | dados pessoais sensíveis, infra crítica, administração privilegiada | SAAS + redução de acesso, autenticação resistente a phishing quando disponível, trilhas segregadas, controles de recuperação, revisão de terceiros, avaliação legal e resposta a incidentes |

## Barreira por operação financeira crítica (FIN)
1. Proteger credencial humana e sessão; exigir reautenticação recente.
2. Checar identidade, organização, papel e recurso no servidor. Aprovação independente se categoria de risco exigir, sem autoaprovação.
3. Usar valores monetários discretos, contexto de moeda e destino conferidos em fonte autorizada, limites e regras de negócio no servidor.
4. Reservar estado e registrar efeito atomicamente, rejeitar transição não prevista.
5. Autenticar integração de acordo com documentação do provedor, correlacionar confirmação e manter pendente sob resultado desconhecido.
6. Registrar alterações sensíveis sem segredos, conciliar ledger/provedor, detectar divergência, bloquear efeito adicional em casos incompatíveis e revisar.
7. Testar recuperação e segregação. Não assumir que boas métricas de latência ou um teste verde comprovam proteção de todos os fluxos.

## Exemplo de separação de papéis (adaptar)
| Papel | Ações permitidas | Ações vedadas |
|---|---|---|
| cliente | visualizar seus próprios dados e solicitar operação | papel global; aprovar próprio saque de alto risco |
| operador | trabalhar em sua organização | mudar permissões próprias; consultar outra organização |
| aprovador | aprovar operações elegíveis em sua área | aprovar solicitação própria; alterar destino após aprovação |
| auditor | ler evidências com dados minimizados | escrever ledger ou autorização |
| workload | processar tarefa de escopo e identidade definidos | privilégio administrativo genérico |
| emergência | ação específica, temporária, auditada e revisada | acesso compartilhado sem rastreabilidade |

Aplicação a Pix: distinguir integração via PSP de participação direta. Regras de autenticidade de webhook, idempotência, estados, timeout, contestação e conciliação dependem do provedor. Não reutilizar os exemplos offline como ledger bancário sem adaptação, revisão e testes de integração. Cartões: identificar impacto sobre dados do cartão antes de determinar escopo PCI. Avaliar regulamentação brasileira com profissional responsável, não por semelhança de produto.

## Fila operacional de revisão
```sh
python -B scripts/select_controls.py --profile finance --feature uploads --feature workers > fila-revisao.csv
```
O script enumera os controles do catálogo e prioriza conforme perfil e recursos; **todos continuam não avaliados**, inclusive os não prioritários. A saída é fila de trabalho, não aprovação. O arquiteto completa o componente, dono, aplicabilidade e evidência na matriz oficial do projeto.
