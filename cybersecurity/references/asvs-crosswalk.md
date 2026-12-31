# Crosswalk seletivo — OWASP ASVS 5.0.0 e cybersecurity

**Versão da fonte:** OWASP Application Security Verification Standard 5.0.0, publicação estável de maio de 2025. Consulta em 24/12/2026 (UTC). Fonte primária: [release v5.0.0_release](https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release), [JSON oficial fixado no commit](https://github.com/OWASP/ASVS/blob/5cf9b032440be53ce345ab3c130fda46ba1ce7a2/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.json). O tag foi resolvido em `5cf9b032440be53ce345ab3c130fda46ba1ce7a2`; o conteúdo lido por tag e por SHA coincidiu (blob Git `16a314527781b79f2e499ac8f1e33eaf76234d22`). Os níveis e IDs abaixo foram conferidos no arquivo oficial, não inferidos de ASVS 4.x ou de versões em desenvolvimento.

O texto em português é uma síntese de finalidade e não uma tradução normativa. Utilize o requisito integral da fonte oficial para avaliar conformidade. **Todos os vínculos abaixo são parciais enquanto não forem examinados na arquitetura real.** A coluna de nível mostra o menor nível indicado **pela OWASP** para aquele item, não uma gravidade, nem nível obtido por esta skill. Por exemplo, L3 exige também os itens pertinentes de L1 e L2; a seleção aqui não contém todos os requisitos de nenhum nível.

Como aplicar:

1. Determine o nível pretendido, contexto de aplicação, requisitos legais/contratuais e escopo autorizado. Não classifique um controle como inaplicável só por faltar evidência.
2. Consulte o texto integral do ID estável; localize os controles internos no [catálogo do cybersecurity](control-catalog.csv). Os vínculos são referências de revisão, não equivalências integrais.
3. Registre condição observada, evidência de código/configuração, teste sintético permitido, resultado, lacuna, risco residual e revisor independente. Exemplos do pacote não demonstram implementação na aplicação-alvo.
4. Adicione os requisitos pertinentes que não aparecem nesta seleção, inclusive os específicos de autenticação, web frontend, tokens, OAuth/OIDC, criptografia, transporte e WebRTC quando aplicáveis. Não anuncie certificação ASVS com base nesta tabela.

## Validação, codificação, API e regras de negócio

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-1.1.1 | 2 | Canonicalização esperada antes da validação | AP-03, AP-07 | Ordem do parser, normalizador e schema por fronteira; impedir transformação posterior que mude a decisão. |
| v5.0.0-1.2.1 | 1 | Codificação contextual de respostas | AP-06 | Templates/serializadores por contexto; verificar resposta renderizada, não a entrada sozinha. |
| v5.0.0-1.2.4 | 1 | Separar valores de estrutura de consultas | AP-04 | Revisar consultas, ORM/NoSQL, operações legadas e código de banco; parâmetros em uma rota não demonstram as demais. |
| v5.0.0-1.2.5 | 1 | Restringir interpretação de comandos do SO | AP-05, INF-04 | Contrato de ações e argumentos, biblioteca usada, identidade de processo e testes permitidos de entradas fora do contrato. |
| v5.0.0-2.1.1 | 1 | Documentar estrutura esperada dos dados | AP-01, AP-03 | Schemas e inventário juntos; confirmar campos implícitos e rotas alternativas. |
| v5.0.0-2.1.3 | 2 | Registrar limites de negócio por pessoa e globais | AP-10, FIN-12 | Limites aprovados, custo por operação, janela, orçamento compartilhado e critérios de exceção. |
| v5.0.0-2.2.1 | 1 | Validar valores por formato e regra contextual | AP-03, AP-07, FIN-01 | Para L1, mapear entradas decisórias; para níveis superiores, cobrir todas as entradas pertinentes. |
| v5.0.0-2.2.2 | 1 | Decisão de validação na camada confiável | AP-03, AP-02 | Demonstrar que o efeito não ocorre após entrada inválida, mesmo sem passar pela interface web. |
| v5.0.0-2.2.3 | 2 | Coerência entre os campos recebidos | AP-03, FIN-01, FIN-02 | Regras conjuntas explícitas; exemplo de valor/moeda ou contexto/destinatário incompatível, somente com fixture. |
| v5.0.0-2.3.1 | 1 | Preservar sequência e titular do fluxo | AP-11, FIN-07, AUTHZ-02 | Máquina de estados por usuário e objeto; negar transições ausentes e etapas de outra pessoa sem efeito. |
| v5.0.0-2.3.2 | 2 | Fazer valer limites declarados de negócio | AP-10, FIN-12 | Prova do limite na operação real e contabilização compartilhada, não apenas contador em memória. |
| v5.0.0-2.3.3 | 2 | Operação integralmente concluída ou revertida | FIN-05, FIN-06, RES-01 | Fronteira transacional, rollback local e tratamento explícito de efeito externo não transacional. Uma saga requer avaliação. |
| v5.0.0-2.3.4 | 2 | Evitar alocação duplicada de recurso escasso | FIN-06, AUTHZ-08 | Restrição/controle concorrente na tecnologia real, com teste sintético simultâneo da reserva. |
| v5.0.0-2.3.5 | 3 | Aprovação por pessoas distintas em fluxos valiosos | FIN-12, IAM-03, AUTHZ-09 | Alçada formal, independência dos aprovadores, decisão vinculada a valor/destino/estado e autorização final. |
| v5.0.0-2.4.1 | 2 | Controle de abuso considerando custo e volume | AP-10, IAM-02, RES-08 | Política de consumo distribuída por operação/conta/global; efeitos e limites comprovados em simulação sem carga ofensiva. |
| v5.0.0-4.1.3 | 2 | Confiança em cabeçalhos definidos por intermediários | AP-13, WEB-08 | Topologia e política efetiva de remoção/substituição na borda; aplicação usa apenas campos confiáveis. |
| v5.0.0-4.3.1 | 2 | Orçamento de consultas GraphQL | AP-10 | Se houver GraphQL, provar profundidade, custo, volume ou allowlist efetivos no parser/resolver; não extrapolar do REST. |
| v5.0.0-4.4.4 | 2 | Vínculo de token dedicado WebSocket à sessão HTTPS autenticada | AUTHZ-06, IAM-05, WEB-13 | Se houver token dedicado, verificar sua emissão ou validação na transição do canal; revogação/canal têm requisitos adicionais. |
| v5.0.0-15.3.3 | 2 | Permitir escrita só de propriedades destinadas à ação | AP-03, AUTHZ-03 | Revisar schemas de criação/atualização e mapeamento ORM; campo sensível só alterável no fluxo específico. |
| v5.0.0-15.4.2 | 3 | Acoplar atomicamente verificação e operação dependente | AUTHZ-08, FIN-06, RES-05 | Identificar campos mutáveis ou recurso concorrente; comprovar condição protegida na decisão e mutação, inclusive fora do processo. |

## Autenticação, sessão e autorização

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-6.3.1 | 1 | Defesa documentada contra abuso de autenticação | IAM-02, AP-10 | Política de tentativas por conta e contexto; validar decisões e respostas controladas sem tráfego abusivo. |
| v5.0.0-6.3.3 | 2 | Autenticação multifator ou combinação de mecanismos de fator único conforme requisito | IAM-03, IAM-08 | Política local menciona administradores/alto risco; ASVS L2 alcança acesso à aplicação. Verificar alcance, justificativas e, no L3, requisito adicional de fator por hardware resistente a phishing. |
| v5.0.0-6.4.3 | 2 | Recuperação sem degradar MFA habilitado | IAM-04, IAM-09 | Fluxos reais do IdP, suporte, provas requeridas e sessão após reset; fixtures de MFA não demonstram fator real. |
| v5.0.0-6.4.4 | 2 | Garantia de identidade ao recuperar fator perdido | IAM-04, IAM-09 | Comparar a prova de identidade usada na inscrição com a recuperação; verificar procedimentos e papéis de suporte. |
| v5.0.0-6.5.1 | 2 | Consumo único de provas temporárias de autenticação | IAM-04 | TOTP, código fora de banda e lookup secret, se usados: teste de consumo concorrente por mecanismo real. |
| v5.0.0-7.2.1 | 1 | Validação de token em backend confiável | IAM-05, AP-02 | Revisar verificador e middleware de cada entrada, inclusive worker/API antiga; observar efeitos de negação. |
| v5.0.0-7.2.3 | 1 | Entropia mínima de referência de sessão | IAM-05 | Confirmar geração única com fonte criptográfica e pelo menos 128 bits de entropia em sessão de referência; não medir por comprimento aparente. |
| v5.0.0-7.2.4 | 1 | Rotação de sessão após autenticação e reautenticação | IAM-05, IAM-07 | Provar que novo token é emitido e anterior deixa de autorizar no armazenamento distribuído real. |
| v5.0.0-7.3.1 | 2 | Limite de inatividade por risco | IAM-07 | Relógio de teste, política documentada, renovação legítima e reautenticação pelo backend. |
| v5.0.0-7.3.2 | 2 | Duração máxima da sessão por risco | IAM-07 | Confirmar prazo absoluto inclusive após atividade contínua e políticas do IdP. |
| v5.0.0-7.4.1 | 1 | Encerramento de sessão com revogação eficaz | IAM-07, AUTHZ-06 | Testar estado de sessão após logout/expiração, canais e caches; refresh revogado não prova revogação de acesso ainda válido. |
| v5.0.0-7.4.2 | 1 | Encerrar sessões de conta desativada ou excluída | IAM-07 | Exercitar todas as sessões em stores/serviços, incluindo propagação; documentar atraso e controles residuais. |
| v5.0.0-7.5.1 | 2 | Reautenticação antes de alterar contato/fatores sensíveis | IAM-03, IAM-04 | Prova completa de reautenticação para todas as vias pertinentes e vínculo à mudança; não apenas sessão presente. |
| v5.0.0-3.3.1 | 1 | Cookies com Secure e prefixo de proteção | IAM-06 | ASVS exige `Secure` e prefixo `__Host-` ou `__Secure-`; política local não obriga o segundo como fallback. Conferir a saída HTTP real. |
| v5.0.0-3.3.4 | 2 | Cookies não destinados a JS protegidos e entregues apenas pelo cabeçalho adequado | IAM-06 | Testar HttpOnly e ausência de cópia do valor em JSON, página, script ou outro canal ao navegador. |
| v5.0.0-9.1.1 | 1 | Validar integridade criptográfica de token autocontido | IAM-05, IAM-08 | Prova com biblioteca mantida, algoritmos/chaves reais de sandbox, não fixture que presume identidade. |
| v5.0.0-9.2.3 | 2 | Aceitar tokens somente para a audiência correta | IAM-05, IAM-08 | Verificar configuração e comportamento dos serviços em relação à audiência; não confiar apenas no emissor. |
| v5.0.0-8.1.1 | 1 | Política de autorização documentada por ação e recurso | AUTHZ-01, AUTHZ-02 | Matriz de papéis/ação/recurso preenchida no sistema real, incluindo admin, workers e versões legadas. |
| v5.0.0-8.1.2 | 2 | Documentar acesso de leitura/escrita a atributos | AUTHZ-03 | Política campo por campo e condições de estado do objeto; ausência do campo visível não prova negação de escrita. |
| v5.0.0-8.2.1 | 1 | Função exige permissão explícita | AUTHZ-01, AUTHZ-09 | Teste de função por identidade/papel/ponto de entrada no serviço, sem dependência de interface. |
| v5.0.0-8.2.2 | 1 | Acesso a dado específico exige permissão sobre o objeto | AUTHZ-02, AUTHZ-04 | Testes isolados por organização, propriedade e objeto declarado; conferir efeitos em consultas/exports/lotes. |
| v5.0.0-8.2.3 | 2 | Restringir leitura e escrita por propriedade | AUTHZ-03, AP-06 | Revisar projeções, serializers e persistência; testar seleção/alteração por papel e contexto apropriado. |
| v5.0.0-8.3.1 | 1 | Autorizar em camada sob controle do servidor | AP-02, AUTHZ-01 | Demonstrar decisão confiável por método/ação antes do efeito; toda via alternativa deve aplicar as regras. |
| v5.0.0-8.3.2 | 3 | Propagação imediata de mudanças que afetam autorização | IAM-07, AUTHZ-08, RES-05 | Medir consistência real; se não for imediata, ASVS especifica alerta e reversão de ação indevida, que não remedia vazamento de leitura. |
| v5.0.0-8.3.3 | 3 | Manter autoridade do sujeito original através de intermediários | AUTHZ-05, AP-09, IAM-08 | Cadeia de delegação entre A/B/worker, verificar escopo do originador; credencial de máquina por si não autoriza dado. |
| v5.0.0-8.4.1 | 2 | Isolamento entre tenants | AUTHZ-02, AUTHZ-04, AUTHZ-06, AUTHZ-07 | Provar segregação em cache, fila, exportação, banco e interfaces de cada organização; não basta filtro isolado no exemplo. |
| v5.0.0-8.4.2 | 3 | Múltiplas camadas contextuais de proteção administrativa | AUTHZ-09, IAM-03, INF-03 | Falta avaliar identidade contínua, postura de dispositivo e risco contextual. Rede restrita/MFA isolados não satisfazem o requisito integral. |

## Tratamento de arquivos

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-5.2.1 | 1 | Tamanho compatível com capacidade de processamento | ARQ-03, AP-10 | Convênio de tamanho na borda, parser e storage; verificar limites com amostras pequenas sem exaustão real. |
| v5.0.0-5.2.2 | 1 | Validar formato declarado e conteúdo real | ARQ-02 | Conferir extensão/estrutura com parser apropriado; para L2+, todas as admissões pertinentes, inclusive membros de arquivos compactados. |
| v5.0.0-5.2.3 | 2 | Limites pré-extração de tamanho expandido e quantidade | ARQ-03, ARQ-05 | Examinar decisão pré-extração e imposição durante processamento; não confiar só no cabeçalho do ZIP. |
| v5.0.0-5.2.4 | 3 | Quotas por usuário de volume e contagem de arquivos | ARQ-03 | Quota persistente e concorrente, contabilização de itens temporários e descarte; fixture isolada não prova quota distribuída. |
| v5.0.0-5.2.5 | 3 | Links em compactados apenas sob política explícita | ARQ-05 | Formato suportado e rejeição efetiva de symlinks, ou allowlist estrita se houver requisito legítimo. |
| v5.0.0-5.3.1 | 1 | Arquivos de origem não confiável não são executados ao serem servidos | ARQ-04, ARQ-07, INF-04 | Verificar servidor real, diretório/host de armazenamento, handlers e resposta de arquivo permitido. |
| v5.0.0-5.3.2 | 1 | Caminho de arquivo derivado de dados confiáveis | ARQ-04, ARQ-05 | Revisar todos os pontos de abertura, leitura e gravação; teste de propriedade em diretório temporário. |
| v5.0.0-5.4.3 | 2 | Verificação antimalware de arquivos não confiáveis | ARQ-06, ARQ-09 | ASVS requer scan antivírus; lab não instala scanner e política local é condicional. Confirmar ferramenta e comportamento de quarentena. |

## Configuração, segredos e proteção de dados

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-13.1.1 | 2 | Inventariar comunicações necessárias, inclusive destinos de entrada do usuário | AP-14, INF-02 | Mapa de destinos por serviço/identidade; comparar arquitetura com configuração efetiva e integrações opcionais. |
| v5.0.0-13.1.3 | 3 | Documentar gestão de recursos e falhas externas | AP-15, INF-14, RES-03 | Timeouts/conexões/liberação/retries definidos por dependência, com regras específicas para chamada síncrona; observar simulação controlada. |
| v5.0.0-13.2.1 | 2 | Autenticar comunicações internas com identidade apropriada | AP-09, IAM-08, SEC-02 | Inventário de identidades de serviço, credenciais não estáticas conforme requisito, escopo, expiração e evidência de backend real. |
| v5.0.0-13.2.2 | 2 | Privilégio mínimo em comunicações internas | AP-09, INF-04, SEC-02 | Matriz IAM efetiva e testes com identidade de serviço sintética, incluindo middleware e banco. |
| v5.0.0-13.2.4 | 2 | Restringir destinos externos por allowlist | AP-14, INF-02, INF-11 | Verificar listas efetivas por camada e correspondência com integrações permitidas, sem tráfego de teste externo. |
| v5.0.0-13.3.1 | 2 | Gerenciar segredos de backend por solução protegida | SEC-01, SEC-03 | Demonstrar ciclo de vida e ausência em repositório/artefato; em L3 ASVS requer hardware de apoio (ex.: HSM), não afirmado pela política geral. |
| v5.0.0-13.3.2 | 2 | Acesso mínimo a ativos de segredo | SEC-02, SEC-03 | Rever acessos efetivos, funções delegadas e separação; testar com referências sintéticas sem revelar valores. |
| v5.0.0-13.3.4 | 3 | Expiração e rotação conforme documentação | SEC-04, SEC-07 | Política por segredo, consumidores, exercício seguro e confirmação de revogação; não usar senha humana como chave de máquina. |
| v5.0.0-13.4.1 | 1 | Metadados de controle de versão não disponíveis a aplicação/exterior | SEC-01, SUP-10 | Revisar artefato final e acesso de processo; ausência de listagem pública não basta se o app puder ler os metadados. |
| v5.0.0-13.4.2 | 2 | Desabilitar debug nos componentes de produção | AP-08, INF-01, WEB-09 | Configuração efetiva para cada componente, framework e perfil de deploy; política interna aborda erro/leakage, não prova modo desativado. |
| v5.0.0-13.4.5 | 2 | Restringir documentação interna e endpoints de monitor | INF-02, AP-01, AUTHZ-01 | Inventário de endpoints e decisão explícita de exposição, permissões e rede efetiva. |
| v5.0.0-14.1.1 | 2 | Identificar e classificar dados sensíveis, inclusive apenas codificados | SEC-06, FIN-14 | Inventário por classe, finalidade/regime aplicável e fluxos reais; base64/token legível não fornece confidencialidade. |
| v5.0.0-14.2.1 | 1 | Não transportar dado sensível em URL/query | IAM-05, SEC-01, OBS-03 | Rever URLs de recuperação, callback, sessão e API; regras de redaction de logs não tornam transporte em URL adequado. |
| v5.0.0-14.2.2 | 2 | Evitar persistência de dado sensível em cache ou limpar com segurança | AUTHZ-06, WEB-20, WEB-21 | Política de proxy, CDN e cache de aplicação por classe, prova de isolamento e descarte/TTL. |
| v5.0.0-14.2.4 | 2 | Implementar requisitos de proteção por classe de dado | SEC-05, SEC-06, SEC-07, OBS-04 | Exigir política por classe e evidência por fluxo (criptografia, retenção, integridade, acesso e privacidade), não apenas um controle. |
| v5.0.0-14.2.6 | 3 | Projeção mínima de campos sensíveis e máscara quando necessário | SEC-06, AP-06, AUTHZ-03 | Conferir respostas e UI de cada papel; se o valor inteiro for necessário, manter a máscara até visualização específica autorizada. |
| v5.0.0-14.2.7 | 3 | Descarte de dados conforme classificação e retenção | SEC-06, ARQ-08, INF-09 | Política, execução e recuperação sem reexpor exclusões/hold. Lab de restore só demonstra retenção lógica sintética. |

## Cadeia de entrega, arquitetura, logs e erros

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-15.1.1 | 1 | Prazos de atualização/remediação por risco documentados | SUP-03, INF-05, SUP-12 | Definir prazo por categoria de dependência, data, dono, avisos e exceções válidas. |
| v5.0.0-15.1.2 | 2 | Inventário de bibliotecas e fontes de fornecimento | SUP-01, SUP-02, SUP-03 | Associar inventário ao artefato, verificar registries esperados e estado de manutenção em cada ecossistema. |
| v5.0.0-15.2.1 | 1 | Componentes dentro do prazo de atualização/remediação | SUP-03, INF-05 | Comparar versão realmente usada, data, política e alertas aplicáveis; scanner sem base atual não verifica o requisito. |
| v5.0.0-15.2.2 | 2 | Proteção de disponibilidade para funções custosas | AP-10, INF-07, RES-08 | Orçamento e limite efetivos por função, degradação prevista e teste sintético sem provocar indisponibilidade. |
| v5.0.0-15.2.3 | 2 | Produção contém somente funcionalidade necessária | AP-01, INF-01, SUP-10, WEB-23 | Inventário de build/release, confirmar exclusão de debug/tests/exemplos/rotas não necessárias. |
| v5.0.0-15.2.4 | 3 | Origem esperada de dependências diretas e transitivas | SUP-01, SUP-02, SUP-04 | Resolução do gerenciador, regras de registry e proveniência. Revisão de lockfile sozinha não verifica proteção completa. |
| v5.0.0-15.2.5 | 3 | Isolar componentes e funcionalidades de maior risco | INF-10, INF-12, INF-13, SUP-04 | Identificar componentes/funcionalidades arriscados na documentação, verificar isolamento compatível e controles nas fronteiras efetivas. |
| v5.0.0-16.1.1 | 2 | Inventário de logs por camada, finalidade, acesso e retenção | OBS-01, OBS-04, INF-08 | Consolidar formatos/destinos/eventos/usos por produtor. Inventário real ainda precisa de evidência. |
| v5.0.0-16.2.1 | 2 | Metadados de investigação de eventos | OBS-01, OBS-02 | Correlacionar ator, instante, produtor e operação sem expor dados; verificar cobertura de camadas e eventos. |
| v5.0.0-16.2.2 | 2 | Sincronizar fontes temporais e explicitar timezone | OBS-01, OBS-05, INF-08 | Confirmar sincronização de todos os produtores/destinos do evento, não só formato UTC no código. |
| v5.0.0-16.2.5 | 2 | Logging respeita classificação de dados sensíveis | OBS-03, SEC-07 | Registros reais sanitizados, mascaramento permitido e ausência de segredos em exceções, proxies e integrações. |
| v5.0.0-16.3.1 | 2 | Registrar autenticações bem-sucedidas e malsucedidas | IAM-10, OBS-01, OBS-02 | Cobrir cada fluxo/IdP e metadados do mecanismo/fator, sem valor da prova; catálogo local não comprova emissão. |
| v5.0.0-16.3.2 | 2 | Registrar decisões de autorização negadas | AUTHZ-10, OBS-01, AP-16 | No L3, ASVS inclui todas as decisões e acessos sensíveis; a política local prioriza eventos relevantes, devendo ampliar cobertura se necessário. |
| v5.0.0-16.4.1 | 2 | Encoding apropriado em pipeline de log | OBS-03 | Confirmar serialização/encoding por coletor; fixture de caracteres e formato, sem abusar de destino real. |
| v5.0.0-16.4.2 | 2 | Restringir leitura não autorizada e impedir alteração dos logs | OBS-04, OBS-05, INF-08 | ACL, segregação, retenção e imposição de integridade sem possibilidade de alteração conforme requisito; exemplo SQLite não prova proteção do pipeline. |
| v5.0.0-16.4.3 | 2 | Transmitir logs a sistema separado e protegido | OBS-05, OBS-07, INF-08 | ASVS exige separação lógica e transmissão protegida; confirmar destino, permissões e alerta, não presumir de armazenamento local. |
| v5.0.0-16.5.1 | 2 | Erro inesperado não revela detalhes internos | AP-08, OBS-03 | Inspecionar respostas reais de cada camada, inclusive proxy e middleware; observar evento sanitizado correspondente. |
| v5.0.0-16.5.2 | 2 | Manter segurança durante falhas externas | AP-15, INF-14, RES-03, RES-08 | Exercício simulado de dependência ausente; acesso degradado só para funções autorizadas e invariantes preservadas. |
| v5.0.0-16.5.3 | 2 | Erro não faz operação protegida prosseguir sem validação | AP-08, IAM-10, RES-01, OBS-06 | Testes de falha local e efeito final; erro em log, autenticação ou validação crítica não pode produzir sucesso fictício. |

### Escopo restante

O ASVS não fornece equivalência exclusiva para todos os controles de infraestrutura, resposta, PCI/Pix ou práticas de CI/CD. Por exemplo, revisão de branch, pinagem de ações, assinatura de artefatos, exercícios de recuperação, conciliação financeira e segurança do host justificam requisitos internos adicionais com [fontes de infraestrutura e supply chain](infrastructure-sources.md) e outras referências específicas do domínio. Este crosswalk é uma seleção de requisitos conferidos, não substitui a norma oficial nem a aplicação das fontes pertinentes ao projeto.

## Complemento V2 — contextos HTTP, tempo real, arquivos e risco

| ID ASVS 5.0.0 | Nível | Foco resumido | Controles internos relacionados | Evidência/lacuna a fechar na aplicação |
|---|---|---|---|---|
| v5.0.0-4.1.1 | 1 | Coerência do tipo de conteúdo da resposta | AP-06, AP-07 | Inspecionar tipo, charset e resposta real; fixture ASGI não prova todos os endpoints. |
| v5.0.0-4.1.4 | 3 | Métodos HTTP autorizados explicitamente | AP-01, AP-02 | Inventário de método e integração, incluir caminhos e preflight aplicáveis. |
| v5.0.0-4.2.1 | 2 | Interpretação consistente de limites HTTP | AP-13, INF-02 | Verificar topologia e configuração real dos intermediários, não testado por TestClient. |
| v5.0.0-4.3.2 | 2 | Política de introspecção GraphQL | AP-01, AP-10 | Confirmar propósito da API e configuração real; sem GraphQL implantado na amostra. |
| v5.0.0-4.4.1 | 1 | Transporte seguro de WebSocket | AUTHZ-06, INF-02 | Configuração e verificação de TLS no ambiente autorizado; fila em memória não prova WSS. |
| v5.0.0-4.4.2 | 2 | Origem autorizada no handshake | AP-12, AUTHZ-06 | Teste autorizado do handshake real e tratamento de origens; não executado nas fixtures. |
| v5.0.0-4.4.3 | 2 | Sessões dedicadas conformes quando necessárias | IAM-05, IAM-07 | Verificar política real de credenciais/revogação; handle sintético não é sessão. |
| v5.0.0-5.1.1 | 2 | Contrato de tipos e limites de arquivos | ARQ-02, ARQ-03, ARQ-05 | Documentar limites por rota e fronteira; ZIP de texto só demonstra subconjunto. |
| v5.0.0-5.2.6 | 3 | Limites de dimensões de imagens | ARQ-02, ARQ-03 | Verificar biblioteca e dimensões antes de processamento; amostra não aceita imagem. |
| v5.0.0-5.3.3 | 3 | Processamento ignora caminhos recebidos | ARQ-04, ARQ-05 | Arquivo de destino controlado pelo servidor; laboratório não extrai arquivos. |
| v5.0.0-5.4.1 | 2 | Tratamento de nomes recebidos | ARQ-04, ARQ-07 | Conferir projeção/headers de download de cada interface. |
| v5.0.0-6.1.1 | 1 | Limites e resposta adaptativa documentados | RISK-02, RISK-07, AP-10 | Política de risco contextual, prova de origem de sinal, ensaio de uso legítimo. |
| v5.0.0-6.1.3 | 2 | Documentar caminhos de autenticação | IAM-01, IAM-03, IAM-04 | Comparar login, recuperação, suporte, federação e emergência; sem IdP real. |
| v5.0.0-6.3.2 | 1 | Contas padrão desativadas ou ausentes | IAM-01, INF-03 | Revisar provisionamento e estados de conta no projeto real. |
| v5.0.0-6.3.4 | 2 | Consistência dos caminhos de autenticação | IAM-03, IAM-04 | Testes de garantias equivalentes conforme risco; sem autenticação real no pacote. |
| v5.0.0-6.3.5 | 3 | Notificação de atividade de autenticação suspeita | RISK-07, OBS-07 | Fonte confiável, regra, destinatário, controle de ruído e entrega observada; sem alarme instalado. |
| v5.0.0-6.3.7 | 3 | Notificação de alteração de autenticador | IAM-04, OBS-01 | Fluxo de notificação independente e seguro; recuperação sintética não envia aviso. |
| v5.0.0-6.5.6 | 3 | Revogação de fatores perdidos | IAM-04, IAM-07 | Revogação e reemissão efetivas na integração real; não confundir fixture com autenticador. |
| v5.0.0-6.5.8 | 3 | Fonte de tempo confiável em TOTP | IAM-03, INF-08 | Integrar relógio e biblioteca, testar desvio conforme contrato; marca temporal do laboratório não implementa TOTP. |

O complemento usa a mesma fonte oficial fixada e níveis verificados no índice. Continua seletivo, parcial, não testado em nenhum projeto real. 
