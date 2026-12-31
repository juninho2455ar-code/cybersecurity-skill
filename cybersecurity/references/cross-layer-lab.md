# V3 — regressão de barreiras em conjunto: sessão, risco e financeiro

[Testes](../tests/test_enterprise_cross_layer.py) sobre três modelos existentes e o novo perfil de sessão. Python 3.11+ stdlib. Fixture financeira usa SQLite em diretório temporário, dois merchants A/B, 100 unidades artificiais e nenhuma operação de pagamento real.

A operação de reserva precisa passar pela decisão de sessão, origem/CSRF, autorização contextual, fator recente, disponibilidade de dependências e política de restrição seletiva; só então o ledger verifica saldo e idempotência. Uma aprovação de camada não concede autorização independente à outra.

Treze cenários executáveis incluem: repetição legítima sem segunda reserva, identidade de outro tenant, sessão revogada, associação desativada, falha CSRF, origem ausente, fator recente ausente, indisponibilidade de diretório e auditoria, restrição isolada de um tenant, saldo insuficiente, resultado externo desconhecido e alerta que não executa ação automaticamente. As negações verificam ausência de efeitos e conciliação; a reserva legítima verifica saldo de ambos os tenants.

```sh
python -B -m unittest discover -s tests -p test_enterprise_cross_layer.py -v
```

Não é integração de middleware/IdP/PSP, não simula criptografia nem valida autorização transacional entre serviços distribuídos. A função de composição existe apenas na fixture. Em projeto real as decisões e efeitos devem ser reavaliados em fronteiras apropriadas com evidência própria. Não reutilizar decisões sintéticas em produção.
