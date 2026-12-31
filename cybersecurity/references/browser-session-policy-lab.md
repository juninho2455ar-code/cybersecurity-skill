# V3 — decisão defensiva para sessão de navegador

[Exemplo](../examples/browser_session_policy.py) e [testes](../tests/test_browser_session_policy.py), Python 3.11+ stdlib. Perfil deliberadamente restrito: aplicação com uma origem HTTPS DNS canônica, porta padrão, sessão por cookie, sem login federado cross-origin, sem múltiplos domínios ou APIs bearer.

- Configuração declarada de cookie exige prefixo `__Host-`, Secure, HttpOnly, SameSite Lax/Strict, Path=/ e ausência de Domain. A biblioteca do framework deve aplicar e serializar o cookie real; o exemplo não emite token/cookie de autenticação.
- Estado de autorização, identidade e validade de sessão vem de mecanismos confiáveis do framework/serviço; a decisão CSRF vem de proteção estabelecida. **Nunca aceitar esses booleanos do cliente**.
- Métodos de leitura não podem causar mutação; operações não seguras exigem origem exata e validação CSRF do framework. Ação sensível pode exigir reautenticação adicional. Origem não é prova de identidade nem se confunde com CORS. Em leitura não mutante, Origin ausente é aceito e não comprova mesma origem; uma política de leitura estrita exige contexto confiável adicional, além de SOP/CORS/cache do navegador. Política legítima com outro fluxo exige revisão específica.
- Configurações desconhecidas ou inválidas não são autorizadas. Teste de tabela-verdade percorre 32 combinações das cinco decisões, com 1 combinação autorizada para mutação sensível e 31 negadas.

Executar `python -B -m unittest discover -s tests -p test_browser_session_policy.py -v`.

Limites: sem integração HTTP/IdP, validadores de token, redirects, proxies, headers reais, cookies de navegador, operações assíncronas ou prova de revogação distribuída. Verificar comportamento real do framework localmente antes de adotar. Fontes públicas consultadas em 24/12/2026 UTC: [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), [OWASP CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
