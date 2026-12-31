# Política de identidade e sessões — IAM

Esta política estabelece requisitos do cybersecurity, não uma declaração de conformidade NIST/OWASP. Identificar quais autenticações existem e se são locais, federadas, de serviço ou de emergência. Referências externas precisam ser reavaliadas em cada aplicação. Não implementar protocolos criptográficos próprios. Validação significa observar comportamento backend e efeitos; configuração recomendada não é aplicada até haver prova.

## Decisões obrigatórias antes de testar

| Decisão | O que registrar |
|---|---|
| Garantia de autenticação | impacto da conta, ações sensíveis, necessidade de dois fatores e resistência a phishing, controle do IdP, risco residual |
| Registro/ativação | identidade/contato verificado, sem elevar papel automaticamente; convite escopado e revogável |
| Ciclo de fatores | quem pode criar, substituir ou cancelar um fator, reautenticação, notificações e revogação |
| Sessão | formato, emissor, armazenamento, duração total/inatividade, política de sessões simultâneas e revogação |
| Federação | RP e IdP, audiência/emissor, validação de biblioteca, validade das asserções, logout e limites de sincronização |
| Operações sensíveis | requisitos de autenticação recente (não apenas presença de sessão), aprovação adicional, geração de registro |
| Recuperação | vias permitidas por risco, prova necessária, prazo, limitação, colaboradores envolvidos, opções idôneas |
| Continuidade | indisponibilidade do IdP, armazenamento de sessão, falha de revogação e falha de notificação, recuperação da conta de emergência |

### IAM-01 — Login, cadastro e ativação
O servidor/IdP valida autenticadores e estado da conta antes de emitir uma sessão. Ativação e convite só concluem o cadastro com prova suficiente para o propósito. Papel inicial e vínculo a organizações decorrem de decisão do servidor. Quando houver senha própria, usar KDF moderna disponibilizada por biblioteca adequada (Argon2id ou alternativa aceita pela organização/requisitos regulatórios), parâmetros calibrados, comparação segura e salt individual; não construir hashing de senha usando funções primitivas. Manter permissões de leitura de dados de autenticação restritas. Preferir IdP ou componentes mantidos a uma implementação artesanal.

A política de senha considera SP 800-63B-4: se senha for fator único, mínimo de 15 caracteres na política NIST; quando sempre usada em MFA, NIST permite mínimo de 8. Permitir comprimento máximo de pelo menos 64, password managers, colagem e autofill, evitar regras artificiais de composição, verificar senhas comuns/comprometidas por mecanismo que não envie senha bruta a terceiros, e evitar troca arbitrária periódica sem indício de comprometimento. Esses requisitos NIST não tornam automaticamente uma aplicação conforme/obrigada ao standard; registrar equivalência e risco se houver exceção.

**Aplicação**: cadastro/login, convite, verificador do IdP. **Verificação/teste**: convite sintético expirado/consumido não cria conta; estado suspenso impede login; papel adulterado no cadastro não é aplicado; password policy e armazenamento conferidos em configuração/código, sem senhas reais. **Responsável**: identidade/backend.

### IAM-02 — Redução de abuso e exposição de contas
Limites proporcionais ao custo e risco das operações; aplicar à conta e outros sinais contextuais, sem tratar IP/dispositivo como identidade. Respostas públicas de login/recuperação não devem revelar inutilmente se uma conta existe; avaliar conteúdo, código HTTP, tempo e mensagens secundárias, deixando explícitos casos de necessidade legal ou experiência. Evitar bloqueio permanente induzido por solicitações de recuperação; limites, alertas e mitigação progressiva. CAPTCHA é complementar, não substitui política server-side.

**Aplicação**: verificador e gateway de autenticação; despacho de recuperação. **Verificação/teste**: na simulação local, mesmas respostas para identidades de teste conhecidas/desconhecidas, latência e quotas verificáveis por relógio/mock; envio real desabilitado. **Responsável**: identidade/plataforma.

### IAM-03 — MFA e autenticação sensível
MFA para administradores e ações de alto risco; preferir autenticadores resistentes a phishing, como WebAuthn/passkeys conforme arquitetura, quando suportados. Se uma passkey for usada como MFA, exigir verificação local do usuário e validação do indicador de verificação no servidor; somente presença física/interação não comprova segundo fator. A garantia definida deve ser validada pelo backend/IdP inclusive em fluxos alternativos. Um booleano do cliente não comprova MFA; sinais de risco não são substitutos de fator. Fatores independentes não se confundem com dois segredos memorizados. Exigir autenticação recente para troca de senha/e-mail, alteração de MFA, destino de saque e ações equivalentes; decidir explicitamente se é novo desafio, vínculo à ação e aprovação adicional.

**Aplicação**: emissão de sessão, middleware de ações sensíveis, validação de asserções. **Verificação/teste**: administrador ou operação sensível sem MFA/reautenticação recente é recusado; ação permitida com prova real no IdP de teste. Não inventar os fatores se o ambiente só dispõe de fixture. **Responsável**: identidade/dono do fluxo.

### IAM-04 — Ciclo de autenticadores e recuperação
Recuperação não pode oferecer garantia materialmente menor à exigida na conta alvo. Para reset e convite, usar token aleatório de biblioteca estabelecida, vínculo a usuário e finalidade, validade curta documentada, armazenamento protegido, consumo atômico uma vez; invalidar tokens anteriores conforme política. Nunca usar perguntas pessoais como prova única. Não fazer login automático só por reset de senha. Trocar e-mail/MFA/telefone requer reautenticação, notificação independente aos canais previamente cadastrados e plano de recuperação quando o canal anterior está indisponível. Registrar sem segredo. Para admins e suporte, proteger reset por garantia forte e trilha de aprovação quando risco justificar.

**Aplicação**: recuperação, suporte, manutenção de autenticadores. **Verificação/teste**: expiração, uso repetido, finalidade errada, consumo concorrente e ausência do segundo fator na recuperação sensível não produzem sessão válida; notificação de teste foi enfileirada sem segredo. **Responsável**: identidade/suporte.

### IAM-05 — Sessão e token
Sessão criada depois de autenticação concluída. Identificador opaco com entropia suficiente (por exemplo CSPRNG >=128 bits como referência ASVS) e nunca no URL. Rotacionar em login, reautenticação ou mudança de privilégio; token prévio deixa de autorizar. Validar assinatura, algoritmo permitido, audiência, emissor, validade e propósito de tokens estruturados conforme biblioteca/OIDC e arquitetura; rejeitar por padrão falhas de validação. Não escolher configuração criptográfica a partir de entrada não confiável. Bearers de acesso a APIs e sessões web têm requisitos distintos; escolher armazenamento compatível com o modelo de ameaça e evitar cópias desnecessárias. Nunca logar token integral.

**Aplicação**: emissor/verificador da sessão e clientes. **Verificação/teste**: criação só após identidade verificada; rotação invalida token anterior; token ausente, expirado, não reconhecido ou com validação falha não autoriza; sem armazenamento/log indevido. **Responsável**: identidade/backend.

### IAM-06 — Cookies, transporte e CSRF
Em sessão web com cookies, usar HTTPS em toda a sessão, atributos Secure, HttpOnly para cookies que JS não precisa ler, SameSite alinhado ao fluxo real e escopo de domínio/caminho mínimo. Quando arquitetura permitir, usar cookie __Host- (Secure, Path=/, sem Domain). Em OAuth/OIDC/SSO ou fluxo cross-site compatível, documentar exceções e proteções adicionais; SameSite é defesa em profundidade, não garantia de CSRF. Métodos que alteram estado com credenciais automáticas do navegador requerem proteção CSRF apropriada ao framework. CORS e cookie não substituem autorização server-side. Não expor token a scripts de terceiros se não há necessidade.

**Aplicação**: gateway/backend, cliente web e rotas mutáveis. **Verificação/teste**: cabeçalhos sanitizados da resposta, política de cookie, fluxo legítimo de SSO em navegador sintético, operação mutável sem confirmação CSRF rejeitada antes de efeito; teste de logout remove cookie e revoga servidor. **Responsável**: web/backend/infra.

### IAM-07 — Vida da sessão, reautenticação e revogação
Controlar no servidor tempo absoluto e inatividade em política por risco. NIST SP 800-63B-4 apresenta limites e recomendações por AAL (AAL2, por exemplo, reautenticação total recomendada em até 24 h e por inatividade em até 1 h); não assumir que se aplicam uniformemente a toda aplicação ou bastam para ações financeiras. Usar relógio confiável; não estender validade absoluta indefinidamente por atividade e não usar background polling sem interação humana como prova de presença. Logout invalida a sessão no servidor. Desligamento, comprometimento, mudança de fatores ou privilégio devem revogar as sessões pertinentes; declarar sem ambiguidades o SLA de propagação distribuída e quais operações exigem decisão atual. Tokens autocontidos necessitam mecanismo efetivo de revogação adequado ao risco (ex.: versão de sessão consultada no servidor ou denylist por validade, rotação de refresh token e detecção de reutilização administrada pela biblioteca). Distinguir revogar refresh token de revogar acesso ainda válido.

**Aplicação**: session store, middleware, IdP, tokens, workers. **Verificação/teste**: relógio controlado nos limites, após logout/elevação/redução/desligamento, sessões concorrentes, implantação e falha do cache. Comprovar resultado no servidor e ausência de mutação. **Responsável**: identidade/backend/plataforma.

### IAM-08 — Federação e serviços
Validar asserções com biblioteca do protocolo, configurações de emissor, audiência e vínculo da transação de autenticação; garantir que o endpoint não aceita prova de uso/finalidade diferente. Mapear sessões do RP e IdP separadamente, pois revogação em um não garante encerramento no outro. Contas de serviço não devem depender de uma senha humana compartilhada. Escopo mínimo, credencial de curta validade quando suportada, rotação e auditoria, ausência de MFA humana compensada por identidade de workload apropriada.

**Aplicação**: middleware OIDC/SAML quando presente, SSO, identidade de serviços. **Verificação/teste**: fixtures do adaptador para provas indevidas/expiradas, logout RP/IdP quando autorizado em staging, retorno de conta de serviço com escopo incompleto recusado; provas criptográficas não simuladas pelo teste unitário devem ser verificadas com biblioteca real autorizada. **Responsável**: identidade/plataforma.

### IAM-09 — Contas de emergência e suporte
Conta de emergência individual ou acesso excepcional rastreável, credencial custodiada conforme política, MFA/resistência a phishing quando compatível, alertas imediatos, duração e privilégios mínimos, procedimento de revisão e expiração. Não criar uma conta de emergência que escape de todos os controles; manter procedimento de restauração sem bloquear acesso legítimo. Suporte não pode alterar a identidade de um cliente sem processo de prova e autorização. Não compartilhar conta entre operadores ou automatizar privilégios de suporte não previstos.

**Aplicação**: IdP/admin/suporte. **Verificação/teste**: exercício de mesa e fixture de aprovação/expiração; quando houver ambiente de teste autorizado, comprovar alertas e acesso restrito. Não testar com conta de produção. **Responsável**: segurança/operações/suporte.

### IAM-10 — Falha segura e auditoria
Identidade não verificável, revogação não consultável ou autenticação ambígua implica negar operação protegida, com resposta genérica e alerta proporcional. Fluxos públicos explicitamente permitidos podem continuar. Mudanças de fator, privilégio, logout, desvinculação, reset e acesso de emergência são auditáveis sem registrar segredo, token de reset, senha, cookie ou informação pessoal desnecessária. Definir tratamento de falhas no envio de alertas e recuperação sem falsa confirmação.

**Aplicação**: entrypoints, verificador, armazenamento, auditoria. **Verificação/teste**: mocks de falha fechada, nenhuma mutação e nenhum segredo em evento; procedimento de contenção e recuperação rastreado. **Responsável**: identidade/observabilidade/operações.

## Exemplo local e limites
O arquivo [identity_access.py](../examples/identity_access.py) demonstra IAM-03, IAM-05 (tokens opacos), IAM-07 (sessões/rotação/revogação) e parte de IAM-10 (negação e falha simulada de consulta de papel sem mutação); [testes](../tests/test_identity_access.py) executáveis em Python 3.10+ sem dependências/serviço, na raiz:

    python -m unittest discover -s tests -p 'test_identity_access.py' -v

Sessão e membros em memória, lock de um único processo, sem login real, MFA, federação, armazenamento durável, limpeza/limites de volume, auditoria, cookies, CSRF ou rede. VerifiedIdentity é fixture que assume autenticador confiável; **nunca** derivar seus campos de um cliente, nem considerar prefixo privado de método Python um controle de segurança. O teste de MFA verifica a lógica posterior a uma autenticação presumida, não segurança de MFA. Os tempos demonstrativos são arbitrários e não prescrição de AAL. Não implantar o exemplo. Usar políticas e adaptar a bibliotecas mantidas, dados sintéticos e tecnologia real.

## Fontes oficiais e aplicabilidade (consulta em 24/12/2026)
- [NIST SP 800-63B-4 — Authentication and Authenticator Management](https://pages.nist.gov/800-63-4/sp800-63b.html), revisão 4. Fundamenta IAM-01, 03–05, 07–09. AALs dependem de avaliação de risco e escopo; não alegar conformidade.
- [NIST SP 800-63B-4 — Session Management](https://pages.nist.gov/800-63-4/sp800-63b/session/), revisão 4. IAM-05 e IAM-07/08; consultar para limites e federação.
- [OWASP ASVS v5.0.0 — downloads oficiais](https://asvs.owasp.org/downloads/), versão 5.0.0, capítulos V6 (Authentication), V7 (Session Management), V9 (Self-contained Tokens, se aplicável), V10 (OAuth and OIDC, se aplicável). Base de critérios verificáveis, não checklist de certificação automática.
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), série contínua, sem versão fixa; IAM-01–03.
- [OWASP Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html), série contínua; IAM-02, 04.
- [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), série contínua; IAM-01, parâmetros e escolha de biblioteca.
- [OWASP Multifactor Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html), série contínua; IAM-03/04.
- [OWASP CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), série contínua; IAM-06.
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), série contínua; IAM-05–07.

As fontes orientaram síntese original; referências externas não estão incorporadas como uma auditoria de aplicação. Políticas futuras devem vincular cada requisito aplicável a um resultado e arquivo do projeto.
