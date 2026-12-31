# Piloto prospectivo local — SaaS fictício

Versão corrigida de uma fixture em memória utilizada na avaliação independente da skill. Python stdlib. Nenhuma rede, conta real, armazenamento durável, HTTP, autenticação, MFA, worker ou serviço financeiro. O mapa de papéis e o contexto do ator são fixtures confiáveis somente internas; não exponha essas interfaces a usuário.

Execute com `cd examples/pilot && python -B -m unittest -v`. O relatório e revisão independente estão em [piloto](../../checkpoints/pilot-prospective.md) e [revisão](../../checkpoints/review-pilot.md). O baseline com defeitos foi preservado na sessão de avaliação para comparar resultados, mas deliberadamente não incluído no ZIP. Não reutilize a implementação em memória como código de produção ou promessa de persistência.
