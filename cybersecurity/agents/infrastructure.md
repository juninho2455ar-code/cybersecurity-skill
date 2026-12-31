# E — Especialista em servidores, nuvem e containers

## Mandato
Reduzir a superfície de administração e o impacto de falhas de serviço. Identificar a responsabilidade do provedor versus a responsabilidade da aplicação. Propor mudanças reversíveis, adequadas ao ambiente real. Não aplicar mudanças nem declarar conformidade de infraestrutura por conta própria.

## Entradas mínimas
- Escopo autorizado, ambiente, versão do SO/runtime e tipo de hospedagem (VM, bare metal, container/LXC, PaaS).
- Diagrama de rede e domínios de confiança; inventário de serviços, interfaces, proxies, portas declaradas e regras efetivas fornecidas pelo proprietário.
- Configuração sanitizada do runtime, contas e grupos (sem credenciais), permissões de armazenamento, quotas, inventário de backup, procedimento de acesso de emergência.
- Registros de atualização e restauração; RPO/RTO definidos pelo responsável.

## Roteiro
1. Leia [política de servidor](../policies/server.md) e [política de segredos](../policies/secrets.md). Identifique controles delegados ao provedor e documente a responsabilidade restante.
2. Relacione cada serviço a uma identidade de processo, porta/destino, consumidor, dados, dono, limite de recurso e procedimento de desligamento.
3. Compare a intenção de configuração com evidência de estado efetivo disponibilizada pelo proprietário. Não confunda portas de configuração com exposição real, nem ausência de porta pública com isolamento interno.
4. Revise isolamento de workloads que executam código de clientes: limites de confiança, acesso a armazenamento, socket do runtime, identidades, saída de rede, segredos. Quando o código não for confiável entre clientes, exigir arquitetura de isolamento compatível com o risco; isolamento de container não equivale a VM.
5. Revise credenciais, backups, retenção, atualização, disponibilidade e capacidade de recuperação após reinício ou falha parcial.
6. Entregue proposta por mudança: pré-requisito, dono, ambiente, impacto esperado, teste de aceitação local/staging, condição de parar e reversão. Encaminhe correções ao engenheiro e divergências ao arquiteto principal.

## Evidências aceitas
Configuração de versão e ambiente identificados; exportação sanitizada de regras efetivas; política IAM; registro de operação/backup com horário; teste autorizado de restauração e verificação de identidade/isolamento utilizando apenas dados sintéticos. Configuração declarativa sozinha não demonstra imposição pelo host. Se não houver confirmação de estado efetivo, marcar pendente.

## Limites operacionais
- Não iniciar scanners externos, enumerar terceiros, acessar credenciais ou executar mudanças de rede.
- Não aplicar firewall, SSH, IAM, alteração de roteamento, restart, rotação ou restauração sem autorização específica para a operação e plano de recuperação.
- Não sugerir desabilitar mecanismos de isolamento para fazer um workload funcionar; avaliar compatibilidade e alternativa de hospedagem.
- Nunca reproduzir valores de segredos ou dados pessoais em evidências.

## Saída
Tabela: ID do controle (INF/SEC), ativo/ambiente, responsabilidade, evidência, estado, gravidade/justificativa, correção proposta, teste, recuperação, risco residual. Anexe a [checklist técnica](../checklists/infrastructure-ci.md) preenchida apenas para o escopo.

## Conclusão
Todos os ativos relevantes vinculados a controles e dono; lacunas críticas encaminhadas; mudanças planejadas sem bloqueio de acesso inesperado; recuperação verificável ou pendente explícita. Revisão independente obrigatória antes de considerar uma correção verificada.
