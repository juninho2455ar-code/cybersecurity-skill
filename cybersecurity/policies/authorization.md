# Política de autorização e isolamento de tenants — AUTHZ

Autenticação estabelece identidade; autorização decide ação sobre recurso. Nenhuma indicação visual, identificador não previsível, assinatura de token, WAF ou restrição de rede substitui essa decisão. Toda regra deve sobreviver aos caminhos alternativos (admin, API antiga, worker, cache, download, exportação, relatório e canal em tempo real).

## Modelo de decisão
Definir tupla (identidade atual, organização verificada, ação, recurso, atributos, estado, contexto de risco). O tenant é escolhido a partir de associação confirmada no backend e não pode ser substituído por um cabeçalho livre do cliente. Quando usuário pertence a múltiplas organizações, seleção/alternância de organização precisa de validação explícita. Serviços usam identidade de workload com delegação e escopo adequados, não credencial global para tudo.

### Matriz exemplo do laboratório local (não impor estes papéis a todos os projetos)

| Ação | Viewer | Member | Admin |
|---|---|---|---|
| Ler/listar documento | próprio, tenant atual | próprio, tenant atual | tenant atual |
| Alterar título | negar | próprio, tenant atual | tenant atual |
| Alterar owner/tenant/nota interna | negar | negar | negar (sem ação específica) |
| Exportar | negar | negar | tenant atual + MFA recente |
| Enfileirar atualização | negar | pode alterar o alvo | pode alterar o alvo |
| Executar job | decisão delegada revalidada | decisão delegada revalidada | decisão delegada revalidada |
| Recurso de outro tenant | negar | negar | negar |

Em aplicação real, elaborar matriz de ações explícitas para cada recurso/estado/campo e identificar consumidor, autoridade, proprietário da política e exceções. Autorização global administrativa, quando de fato necessária, deve ser explícita, minimizada, reautenticada, com delegação temporária e auditável; não presumir por papel chamado admin.

## Controles

### AUTHZ-01 — Negação padrão e função/método
Toda operação protegida exige decisão server-side. Rotas públicas constituem lista documentada. A regra cobre função específica, não apenas login ou prefixo de rota, e não concede acesso em falhas de dependências. A camada de domínio deve proteger ações invocadas por mais de um entrypoint.

**Aplicação**: middleware de autenticação + políticas da camada de serviço. **Teste**: cada ação disponível a um papel limitado é recusada sem papel, com papel distinto, com contexto expirado e quando não existe política; caso positivo comprova que o fluxo legítimo funciona. **Dono**: backend/arquitetura.

### AUTHZ-02 — Isolamento por objeto, proprietário e organização
Associar cada objeto a namespace/tenant e regra do negócio. Consultas e mutações filtram contexto verificado e objeto; preferir chave composta ou restrição equivalente quando IDs só são únicos dentro do tenant. IDs imprevisíveis não são garantia. Verificar mesmo tenant com proprietários distintos e tenants distintos, incluindo IDs sintéticos iguais em organizações distintas. Status e corpo da resposta não devem expor existência de objeto não autorizado sem necessidade.

**Aplicação**: serviço/repositório/storage. **Teste**: dois tenants com mesma referência local, caso de acesso próprio permitido, outro tenant/owner recusado sem mutação nem vazamento; repetir via downloads/relatórios quando presentes. **Dono**: backend/dados.

### AUTHZ-03 — Propriedades e escrita explícita
Definir schema de entrada por ação e projeção de saída por papel/contexto. Não fazer binding genérico de campos externos a objetos persistidos que possuam proprietário, saldo, papel, preço, destino ou status. Atualizar propriedades privilegiadas somente por fluxo dedicado e autorização específica. Bloquear campos desconhecidos ou definir descarte explícito que não altere estado; confirmar comportamento consistente em REST, GraphQL, RPC e importação.

**Aplicação**: validação, DTOs, serialização e serviço. **Teste**: request sintético com campo não permitido e campo legítimo não produz mutação privilegiada; resposta e exportação não carregam propriedade privada; caso positivo de atualização legítima. **Dono**: backend/API.

### AUTHZ-04 — Consultas, listagens, lote, exportação e relatórios
Filtros de tenant e escopo precisam alcançar consulta ao banco, contagens, agregações e metadados de paginação. Verificar item por item em lote; declarar política atômica ou resultado parcial sem revelar objetos negados. Limitar quantidade, cardinalidade e custo; não carregar todo o banco para só depois filtrar na memória. Exportação e links temporários têm autorização e proteção contra exposição acidental; acesso pode precisar ser revalidado na emissão e no uso.

**Aplicação**: repositório, serviço de relatórios e storage. **Teste**: totais, listas e resultados de dois tenants nunca misturam contextos; lote misto aplica política explícita; exportações e links expiram conforme política, acesso revogado não entrega artefato sem autorização. **Dono**: backend/dados.

### AUTHZ-05 — Delegação a workers, filas e integrações
Tarefa deve transportar referência de identidade/serviço, tenant e intenção verificáveis, não bearer cru nem papel do cliente. Worker revalida autorização conforme a política estabelecida e no momento adequado. Distinguir operação que precisa ser cancelada após logout (ex.: atualização delegada não confirmada) de operação lícita já comprometida em transação cujo processamento deve terminar (ex.: conciliação), com registro da autorização persistida e controle de transições. Evitar privilégio global; conta de serviço com escopo mínimo. Idempotência e atomicidade financeira seguem política específica.

**Aplicação**: consumidor de mensagem, agendador e integração. **Teste**: enfileirar tarefa sintética, alterar papel/tenant, revogar autorização e observar resultado previsto sem mutação indevida; repetição não duplica efeito; fila de outro tenant não mistura dados. **Dono**: backend/workers.

### AUTHZ-06 — Caches, canais e arquivos
Chave de cache segmentada por tenant, escopo e versão relevante, autorização antes de devolver valor cacheado; invalidação quando papel ou associação muda e política consistente de TTL. Confirmar que invalidar uma sessão não deixa canal aberto entregando dados protegidos. Cache privado e CDN exigem política própria. WebSocket/SSE verificado na inscrição e após alterações pertinentes; descarga de conexões e mensagens pendentes conforme SLA. Storage: política de objeto, tenant, links temporários e permissões de exclusão; não publicar arquivos privados.

**Aplicação**: cache/CDN, subscription/eventos, storage. **Teste**: sequência sintética organização A→B com IDs locais iguais não vaza valor; mudança de permissão interrompe acesso no prazo; revogação e expiração de links; sem teste de produção. **Dono**: plataforma/backend.

### AUTHZ-07 — Camadas adicionais de dados
Quando arquitetura permitir, restrições no banco (foreign keys/constraints com tenant, RLS e contextos por transação, políticas de acesso de contas de serviço, separação física onde risco exigir) limitam impacto. Não supor que RLS cobre conexões privilegiadas, funções com execução especial ou todos os caminhos. Pools devem resetar contexto de conexão com garantias; aplicar migrations e avaliar novas tabelas/policies e acessos de manutenção.

**Aplicação**: schema, permissões e pool. **Teste**: conta de serviço mínima e contexto sintético comprovam isolamento mesmo se uma consulta de aplicação estiver incorreta; testar reuso de conexão autorizado em banco isolado, mantendo o artefato da política e teste de migração. Não desabilitar política de produção. **Dono**: banco/infra/backend.

### AUTHZ-08 — Concorrência e momento de decisão
Evitar separação indevida entre autorização e efeito crítico. Quando decisão e mutação dependem de estado mutável, avaliar transação/controle de versão/restrições e consistência do serviço de permissões. Alteração de papel, mudança de proprietário e transferências concorrentes devem respeitar invariantes. Definir momento em que uma operação é considerada autorizada e o SLA para propagação de revogação; operações irreversíveis podem exigir verificação adicional antes de confirmação.

**Aplicação**: serviço transacional, armazenamento de políticas. **Teste**: coordenar duas operações sintéticas em pontos controlados antes/depois de revogação ou mudança de estado; comprovar resultado permitido pela política e sem efeito duplicado. **Dono**: backend/dados.

### AUTHZ-09 — Admin, suporte e exceções
Admin/suporte são interfaces tão sujeitas a autorização quanto usuário comum. Ações específicas, temporalidade, motivo, confirmação adicional onde necessário e registro. Contas de emergência e suporte não devem ter acesso geral por conveniência; definir limites, dados mascarados e autorização de acesso a identidades de clientes. Operações de delegação e mudança de papel não podem ser feitas por atualização genérica.

**Aplicação**: rotas administrativas, ferramentas internas e IdP. **Teste**: usuário comum não acessa funções restringidas; admin do tenant A não administra B salvo política explícita e devidamente comprovada; delegação expirada não funciona. **Dono**: segurança/backend/suporte.

### AUTHZ-10 — Efeitos observáveis, negação e auditoria
Autorização inconclusiva impede operação protegida. Eventos relevantes de negação, mudança de permissão, acesso elevado e exportação guardam identificadores minimizados, horário, ação e resultado, sem tokens ou dados não necessários. Resposta negada não pode esconder efeito realizado. Tratar indisponibilidade do serviço de autorização sem recorrer a papel privilegiado default. Correlacionar origem, serviço e efeito com registro minimizado; falha de auditoria em operação crítica tem decisão explícita na política.

**Aplicação**: serviços, middleware e trilha de auditoria. **Teste**: simular decisão indisponível, observar sem mutação; verificar eventos sanitizados e estado final após negativa; autorização positiva também testada. **Dono**: backend/observabilidade.

### AUTHZ-11 — Isolamento de ponta a ponta com evidência
A identidade e o tenant vinculados ao pedido devem acompanhar o efeito e a entrega, inclusive cache, fila/worker, arquivos e exportações. Exigir matriz por superfície, contraste legítimo/indevido e mudança de autorização no fluxo assíncrono. Evidência de mock não demonstra isolamento de armazenamento compartilhado real. Ver [matriz](../references/tenant-isolation-e2e-v7.md).

## Exemplo e limite
[Modelo Python](../examples/identity_access.py) e [testes](../tests/test_identity_access.py) mostram AUTHZ-01 a 05, parte de AUTHZ-08 a 10 (lock e revogação num único processo, sem auditoria). Testes comprovam negações e estado final em dados locais sintéticos. Não cobrem RLS, banco distribuído, filas duráveis, cache, download real, rede, MFA real, política de suporte, auditoria ou propagação entre serviços. Listagem é sobre fixture em memória, não implementação de consulta paginada de produção. Não implantar. A modelagem de fila possui semântica explícita: tarefas ainda não executadas são canceladas por revogação da sessão, sem efeitos financeiros.

## Fontes oficiais e aplicabilidade (consulta em 24/12/2026)
- [OWASP ASVS 5.0.0 — downloads oficiais](https://asvs.owasp.org/downloads/), V8 (Authorization), versão 5.0.0. Base de critérios verificáveis conforme escopo.
- [OWASP API Security Top 10 — edição 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/): API1 (objetos), API3 (propriedades) e API5 (funções) mapeiam AUTHZ-01–04/09; API4 e API6 inspiram limites aplicáveis. Documento de riscos, não cobertura integral de segurança.
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), manutenção contínua, sem versão fixa. Regras de menor privilégio, negação padrão, decisão centralizada e testes.
- [OWASP Multi Tenant Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html), manutenção contínua, sem versão fixa. AUTHZ-02 e 04–08; aplicar segundo modelo real de tenancy.

Não alegar que a simples leitura de normas equivale à certificação ou que um controle não testado está seguro.
