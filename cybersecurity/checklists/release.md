# Revisões recorrentes

## Cada alteração
- [ ] Mapear rotas, autorização e fronteiras afetadas.
- [ ] Verificar entradas, campos expostos, erro, logs, acesso do worker e cache se pertinentes.
- [ ] Executar teste legítimo, teste negativo e falha relevante; registrar limitações.

## Cada release
- [ ] Validar dependências e lockfile; investigar achados aplicáveis e exceções vencidas.
- [ ] Verificar segredos por presença e escopo sem valores; confirmar permissões de deploy e ambientes.
- [ ] Revisar diff e migração, compatibilidade, rollback e serviços de terceiros.
- [ ] Verificar matriz de cobertura, evidências, revisão independente e gate.

## Identidade e autorização
- [ ] Revalidar login, recuperação, MFA, alteração de papel, revogação e sessões antigas.
- [ ] Verificar organizações e caminhos alternativos (lista, item, exportação, filas, cache).

## Financeiro
- [ ] Testar idempotência, concorrência, invariantes, transições e conciliação.
- [ ] Resultado desconhecido não vira sucesso. Validar falhas parciais e prevenção de dupla contabilização.

## Frequência por risco (definida pelo responsável)
- [ ] Rever acessos privilegiados e contas de serviço inativas.
- [ ] Rever atualização, superfície exposta e exceções.
- [ ] Testar restauração em ambiente autorizado, com RPO/RTO registrados.
- [ ] Exercitar runbooks e alertas sem gerar incidentes reais.
- [ ] Registrar dono, prazo e evidência. Não alegar monitoramento contínuo se não instalado.
