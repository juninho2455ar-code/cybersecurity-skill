# Revisão web por framework e implantação

Aplicar apenas controles pertinentes a [stacks web](../references/web-stacks.md); alinhar com [regras da aplicação](../policies/application.md), [release](release.md) e [gate](../references/review-gates.md). Usar os códigos WEB-* como subcontroles internos, não identificadores oficiais ASVS. Registrar em [matriz de cobertura](../templates/coverage.csv): regra, ponto de aplicação real, teste, ambiente/versão, evidência sanitizada, dono, status e exceção. Configuração desejada != configuração observada.

| ID | Controle e ação de verificação | Critério de conclusão | Dono sugerido |
|---|---|---|---|
| WEB-01 | Inventariar versões instaladas de runtime, frameworks, drivers/bancos, topologia e proxies | Mapa por lockfile/configuração; desconhecidos pendentes | arquiteto |
| WEB-02 | Extrair rotas e interfaces legítimas (handlers, ações de servidor, endpoints antigos, jobs, WebSockets) | Cada operação crítica tem identidade, ação, objeto e tenant; todas as interfaces mapeadas | backend |
| WEB-03 | Identidade validada por mecanismo estabelecido; autorização na camada de serviço e na resposta/efeito | Duas organizações e papéis sintéticos; acesso certo permitido e indevido negado, sem mutação | identidade/backend |
| WEB-04 | Next App/Pages: DAL comum, Server Action, Route Handler, API Route | Decisão igual em todas as interfaces aplicáveis, não apenas middleware de página | frontend/backend |
| WEB-05 | Next: DTO/projeção e separação server/client | Marcador fictício privado ausente de HTML/JSON/bundle/serialização | frontend/backend |
| WEB-06 | Next: configuração de cache e modo de render compatíveis com versão | Build isolado não pré-renderiza dados privados; duas identidades, navegação e logout válidos | frontend |
| WEB-07 | Express: montagem de rotas, ordem de middleware, limites de parser, cookies/CSRF aplicáveis | Regra executada antes de cada operação protegida; falha de validação sem efeito | backend |
| WEB-08 | Express/FastAPI/Django: confiança de proxy por topologia e headers controlados | Origem confiável aceita apenas metadata definida; origem não confiável ou ausente não produz decisão permissiva | infra/backend |
| WEB-09 | Django: settings de implantação e proteção de sessão/CSRF/Host | Check deploy em ambiente isolado e testes de integração; nenhuma configuração real exposta | backend/infra |
| WEB-10 | Django: ORM por tenant, administração, formulários, tarefas | Listagem, objeto, escrita e exportação obedecem mesma regra; campos privilegiados vedados | backend |
| WEB-11 | FastAPI: dependências reais e autorização contextual | Router/handler/worker aplicável identificado; overrides de testes restaurados e ausentes em runtime | backend |
| WEB-12 | FastAPI: modelos de entrada/saída e limites | Campos desconhecidos/privilegiados conforme política são recusados, saída não expõe extras | backend |
| WEB-13 | Interface de socket/stream e tarefas assíncronas | Teste de tenant, revogação posterior e encerramento/negação | backend |
| WEB-14 | PostgreSQL: privilégios/RLS, owner/migração separados, acesso por papel real | Dois tenants, INSERT/UPDATE, exportação e conexão reusada não misturam contexto; ausência de contexto negada | dados/backend |
| WEB-15 | MongoDB: filtros de tenant e campos, unicidade/índices, topologia | Agregação/lista/objeto/lote obedecem escopo e índice define unicidade pretendida | dados/backend |
| WEB-16 | Banco/PSP: atomicidade, estados, eventos idempotentes, retries limitados | Dois processos/threads em laboratório autorizado; sem duplo efeito; timeout desconhecido não vira sucesso | financeiro/dados |
| WEB-17 | Vercel: isolamento Preview/Development/staging/Production de recursos e segredos | Referências sanitizadas demonstram ambientes separados, sem puxar segredos reais; staged production não é testado | infra |
| WEB-18 | Vercel: exposição de deploy, proteção de URLs e funções/cron | Configuração observada e revisão de domínios e destinos; acesso app permanece obrigatório | infra/backend |
| WEB-19 | Cloudflare: TLS até origem, ingresso e identidade de borda | Mapa, configuração autorizada e evidência local/staging; sem escanear origem real | infra |
| WEB-20 | Cloudflare/Vercel: cache de borda e cabeçalhos efetivos | Rotas sensíveis não são elegíveis ao cache compartilhado; duas identidades e respostas frias/quentes isoladas | infra/backend |
| WEB-21 | Caches de app/render/browser | autorização atual antes de devolver dados; mudança de papel, sessão e tenant; não reusar versão anterior indevidamente | backend/frontend |
| WEB-22 | Erro e respostas com cookie | Cache privado/não armazenável quando necessário; sem stack, token, PII ou confirmação falsa | backend |
| WEB-23 | Build e artefato | Canário fictício não aparece em ativo público; revisão sanitizada de source maps, logs e assets | CI |
| WEB-24 | Mudança de classificação público→privado, migração e rollback | Plano de invalidação/recuperação e validação de cópia; sem modificação de produção sem autorização | infra/arquiteto |
| WEB-25 | Escopo de teste e evidência independente | Revisão na versão atual, dados sintéticos e autorização registrada; não anexar dados reais, não atestar configurações não acessadas | revisor |

## Matriz mínima de cenários para pagamentos web

- Cliente autorizado A recebe seu recurso. Cliente B e papel sem acesso não recebem dados/efeitos de A.
- Sessão expirada ou revogada não autoriza leitura sensível nem conclusão de operação. Job criado antes da revogação é reavaliado antes do efeito.
- Aplicação perde o cache/serviço de identidade: decisão de alto impacto não passa em modo permissivo.
- Duas solicitações legítimas concorrentes ao mesmo recurso preservam saldo, estado, vinculações e trilha.
- Evento PSP duplicado, tardio, rejeitado ou de resultado desconhecido não produz lançamento duplicado nem sucesso inventado.
- Conteúdo público puro permite cache limitado; dashboard autenticado, erro, redirect, cookie e metadados desconhecidos não são classificados como públicos. Teste de header do pacote é apenas unidade; validar a infraestrutura real exige escopo específico.

## Registro de execução

Para cada teste: ambiente e autorização, commit/digest/versão, conta e dados sintéticos, caso de teste, resultado esperado, observado, evidência (sem segredo), limite, dono e revisor. Portagem para outra stack deve atualizar essa matriz; sem projeto, todos os WEB-01..25 são procedimentos a executar posteriormente, não achados nem aprovação de sistema.
