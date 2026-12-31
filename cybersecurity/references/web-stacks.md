# Adaptação da cybersecurity a stacks web empresariais

**Escopo:** aplicações web e SaaS, incluindo checkout e área administrativa. Este guia é um mapa de pontos de integração a confirmar no projeto, não uma coleção de configurações prontas para publicar. Consulta documental em 2026-12-24 (UTC). Nenhum projeto real, framework, banco, plataforma ou domínio foi conectado ou testado.

Comece pela versão **instalada** no lockfile, versão do runtime, adaptador de deploy, versão do banco, recursos do plano e topologia real. Documentação corrente é referência de comportamento, não evidência de que a aplicação usa aquele comportamento. Use [arquitetura](architecture.md), [perfis](profiles.md), [gate](review-gates.md) e [checklist específico](../checklists/web-release.md).

## 1. Arquitetura de referência: separar exposição, autorização e efeitos

```text
browser
    -> borda pública (TLS, limite de volume/custo, WAF opcional)
         -> ingresso/origem autenticada ou restrita
              -> aplicação (sessão validada + autorização objeto/ação/tenant)
                   -> serviço de domínio (invariantes + campo permitido)
                        -> banco por privilégio mínimo + transação/constraint
                   -> cache, filas e arquivos com namespace + política de acesso
                   -> PSP (credencial exclusiva + destino permitido)
              <- confirmação verificável e conciliação
```

Não usar rede interna, CORS, CAPTCHA, cookie, WAF, middleware de página ou IP isoladamente como decisão de autorização. TLS na borda não significa TLS até a origem. Configuração de cabeçalhos não atesta que outras interfaces e filas protegem a mesma ação.

**Registre uma trilha por operação** (exemplo sintético):

| Operação | Entrada | Identidade e decisão | Efeito | Prova mínima |
|---|---|---|---|---|
| Ler fatura | GET do usuário | sessão atual, organização e papel autorizados | somente campos permitidos | A lê A; B não lê A; sem efeito após revogação |
| Solicitar saque | ação do navegador/API | operador autorizado da empresa, reautenticação e regras de risco | reserva atômica do saldo | limite, repetição e concorrência verificados |
| Confirmar cobrança | evento do PSP | adaptador valida evento conforme contrato, referência, estado e valor | lançamento único e auditável | replay não duplica e resultado indeterminado não vira sucesso |
| Exportar | job autenticado | autorização na criação, execução e download | arquivo temporário privado | revogação impede entrega, expiração funciona |

A matriz serve também para Server Actions, handlers, endpoints REST antigos, trâmites assíncronos e domínios alternativos. Não registre segredos nem dados financeiros reais.

## 2. Next.js: App Router e Pages Router

Fontes oficiais consultadas: [autenticação](https://nextjs.org/docs/app/guides/authentication), [segurança de dados](https://nextjs.org/docs/app/guides/data-security), [cache atual](https://nextjs.org/docs/app/getting-started/caching), [cache sem Cache Components](https://nextjs.org/docs/app/guides/caching-without-cache-components), [Route Handlers](https://nextjs.org/docs/app/getting-started/route-handlers), [variáveis](https://nextjs.org/docs/app/guides/environment-variables) e [autenticação Pages Router](https://nextjs.org/docs/pages/guides/authentication). Documentação corrente (rolling), App/Pages Router conforme aplicável; versão instalada a comprovar.

| Ponto de revisão | Decisão defensiva | Critério observável |
|---|---|---|
| `package.json`/lock e `next.config.*` | Identificar App/Pages coexistentes, versão, adaptador, rewrites e flags de cache. | Matriz de rotas inclui `app/**/route.*`, ações server e `pages/api/**` se presentes, não apenas páginas navegáveis. |
| Proxy/middleware | Pode antecipar redirecionamento ou checks simples; serviço de domínio aplica decisão atual da autorização. | Uma página ocultada ou redirecionada não é evidência de que ações e handlers negam execução. |
| Server Actions / Server Functions | Cada função valida sessão, ação, objeto, organização e parâmetros no servidor; chama DAL/serviço comum. | Testes de aplicação invocam ação legítima e negada com fixtures, efeito persistido conferido; nenhuma alteração ao negar. |
| Route Handlers / API Routes | Mesmo serviço de domínio das ações do cliente; nenhuma rota antiga pode manter regra inferior. | Mesmo cenário de papéis/tenants executado para todas as interfaces permitidas. |
| DAL + DTO | Concentrar autorização perto do acesso; retornar projeção explícita de campos. Server Component não deve passar objeto integral com segredos a Client Component. | Verificar resposta JSON, HTML, dados serializados e payload de navegação do build com canários sintéticos. |
| Cache/rerender | Dashboard autenticado e financeiro: não reutilizar conteúdo personalizado via cache compartilhado, ISR, função cacheada ou prefetch entre identidades. | Dois tenants com conteúdo diferente; troca de sessão, revogação, navegação, refresh e múltiplos processos avaliados em build de teste. |
| Variáveis | Segredos só em módulos de servidor; `NEXT_PUBLIC_*` representa valores exibíveis ao navegador; examinar também `next.config.*`, assets públicos, bundles e logs. | Build sintético com marcador inerte; marcador privado não aparece nos ativos/serializações entregues ao navegador. |

Para cache, não padronize uma flag antiga em todas as versões. Confirme se Cache Components está habilitado, se a configuração é suportada e quais camadas (fetch, dados, render, router, CDN e cache da aplicação) persistem. Para dados sensíveis, a regra deve prevalecer em todas elas. Se o frontend é exportado estaticamente, ele não executa autorização no servidor: o backend continua responsável por toda decisão protegida. Conteúdo privado não entra na geração pública estática.

## 3. Express

Fontes oficiais: [produção segura](https://expressjs.com/advanced/best-practice-security/), [proxy Express 5.x](https://expressjs.com/en/5x/guide/behind-proxies/) e [objeto app](https://expressjs.com/api/application/). Guia Express 5.x quando o projeto usa v5; outras páginas rolling.

- Inventariar `app.use`, instâncias de `Router`, métodos, subapps, middleware e montagens. Conferir ordem real: roteamento e serviço não podem entrar numa rota protegida antes de identidade e decisão de autorização. Proteger administração e métodos mutadores; confirmar exceções públicas intencionais.
- Escolher mecanismo de sessão/identidade estabelecido. Em cookies autenticados, usar proteção CSRF compatível com o frontend, HTTPS, atributos Secure/HttpOnly/SameSite conforme fluxo, revogação e armazenamento compartilhado quando houver réplicas. Definir timeout e exibição de erros apropriados; não retornar pilhas e dados internos.
- Para uploads/webhooks, usar parsers com limites específicos. Se o PSP valida assinatura sobre bytes originais, separar rota e parser conforme documentação do provedor; preservar corpo bruto apenas durante verificação e nunca registrá-lo. Validação de assinatura não substitui checagem de valor, moeda, organização, referência, idempotência e estado.
- CORS deve ser allowlist alinhada a origens legítimas, método e credencial; a autorização de objeto continua no handler/serviço. Limites de abuso consideram conta/organização, ação e custo, além de origem de rede quando confiável.
- `trust proxy`: obter desenho de ingresso e lista de proxies realmente autorizados. Configurar confiança por origem/rede comprovada; preferir allowlist restrita. Proxy deve limpar/substituir valores encaminhados sob seu controle. Não confiar em toda origem ou número de saltos genérico; múltiplos ingressos e topologias diferentes exigem revisão. Host aceito, esquema público e IP para auditoria não são propriedades confiáveis de qualquer cabeçalho fornecido pelo cliente.
- Se TLS termina na borda, documentar como HTTPS e host são reconhecidos. Testes locais devem representar conexão através de proxy autorizado, direta não autorizada, ausência da informação e falha de dependência; comparar redirect, cookie e decisão de aplicação.

**Evidência:** inventário de rotas montadas por método; suite com autorização real de aplicação e identidades sintéticas; resposta ao browser sanitizada; configuração do proxy e teste local. Dependência simulada só prova a reação ao contrato simulado.

## 4. Django

Fontes: documentação **6.0** [checklist de implantação](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/), [segurança](https://docs.djangoproject.com/en/6.0/topics/security/), [settings](https://docs.djangoproject.com/en/6.0/ref/settings/) e [system checks](https://docs.djangoproject.com/en/6.0/ref/checks/). Adaptar para versão instalada e suportada.

- Em settings por ambiente, revisar `DEBUG`, `ALLOWED_HOSTS`, redirecionamento HTTPS, armazenamento de sessão, chaves, cookies e origens CSRF. Nunca habilitar origem global por conveniência. Configure HSTS com compatibilidade e recuperação; não habilite subdomínios/preload sem escopo explícito.
- Revisar `SecurityMiddleware`, sessão, autenticação e CSRF conforme arquitetura. Não remover middleware para "resolver" integração. Views de cookie que alteram estado precisam da proteção aplicável; webhook não herda confiança da sessão do browser e deve validar o contrato próprio do PSP.
- `SECURE_PROXY_SSL_HEADER` somente se ingresso confiável remove/substitui o cabeçalho e informa conexão HTTPS corretamente. Verificar Host por API validada do framework; não consumir header direto como se já estivesse validado. `USE_X_FORWARDED_HOST` depende da arquitetura, não é proteção.
- ORM: filtrar conjunto por organização **antes** de identificar objeto, listar, paginar ou modificar. Verificar também Django Admin, serviços, tarefas, signals e exportações. Filtrar a lista visual não substitui checagens sobre consulta de objeto ou escrita. Campos imutáveis/privilégios não entram em ModelForm/serializador genérico.
- Rodar `python manage.py check --deploy` somente em checkout autorizado, após confirmar settings locais/sintéticos e que importação/inicialização não acessa produção. Comandos desse tipo não substituem integração. Não exibir `diffsettings`, dumps de configuração ou valores de chaves em relatório. 
- Em infraestrutura local autorizada, cobrir cliente de teste real, configuração de cookies/CSRF, tenant A/B, administração, transação/concorrência apropriada, falhas do backend de sessão e servidor de cache. Registro de regressão deve informar se a verificação de CSRF foi efetivamente habilitada no cliente de teste.

## 5. FastAPI / ASGI

Fontes oficiais rolling: [dependências](https://fastapi.tiangolo.com/tutorial/dependencies/), [rotas e APIRouter](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/), [testes](https://fastapi.tiangolo.com/tutorial/testing/) e [overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/). Registrar versão FastAPI, Starlette, Pydantic e servidor ASGI real.

- Aplicar dependências de identidade por router/operação onde apropriado; dependência de identidade não presume acesso ao objeto. Usar serviço comum de autorização com tenant e referência; inventariar routers incluídos, mounts, WebSockets, callbacks e tarefas em segundo plano. Tarefa não retém eternamente uma decisão de autorização.
- Separar modelos de entrada, persistência e saída. Rejeitar campos privilegiados não permitidos, validar limites e quantidades, evitar desserialização arbitrária. `response_model` é controle de exposição de dados, não permissão sobre recursos.
- Não tratar OpenAPI, esconder docs ou uma interface interna como estratégia de proteção. Documentação pode ter visibilidade limitada por política; endpoints continuam exigindo autorização.
- Configurar `--forwarded-allow-ips` somente com endereços autorizados observados na topologia. Configuração de caminho-prefixo (`root_path`) e redirects deve refletir proxy; não concede privilégios. Verificar TLS de ponta a ponta e Host aceitável conforme arquitetura.
- `TestClient` pode exercitar operações sem acesso externo se dependências/configuração forem isoladas. Overrides de identidade são exclusivos do contexto de teste, restaurados na desmontagem; combinar testes de domínio com testes do adapter de identidade para evitar falsa cobertura. Nunca deixá-los ativos em runtime implantado.
- WebSocket exige identidade inicial, autorização por canal/mensagem, escopo, revalidação após mudança de papel, limites e encerramento. Worker valida metadados e consulta o estado atual antes de efetuar ação sensível.

## 6. PostgreSQL: defesa em profundidade para multitenancy e finanças

Fontes PostgreSQL **18**: [row security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html), [CREATE POLICY](https://www.postgresql.org/docs/18/sql-createpolicy.html), [ALTER TABLE](https://www.postgresql.org/docs/18/sql-altertable.html). Conferir versão instalada, permissões, pooling e schema real.

- Autorização da aplicação é obrigatória. Se a topologia permitir, RLS adicional reduz acesso acidental entre organizações. Políticas devem abranger leitura e escrita, contemplar `USING` e `WITH CHECK` conforme comando, com negação sem contexto. Avaliar dono da tabela, associação de papéis, privilégios globais e `BYPASSRLS`; privilégios de migração separados da identidade de execução. `FORCE ROW LEVEL SECURITY` pode sujeitar owner a RLS, mas não neutraliza papéis administrativos de bypass.
- Contexto do tenant vem de sessão/autoridade verificada, não diretamente de corpo ou query. Se usar contexto transacional no banco, isolar por transação e testar reuso de conexões: em um pool, uma requisição sem contexto válido deve falhar, nunca herdar o anterior. Verificar política de funções, views, exportações, relatórios, workers e acessos que usem credenciais distintas.
- Chaves estrangeiras/constraints devem preservar vínculos de organização quando apropriado. Em finanças, unicidade de identificadores de evento/reserva deve corresponder ao escopo de negócio, estado e saldo devem ser alterados em transação e não pode haver efeito externo irreversível dentro de tentativa repetível sem coordenação própria. A autorização de estado atual deve permanecer válida até a efetivação.
- Não aplique DDL em produção. Preparar migration em cópia sintética, plano reversível e recuperação de dados; policies e constraints devem ser verificadas com o papel de aplicação, não administrador do banco.
- Provas: A não acessa nem altera B, criação com tenant incorreto falha, ausência de contexto é negada, conexão reusada não mistura dados. Confirmar papel efetivo, policies e funções aplicáveis, testar invariantes financeiros sob transações concorrentes limitadas.

## 7. MongoDB: escopo explícito e atomicidade

Fontes oficiais MongoDB **8.0**: [transações](https://www.mongodb.com/docs/v8.0/core/transactions/), [índices únicos](https://www.mongodb.com/docs/v8.0/core/index-unique/), [índice composto único](https://www.mongodb.com/docs/v8.0/core/index-unique/create-compound/) e [índices de shard key](https://www.mongodb.com/docs/v8.0/core/sharding-shard-key-indexes/). Conferir edição, topologia, versão do servidor e driver.

- O papel de coleção não é autorização por registro. O código deve construir filtro autorizado com organização do contexto verificado + identificador do objeto, incluindo listagens, agregações, relacionamentos, atualizações em lote, workers e cache. Selecionar explicitamente campos de saída e entrada. Evitar filtros fornecidos integralmente pelo cliente.
- Definir índices de unicidade conforme escopo real. Por exemplo, identificador de evento de uma origem deve ser único na dimensão que distingue o evento; um índice por tenant pode ser errado se o PSP define identificador de evento global. Em sharding, verificar restrições de índice único e chave de partição antes de prometer garantia global.
- Transação multidocumento exige topologia e driver compatíveis; confirmar preocupações de leitura/escrita e garantias do commit. Para alteração de saldo, concorrência e idempotência, usar operação atômica adequada ou transação; mudança externa deve ser reconciliada, não recriada a cada retry.
- Testes sintéticos: filtros de tenant em documento e agregação, alteração e criação concorrente limitadas, uniqueness coerente, falha parcial e resultado desconhecido. Não inferir robustez de banco distribuído a partir do exemplo SQLite do pacote.

## 8. Vercel: ambientes, previews e caches efetivos

Fontes rolling: [ambientes](https://vercel.com/docs/deployments/environments), [variáveis](https://vercel.com/docs/environment-variables), [Config/Secret](https://vercel.com/docs/environment-variables/sensitive-environment-variables), [proteção de deploy](https://vercel.com/docs/deployment-protection), [cache headers](https://vercel.com/docs/caching/cache-control-headers) e [response headers](https://vercel.com/docs/headers/response-headers).

- Inventariar Development, Preview, Production e ambientes próprios, domínios primários/alternativos, integrações, cron, jobs e API. Preview e staging devem usar dados, recursos e credenciais separados; proteger Preview não elimina a necessidade de segregação. A modalidade de staged production descrita no provedor pode ter acesso a variáveis e serviços de produção: não considerá-la ambiente sintético por definição.
- Segredos de cada ambiente: recursos exclusivos e permissões mínimas; se recurso de gestão Secret e separação de valores estiver disponível, avaliar ativação pelo responsável. Tipo secreto no painel não garante ausência no frontend: revisar seleção do ambiente em build/runtime, bundling, persistência e logs. Não exportar ou puxar valores reais para auditoria.
- Verificar proteção de previews/URLs antigas e domínios, permissões de deploy/CI, aprovação de mudanças sensíveis, e webhooks autorizados. Não usar `noindex` como mecanismo de acesso. A proteção de deploy é camada adicional e não substitui controle de papéis de um SaaS.
- Para dados pessoais/financeiros, evitar cache compartilhado e confirmar headers efetivos a cada caminho, incluindo `CDN-Cache-Control` e `Vercel-CDN-Cache-Control` quando usados/configurados; regras da CDN podem ter precedência sobre header genérico. Revisar cache de dados/runtime separadamente, não inferir isolamento só pelo header de cache de borda. Evitar exportar respostas sensíveis como arquivos públicos.
- Nunca alterar rede, domínios, proteção, credenciais, configuração de deploy ou reimplantar sem autorização específica. Verificar no projeto configuração efetiva via fornecimento autorizado e só então determinar lacunas. Testes ativos exclusivamente em Preview/staging isolado expressamente autorizado.

## 9. Cloudflare: origem, borda e cache

Fontes rolling: [Full (strict)](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/full-strict/), [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/explanation/), [cache padrão](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/) e [Origin Cache Control](https://developers.cloudflare.com/cache/concepts/cache-control/).

- Separar TLS cliente–borda de TLS borda–origem. Usar modo/origem com validação compatível de certificado e hostname, verificando também redirecionamento HTTPS. Quando topologia/provedor permitir, restrição de ingresso e autenticação entre borda e origem completam a camada. Authenticated Origin Pulls pode autenticar o serviço Cloudflare; um certificado global compartilhado não demonstra que a requisição veio exatamente da zona da empresa. Avaliar certificado próprio por zona/host quando apropriado e suporte do provedor.
- Não presumir que toda requisição chega via Cloudflare. Documentar ingresso permitido, origem, caminhos alternativos legítimos e integração com hosting gerenciado. Validar o modelo de origem sem pesquisar ou sondar terceiros. Se origem pública é imposta pelo provedor, identificar risco residual e controles compensatórios; autorização de aplicação continua imprescindível.
- Cabeçalhos de IP/HTTPS são confiáveis apenas no salto de ingresso controlado. Configuração que aceita cabeçalhos de qualquer origem não serve como prova de identidade e pode produzir auditoria, redirecionamentos e limites incoerentes.
- WAF e controles de abuso são complementares; dimensionar por operação e legitimidade; uma regra de limite não demonstra autorização. Configuração de segurança deve incluir modo de manutenção/rollback, risco de bloqueio legítimo, logs redigidos e monitoramento.
- Regra de cache ampla pode sobrescrever cabeçalhos de origem. Autenticados, cartões, saldo, extratos, dados pessoais, arquivos privados e operações sensíveis devem ter cache compartilhado inelegível. Confirmar resultado efetivo das regras; checar worker/cache API que possa criar cópias independentemente do origin. Não propagar cookies/tokens em chaves de cache, logs ou URL. Usar cache público apenas para representação pública idêntica.

## 10. Testar cache por camadas, não só header HTTP

| Camada | Política recomendada para dados restritos | Evidência |
|---|---|---|
| Navegador | não armazenar conteúdo altamente sensível; invalidar estado de cliente ao revogar/sair | fluxo sintético de logout, navegação, atualização e troca de conta; não alegar que cabeçalho apaga automaticamente cópias anteriores |
| Borda/CDN | inelegível para cache compartilhado | política efetiva e cabeçalhos em staging autorizado, duas sessões, cache frio/quente, erros/redirecionamentos |
| Render/framework | dados renderizados personalizados nunca entram em artefato público compartilhado | build isolado, HTML/serialização de duas contas; validar cache de aplicação e navegação |
| Cache de dados | padrão: sem cache compartilhado para autorização e dados de alto impacto; se necessário, namespace ambiente + organização + recurso + variante autorizada, TTL e invalidação | autorização atual antes de devolver dados; mudança de papel e tenant, colisões de identificador, indisponibilidade do cache |
| Filas/artefatos | referências com tenant, dono, acesso e prazo; validar no acesso e efeito | troca de permissão após agendamento, expiração de objeto, ausência de dados parciais indevidos |

Não tratar `Vary`, nome de cookie ou uma chave de tenant isolada como prova de autorização; um cache pode devolver o conteúdo correto a quem não pode vê-lo. Para respostas estritamente públicas, o adapter de servidor pode usar classificação explícita e metadados verificados. Veja [exemplo offline](../examples/web-policy.mjs): apenas meta-decisão de header HTTP, nega cache compartilhado quando campos estão incompletos, não confirma identidade, payload, eficácia de CDN, remoção de cache legado nem nenhum dos frameworks deste guia. Reclassificar uma rota de pública para privada também requer invalidar cópias antigas conforme plano autorizado.

### Verificação executável deste exemplo, sem rede

```sh
node --test tests/web-policy.test.mjs
```

Implementado com biblioteca padrão `node:test` e sem instalar dependências. Cobre estados válidos e desconhecidos, métodos, status HTTP, todos os 128 estados dos sete indicadores booleanos, ausência de metadata e proteção contra mutação do retorno. Metadados são definidos pelo código servidor confiável; não derivar classificação nem as propriedades que indicam ausência de dados privados de entrada do browser. O único header construído é genérico; deve ser integrado ao provedor sem conflitantes. Os testes unitários não demonstram comportamento de proxies, browser, infraestrutura implantada ou de projeto real.

Para praticar a defesa em profundidade da consulta sem depender de banco externo, veja o [laboratório SQLite de parâmetros, isolamento e projeção](tenant-repository-lab.md). Seus resultados não validam RLS ou topologia de produção.

Perfil demonstrativo V3: [proteção de sessão e decisão CSRF do framework](browser-session-policy-lab.md); não substituir middleware real.
