# Laboratório — consulta relacional por tenant, parâmetros e projeção

[Implementação](../examples/tenant_repository.py) e [testes](../tests/test_tenant_repository.py), Python 3.11+ com SQLite da biblioteca padrão. O fixture cria um banco na memória com organizações A/B, identidades sintéticas, identificadores repetidos em organizações distintas e propriedade por objeto. Nenhuma conexão com banco real, credencial ou rede. O objeto Context representa somente dados vindos de um adaptador confiável após autenticação; não se aceita sua construção a partir de filtros enviados pelo cliente em uma aplicação real.

## Contrato
- O cliente só pode escolher estado, ordenação, limite e deslocamento. Campo desconhecido, formato inesperado, tipo bool como número ou limite excedido são negados.
- Argumentos de dados passam por parâmetros SQLite; a única escolha estrutural é um mapa fechado de fragmentos constantes de ordenação. Não disponibilizar campo/operador SQL arbitrário.
- A consulta parte de associação vigente da identidade no tenant e filtra propriedade antes de paginação; papel gerencial é explícito e restrito à organização. Não há papel global.
- O resultado tem campos explicitamente enumerados, sem nota interna; resultados vazios são legítimos para membro autorizado.
- A existência de associação e leitura dos documentos usam uma transação local; mudança de papel é observada na próxima consulta. Falha de armazenamento retorna erro genérico, não resultado vazio ou sucesso. Transação externa não é adotada silenciosamente.

## Verificação
```sh
python -B -m unittest discover -s tests -p test_tenant_repository.py -v
```
Os testes verificam isolamento, projeção, alteração de associação/papel, estado/sort, limites, campos não declarados e falha de armazenamento com rollback. Valores com acentuação/apóstrofo permanecem dados. Não executar testes de clientes reais ou consultas de bancos externos.

## Limites para adoção
SQLite em memória é laboratório de leitura, não exemplo pronto de controle distribuído ou política RLS. Uma transação de leitura pode conservar uma visão antiga enquanto a permissão muda simultaneamente; operações críticas e entrega após processamento exigem revalidação apropriada ao modelo real. Não há prova de isolamento por papel do banco, garantia de revogação instantânea durante resposta em andamento, pool, locking distribuído, consultas de escrita, índices de produção ou integração com IdP. Ver [adaptação web](web-stacks.md) para PostgreSQL/MongoDB, e [autorização](../policies/authorization.md). Fonte oficial: [Python 3.12 sqlite3](https://docs.python.org/3.12/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries), e [isolamento SQLite](https://www.sqlite.org/isolation.html), consultadas em 2026-12-24 UTC. O limite de linhas não é limite de bytes: o tamanho armazenado e retornado precisa de controles adicionais numa aplicação real. Revisão independente: [checkpoint](../checkpoints/v2-review-tenant-repository.md).
