# V7 — MongoDB real: teste de integração opt-in e evidência de impedimento

**Resultado da execução de 2026-12-24 (BRT): BLOQUEADO no provisionamento. 0 de 6 casos executados.** Não conte esta tentativa como aprovação, cobertura de integração executada, nem como evidência de segurança de MongoDB. O laboratório V6 com adaptador simulado continua sendo evidência de lógica simulada, não de comportamento do banco.

## Proveniência e ambiente

- Ambiente de nuvem isolado, Debian 13.7 x86_64, Python 3.12, usuário sem privilégios de root. Não é o computador do proprietário nem um servidor de produção.
- MongoDB Community 8.0.37, arquivo oficial para Debian **12** x86_64. A matriz oficial consultada lista Debian 12; **não comprova suporte ao host Debian 13**. Trata-se de uma tentativa de compatibilidade em laboratório, jamais recomendação de implantação nesse host.
- Arquivo: `https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-debian12-8.0.37.tgz`. Checksum oficial: mesma URL com sufixo `.sha256`. Resultado da comparação SHA-256: `df88631eaef506ad0eb1d7d44b147b3608ad3114b1f6d33a9d3dfee244334a94` — OK. Apenas o binário `mongod` foi extraído para a pasta local de trabalho, sem instalação no sistema.
- Driver oficial PyMongo 4.15.5 para CPython 3.12 manylinux x86_64 e dependência dnspython 2.8.0; downloads de PyPI, hashes dos wheels comparados ao metadado JSON oficial da versão. Ambos instalados em diretório local, sem alteração do Python do sistema.
  - `https://pypi.org/pypi/pymongo/4.15.5/json`: SHA-256 `b8c46765d6ac5727a899190aacdeec7a57f8c93346124ddd7e12633b573e2e65` — OK.
  - `https://pypi.org/pypi/dnspython/2.8.0/json`: SHA-256 `01d9bbc4a2d76bf0db7c1f729812ded6d912bd318d3b1cf81d30c0f845dbf3af` — OK.
- Nenhuma credencial real, banco externo, acesso a produção, alteração de firewall ou elevação de privilégios.

## Resultados observados

1. Download e verificação de integridade dos três artefatos: sucesso.
2. Execução de `mongod --version`: falha antes de informar versão; diagnóstico do runtime: `tcmalloc/internal/sysinfo.cc:123 CHECK in NumPossibleCPUsNoCache: cpus.has_value() (false)`.
3. Execução opt-in de `optional_tests/mongodb_real_v7.py`: `setUpClass` falhou com `RuntimeError: isolated mongod process ended (-6)`. `Ran 0 tests in 0.768s` / `FAILED (errors=1)`. O servidor encerrou por sinal SIGABRT antes de aceitar conexões e iniciar o replica set. O diagnóstico não comprova a causa raiz do erro de tcmalloc; ambiente e versão são possíveis fatores. Não foi tentado contornar limitações do ambiente.
4. A fixture limpa seus dados temporários e encerra exclusivamente o processo que criou, mesmo em falha de preparação. Nenhum resultado funcional dos casos abaixo foi obtido.

## O que os seis casos estão preparados para verificar

| Caso | Propriedade e evidência exigida | Estado nesta execução |
|---|---|---|
| Índice composto | Mesmo identificador permitido entre empresas, rejeitado quando repetido na mesma empresa; liquidação não altera operação alheia. | Não executado |
| Commit/rollback | Interrupção antes do commit desfaz todas as escritas; commit persiste as duas coleções. | Não executado |
| Reserva concorrente | Duas sessões fazem reservas de 70 sobre 100 unidades, apenas uma deve concluir, sem saldo negativo. | Não executado |
| Repetição | Chave de idempotência não altera saldo duas vezes; valor divergente é rejeitado; lançamento de duas partidas soma zero. | Não executado |
| Timeout/reconciliação | Resultado desconhecido mantém reserva e estado pendente; nenhuma confirmação falsa; reconciliação sintética e replay. | Não executado |
| Operação idempotente concorrente | Duas sessões com a mesma chave, uma reserva, um registro de operação. | Não executado |

## Como executar em ambiente compatível

Use máquina de teste autorizada, sem privilégios, sem dados de produção, sem instâncias MongoDB preexistentes usadas por este teste. Se o host não estiver na matriz suportada ou o binário não iniciar, registre bloqueio; não tente substituir o resultado por simulação. Obtenha e verifique o binário do canal oficial, confirme que a versão é suportada pela distribuição, e instale o driver em ambiente virtual descartável. O script não baixa nem instala software, não lê variáveis de URL de banco, não usa credenciais e não aceita URI externa. Ele abre replica set de uma única instância em loopback com porta efêmera, socket Unix desativado, pasta privada e dados integralmente sintéticos; exige confirmar explicitamente a execução. A ausência de autenticação nesse banco é exclusiva do laboratório descartável, não uma configuração de produção.

```bash
# Ambiente virtual descartável já criado e ativado, wheels verificados:
python -m pip install --no-index --find-links /caminho/dos/wheels pymongo==4.15.5 dnspython==2.8.0
# Aponte para o mongod oficial verificado, apenas do laboratório:
MONGO_REAL_TEST=1 MONGOD_BINARY=/caminho/do/mongod python optional_tests/mongodb_real_v7.py
```

`MONGO_TEST_TMPDIR` pode apontar para uma pasta privada de trabalho já existente. Sem `MONGO_REAL_TEST=1`, não inicia servidor e pula os casos explicitamente. Se o processo não iniciar, o erro da preparação é relatado e não há confirmação de integração. O teste é deliberadamente pequeno; não mede sharding, topologia multinó, failover real, garantias de alta disponibilidade, desempenho de produção, migração, segurança do driver, autenticação do banco, isolamento via API/cache/filas/arquivos ou PSP real. Não constitui auditoria de sistema existente. Para promover uma alteração financeira, execute também os testes do fluxo real e concorrência com múltiplos processos de aplicação, reconciliação e falhas de serviço autorizadas.

## Referências oficiais consultadas em 2026-12-24

- [MongoDB Community Platform Support](https://www.mongodb.com/docs/community-platform-support/), matriz de sistemas suportados.
- [MongoDB 8.0: instalação por arquivo tarball em Debian](https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-on-debian-tarball/), documentação da distribuição.
- [MongoDB: verificação de integridade de pacotes](https://www.mongodb.com/docs/v7.0/tutorial/verify-mongodb-packages/), procedimento de SHA-256 ou assinatura PGP.
- [MongoDB 8.0: índice composto único](https://www.mongodb.com/docs/v8.0/core/index-unique/create-compound/), unicidade de combinações dos campos.
- [Driver PyMongo: transações](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/transactions/), sessões, commit e rollback; revisão do callback em retries.
- [Driver PyMongo: instalação](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/get-started/), driver oficial via pip.

Revisão posterior de segurança da fixture acrescentou directConnection no segundo cliente, timeouts de socket e verificação da lista de peers/setName em loopback. O binário não foi relançado; teste real permanece bloqueado. Os casos não provam autorização do próprio MongoDB, ACL de usuários ou autenticação real.
