# Laboratório de fronteira web: organização, papel, ação e resposta

**Linguagem:** Node.js ≥22, apenas biblioteca padrão. **Artefatos:** [web-handler.mjs](../examples/web-handler.mjs), [web-handler.test.mjs](../tests/web-handler.test.mjs) e [política de cache](../examples/web-policy.mjs).

Este laboratório implementa decisões defensivas de uma fronteira lógica: o pedido e a resposta são objetos locais, não tráfego HTTP. Não abre porta, não faz requisições, não instala dependências, não usa cookies/tokens reais, não consulta banco ou terceiros. Todos os identificadores e dados dos testes são fictícios; o domínio reservado `example.test` é apenas uma string. Não se destina a uso direto em produção.

## Regras concretas

| Rota lógica | Método | Ação | Papéis permitidos |
|---|---|---|---|
| /api/organizations/{tenant}/profile | GET | profile.read | viewer, manager, owner |
| /api/organizations/{tenant}/profile | PATCH | profile.update | manager, owner |
| /api/organizations/{tenant}/summary | GET | summary.read | auditor, owner |

A tabela de ações é fechada. Tudo que não estiver previsto é negado. O segmento de organização escolhe o recurso solicitado, não concede acesso. O contexto atual retornado pelo adapter de sessão deve estabelecer identidade ativa, mecanismo cookie, vínculo inequívoco e papel reconhecido; claims adicionais do pedido não promovem papel ou trocam tenant. Todas as respostas são privadas e não armazenáveis em cache compartilhado, segundo a política de cache do pacote. Erros têm códigos genéricos e não incluem exceções ou dados internos.

O serviço de leitura precisa aplicar o vínculo de organização na própria consulta. O handler verifica se o resultado pertence ao contexto correto, projeta campos explícitos e revalida a sessão antes de classificar ou expor o resultado, pois uma dependência assíncrona pode ter aguardado. A escrita valida origem e schema, e o adaptador de domínio deve realizar uma última verificação de autorização no ponto de efeito junto à escrita, sob a garantia transacional/atômica adequada à arquitetura.

## Fronteiras confiáveis e contratos

| Componente | Contrato do laboratório | Adaptação obrigatória ao produto |
|---|---|---|
| Adapter de HTTP | entrega objeto parseado com método, pathname, origem e referência de sessão | framework determina rota, normalização, no máximo uma origem válida, tamanhos antes do parse, Content-Type e tratamento de JSON; configurar proxy confiável, HTTPS e limites |
| Identidade `resolveSession` | referência inerte mapeada para contexto validado e atual | sessão real opaca ou mecanismo suportado, revogação e armazenamento apropriado; autenticação forte em ações críticas, MFA quando apropriado |
| Autorização | papéis fechados e pertença ao tenant | políticas reais por operação, estado, posse de objeto e organização; não tratar owner do tenant como admin global |
| Leitura | fixture retorna por tenant; handler verifica tenant e projeta campos | consulta autorizada e proteção de execução; reavaliar mudanças de identidade conforme risco, trabalhar com cache isolado |
| Mutação | fixture síncrona verifica a permissão novamente e grava sem espera entre decisão e efeito | revalidação atual no ponto de commit via transação, lock ou mecanismo consistente, conforme domínio; log de auditoria e tratamento do resultado desconhecido |
| Origem | igualdade exata com origem HTTPS definida pelo servidor | proteção CSRF oficial e apropriada ao framework/arquitetura, cookies, SameSite, CORS e origem; este check de origem é apenas complemento, não solução universal ou token CSRF |
| Resposta | DTO explícito e header privado `no-store` | integrar ao runtime e validar headers e cache efetivos de browser, CDN, framework e cache de dados |

Não logar cookie, referência de sessão, corpo inteiro ou exceção. O exemplo não implementa logs persistentes, verificação de assinatura, MFA, autenticação real, autorização externa, proteção de rede, parser HTTP ou integração de cache.

## Cenários de falha e retorno

- Sessão ausente, inválida, desconhecida ou revogada: 401 antes de leitura/escrita.
- Identidade válida mas papel/tenant/ação sem permissão: 403, sem efeitos.
- Método ou rota incompatíveis: 405/404.
- Campos inválidos, não previstos ou privilegiados: 400 antes de modificar. Nome validado e normalizado; imagem, HTML, contatos e outros tipos de dado exigem política própria.
- Dependência de identidade/leitura falha, ou retorna dados incompatíveis: 503 sanitizado.
- Revogação durante leitura bloqueia exposição antes da resposta. Revogação antes de escrita é reavaliada no adapter de escrita; no mock local, não há espera entre última verificação e efeito.
- Falha sintética antes do commit: nenhuma mutação confirmada. Falha depois do commit: o exemplo demonstra por que o handler **não** pode garantir ausência de efeito real apenas porque recebeu erro. Responde 503 com resultado indeterminado, não repete escrita automaticamente. Para operações financeiras, usar idempotência persistente, coordenação e reconciliação, conforme [política de pagamentos](../policies/payments.md).

O mecanismo síncrono da fixture não garante atomicidade entre serviços, réplicas, caches ou banco real. Revogação pode ocorrer após a última verificação e antes da entrega do pacote de rede; especificar modelo de consistência e controle temporal no produto. Nunca substituir teste real de integração por mock.

## Como executar (sem rede)

A partir da pasta da skill:

```sh
node --test tests/web-handler.test.mjs
```

Resultado observado na construção em 2026-12-24 (UTC), Node v24.24.0 no ambiente local: 19 testes aprovados, zero falhas. Incluem dois tenants, papéis distintos, claims adicionais ignorados, sessão revogada, origem ausente/diferente, métodos desconhecidos, schema, falha de dependência, retorno de tenant incorreto, revogação durante leitura, revalidação na escrita, resultado indeterminado após commit e ausência de cache compartilhado/erro interno nas respostas.

Ao integrar a outro framework, acrescentar regressões para cookie e autenticação reais com contas sintéticas, autorização no objeto e organização, duas interfaces para mesma ação, parser/limites, CSRF do framework, cache real, estados de transação e recuperação. Referências oficiais de cada stack em [web-stacks.md](web-stacks.md), critérios em [web-release.md](../checklists/web-release.md) e [gate](review-gates.md). Nenhuma dessas integrações externas foi verificada neste laboratório.
