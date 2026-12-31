# Política de servidor, nuvem e containers
Versão interna 1.0 — aplicar por ambiente, não como script universal. Referências: [fontes INF-1 a INF-6](../references/infrastructure-sources.md).

## 1. Condições de aplicação
Classificar VM/bare metal, LXC ou outro container hospedado, orquestrador, PaaS e serviços gerenciados. Separar o componente sob controle do proprietário dos controles do provedor (kernel, cgroup, rede, persistência e backups podem não estar sob seu controle). Exigir evidência do provedor quando relevante. Não declarar um mecanismo aplicado só porque está disponível em documentação.

### Inventário mínimo
| Ativo | Ambiente | Dono | Suporte/versionamento | Identidade do serviço | Entradas/saídas | Dados | Limites | Recuperação |
|---|---|---|---|---|---|---|---|---|
| preencher por serviço | dev/staging/prod | pessoa/equipe | estado/versão | conta e papel | origem/destino necessários | classe | CPU/RAM/disco/processos | RTO/RPO |

## 2. Controles e critérios de verificação

| ID | Regra operacional | Evidência adequada e regressão | Dono típico |
|---|---|---|---|
| INF-01 | Manter inventário e apenas serviços necessários; remover/desativar serviços aposentados após aprovação. | comparar lista planejada com exposição efetiva fornecida; divergências registradas. Revalidar na implantação. | Infra |
| INF-02 | Apenas entradas necessárias por origem e destino, portas administrativas restritas e banco/cache/filas privados por padrão. | política de rede + evidência efetiva + teste autorizado de conectividade entre zonas sintéticas; revisar IPv4/IPv6, proxy, regras do provedor e portas publicadas pelo runtime. | Rede |
| INF-03 | Administração com contas individuais, MFA quando suportado, privilégios mínimos e acesso de emergência controlado; evitar administração anônima ou compartilhada. | exportação IAM sanitizada, revisão de privilégios e teste de acesso/revogação com conta de teste. | Infra/IAM |
| INF-04 | Processos de aplicação executam com identidade dedicada de privilégio mínimo. Dados graváveis ficam separados do binário e da configuração; proprietários e permissões coerentes. | manifesto + estado efetivo de UID/GID e ACLs sanitizado; teste de leitura/escrita mínima. | Infra/App |
| INF-05 | SO, kernel, runtime, proxy e bibliotecas suportados com atualização planejada; triagem de avisos com versão/risco e testes de compatibilidade. | inventário de versão e data, aviso do fornecedor, janela de manutenção, teste de serviço/reinício e registro de exceção. | Infra |
| INF-06 | Separar rede, dados, chaves, identidades, runners e permissões por ambientes. Sem cópia de dados de produção para teste por padrão. | diagrama, IAM e configurações independentes; teste sintético de identidades e conectividade. | Infra/DB |
| INF-07 | Definir limites efetivamente impostos de CPU, memória, processos e armazenamento por workload; quota de escrita e retenção de logs quando cabível. | política + evidência de cgroups/runtime/plano, teste sintético abaixo de limites definidos e verificação de alertas; sem teste de exaustão deliberada. | Plataforma |
| INF-08 | Logs de administração e mudanças críticos acessíveis só a funções necessárias, horário consistente e retenção/alertas definidos. | amostra sanitizada; evento simulado e correlação de horário; verificar acesso de leitura e descarte conforme política. | SOC/Infra |
| INF-09 | Backup segregado, acessos independentes, criptografia conforme ameaça, verificação de integridade e plano testado de restauração isolada. | relatório datado de restauração sintética, RPO/RTO medidos, versão, consistência e inventário de chaves necessárias. | SRE/DB |
| INF-10 | Container sem root quando compatível, conjunto mínimo de capabilities, sem modo privilegiado e sem expor socket/recursos sensíveis host a workloads não confiáveis. | especificação e configuração efetiva do runtime; comparar identidade/capabilities/montagens autorizadas; negar opções extras de criação via API. | Plataforma |
| INF-11 | Sistema de arquivos do workload somente leitura quando viável; volumes privados por identidade/tenant e montagens limitadas; saída de rede explícita por necessidade. | configuração + evidência de permissão; teste sintético de acesso a volume autorizado, bloqueio em outro contexto e escrita em diretório previsto. | Plataforma/DB |
| INF-12 | Perfis de isolamento suportados ativos conforme risco (namespaces, seccomp, AppArmor/SELinux e/ou VM), sem desativar mecanismos para contornar incompatibilidade. | documentação do runtime e estado efetivo; análise de lacunas na hospedagem compartilhada; revisão independente do modelo de isolamento. | Plataforma |
| INF-13 | Serviço que executa código de cliente não recebe credenciais de controle da plataforma ou permissões de criar processos globais. API de execução usa opções fixas validadas pelo servidor. | revisão de desenho, matriz de recursos, identidade dedicada por workload; teste sintético de autorização e de segregação. | Plataforma/App |
| INF-14 | Dependências externas (DB, resolver, proxy, armazenamento) têm timeout, retries limitados e comportamento ao falhar; configuração crítica inválida bloqueia ativação em vez de liberar acesso. | teste de falha simulada local, saída auditável sem segredos e retry limitado. | SRE/App |

A política não exige um único software de firewall, valor universal de RAM ou esquema de rede. Aceitar controles compensatórios apenas após avaliar o risco concreto e registrar prazo, dono e evidência.

## 3. Situações especiais
- **Ubuntu:** usar avisos e estado de suporte do fornecedor. Conferir políticas de atualização automática e reinício, coordenação de manutenção e instalações com variantes. Aplicar guias de compliance apenas após avaliar impacto; não executar uma remediação coletiva em VPS já operando.
- **Docker e similares:** rootless reduz autoridade do daemon quando compatível; não substitui isolamento de workloads. A imposição de limites de cgroup e namespaces depende do host. Em LXC/NAT, confirmar delegação com o provedor, incluindo rede IPv6, capacidades e limites; se uma restrição não for imposta, registrar pendência, não inventar resultado. Não montar o socket do runtime em workloads que executam código enviado por clientes.
- **PaaS:** não simular controles de host inacessíveis; coletar evidência contratual/de configuração do provedor, IAM do projeto, egress, região e limites do plano.
- **Pagamentos:** isolar credenciais de conciliação e movimentação financeira conforme escopo; manter workers e ambientes distintos quando justificável. Backup restaurado não autoriza reprocessar pagamentos reais; conciliar primeiro.

## 4. Plano de mudança seguro
Antes de alterar rede, firewall, acesso remoto, atualização do runtime, controle de identidade ou montagem de discos: especificar escopo, autorização, janela, dono, impacto permitido e condições de abortar. Registrar estado anterior sanitizado, acesso de emergência independente testado, snapshot/backup quando aplicável, e procedimento de reversão validado em staging. Aplicar menor alteração possível, uma unidade de cada vez. Verificar a manutenção de acesso administrativo legítimo por um canal previamente autorizado, funcionamento do serviço e controles esperados. Interromper se surgir perda de acesso, erro crítico, autorização frouxa, reinício não previsto, alteração de dados ou regressão de capacidade. Não restaurar uma configuração reconhecidamente insegura sem mitigação e autorização; isolar o serviço se a reversão tornar exposição inaceitável.

## 5. Frequência proposta (adaptar criticidade e contrato)
- Em cada deploy: alterações no inventário, permissões/identidades, exposição, limites, logs e rollback.
- Após alteração IAM/rede: confirmar impacto e controle efetivo.
- Semanalmente em ativos expostos: avisos de fornecedor, componentes críticos e backlog; encurtar conforme risco e exploração conhecida.
- Mensalmente: revisar identidades privilegiadas e regras alteradas, lacunas de cobertura e exceções.
- Trimestralmente ou após alteração do mecanismo: exercício de restauração sintética e registro RPO/RTO; intervalos menores se o risco justificar.
Este documento não instala monitores, mecanismos de firewall nem agendamento.
