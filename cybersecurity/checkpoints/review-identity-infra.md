# Revisão independente — IAM, AUTHZ, INF, SEC e SUP

Data: 2026-12-24. Revisor: papel independente do autor dos módulos de identidade e infraestrutura. Escopo: fonte e políticas locais, testes sintéticos, sem dados reais, chamadas externas, execução de serviços de aplicação, alterações em hosts ou deployment. Esta revisão não verifica um aplicativo real nem certifica controles instalados.

## Evidência executada

- `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p 'test_identity_access.py' -v`: 31 testes aprovados, 0 falhas, 0 ignorados.
- `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p 'test_check_config.py' -v`: 21 testes aprovados, 0 falhas, 0 ignorados.
- Matriz independente local (2 tenants, 3 papéis por tenant, 3 documentos com mesmos IDs em ambos os tenants): 48 asserts de listagem, leitura, escrita e exportação. Escopo do tenant, escopo do papel, projeção de campos e negação foram consistentes.
- Três cenários independentes de ciclo de vida: mudança de papel em um tenant sem afetar outra associação; job delegado cancelado após rotação do token e estado preservado; relógio retornando instante anterior ao último acesso recusou sessão. Todos aprovados.
- Matriz independente das 27 combinações dos estados declarados host/containers/CI (verdadeiro, falso e desconhecido): classificações e totais esperados, nenhum desconhecido virou declaração completa.
- Extração dos IDs INF/SEC/SUP das três políticas: 34 IDs únicos exatamente iguais ao conjunto do script.
- Parse local do YAML exemplo: permissões contents:read, eventos PR/push main, checkout com credenciais não persistidas, referência no formato de SHA completo, apenas duas etapas. Não executado no GitHub e não foi verificado o estado de nenhum repositório.

## Revisão de desenho e limitações

- Sessões não armazenam bearer cru; token opaco gerado por biblioteca padrão, referência resumida no armazenamento. Papel deriva da associação atual e a troca revoga sessão anterior. Todos os efeitos relevantes do exemplo são serializados em lock de processo único. É correto afirmar comportamento local, não comportamento em sistema distribuído, autenticação real, MFA criptográfico, login, recuperação, persistência ou CSRF.
- IAM/AUTHZ documentam expressamente que VerifiedIdentity é fixture de fronteira confiável, métodos Python privados não são controle de segurança e exemplo não deve ser implantado. Cobrem caminhos alternativos, RLS conforme contexto, armazenamento, delegação e critérios de auditoria.
- OBSERVAÇÃO IAM-REV-01 (informativa, limitação descrita): limpeza de sessões expiradas é por uso, logout ou mudanças de conta/papel; registros de jobs pendentes permanecem na memória após revogação até processamento; o exemplo não oferece quota, retenção ou limpeza periódica. A política IAM já exclui explicitamente limpeza/limites de volume do laboratório. Aplicações reais requerem desenho e teste dessas camadas. Isto não é vulnerabilidade confirmada em produção.
- `check_config.py` apenas classifica declarações de revisão, não interpreta estado efetivo do host. Entrada local pequena com schema fechado, limites antes de parsing, rejeição de duplicatas e não segue symlink final; diretório ancestral confiável é pressuposto documentado. Não usar o código de saída 0 como aprovação de infraestrutura.
- CI-REV-01 (informativa): workflow inativo, parseado localmente; não faz SAST, advisory online ou secret scan; essas verificações dependem de seleção, instalação autorizada e configuração de checks/regras no projeto. Runner externo tem egress por padrão, explicitamente documentado. Não expor credenciais a PRs.
- Políticas de servidor, segredos e cadeia de entrega explicitam revisão de efeitos, autorização para mutações, providência de recuperação/reversão, fontes e critérios observáveis. Não inferem aplicação dos controles apenas por exemplo ou documento. Verificação substancial no projeto continua pendente.

## Parecer

Aprovado no **escopo dos exemplos sintéticos e classificador local** observado, sem achado crítico/alto identificado. Limitações acima permanecem fora de escopo. Não aplicável como conclusão sobre ambiente real. Os arquivos de política ainda são instruções e não controles executados. Não houve validação online de links ou versões nesta revisão.

## SHA-256 dos artefatos lidos (snapshot)
6cd878b726d85eb3c6be6b01893f19de67d8a8bd7d9639a93c851851b6f80c09  examples/identity_access.py
283ef7303e9299c1f35bdb2906a0f70ccdcb241326d51a7b1204ca99453a26ef  tests/test_identity_access.py
c309af80a6e4c02452f03751826d14a48e1b5b3a43cdb0364ca398b3b34e603c  scripts/check_config.py
e88a1796e8d07f5bfb519b6eb77e69ee8313927dfbd761149992652ac84d2778  tests/test_check_config.py
83be3b3a80e0742e3211c162c999b87b79f58be85a83cb257b3ffc266741839d  examples/ci-security.yml.example
11e99d2b928160e5d1c02f72046de5f642c7626e3cbb033b005f485c9240dd5f  policies/identity.md
8e4bb9265a30df1cd2328a28caebc97d2d61f0ed435cb54b7b40e2948ad2ce03  policies/authorization.md
465871a5e1d873ae1d8a5700379123f22de37b507fa366ff740cecf09b2e1dd1  policies/server.md
3ee4608e99346adf717a903cd94d4fb56f7ab9a0eff33cc8049ecdd494564957  policies/secrets.md
5287175720b7dc8790ba438bcf22b7e62f9b64fc053e18b16c5655da84fb6b3d  policies/supply-chain.md
c7df54efb51c626f9b74b5c47a41246da5dd711dd9823e88de7960c42186671b  references/infrastructure-sources.md
17302d7a37db4848105e54dce4f0aca3fb41e941cedafa4d32a01563812340c7  agents/identity-sessions.md
71d91ade093e60f3f66c2db84c8d7ce85f4c31f37012c696fe5ddbf07a3d6439  agents/authorization-isolation.md
ab8337bd0f3c9ac6cb180f7cdb720101b785458da2862ae03fca11281d6823c6  agents/infrastructure.md
2f7cf7be60948704ec36b12487c70954bb829ff8c159ab5ff23bcb734a8eb69f  agents/dependencies-ci.md

## Reavaliação — versão final IAM/AUTHZ (2026-12-24)

Após conclusão dos arquivos de identidade, revisão adicional da fonte, política e checklist em sua versão final. Alteração material identificada em enqueue_update: geração de identificador de tarefa agora rejeita uma colisão já presente. O novo teste usa fixture de colisão e verifica que cada tarefa preserva a própria operação; os demais novos testes exercitam manutenção de limite temporal após reautenticação, falha do armazenamento de papéis sem mutação e expiração da autorização delegada. O checklist passou a distinguir todos os controles e evidências do laboratório do que permanece não demonstrado em um sistema real.

Comando: `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p test_identity_access.py -v`. Resultado observado: 35 testes aprovados, 0 falhas, 0 ignorados. Os 21 testes de configuração pertencem à versão de infraestrutura anterior sem alterações. O parecer de aprovação no escopo sintético permanece; nenhum novo achado alto ou crítico, e as limitações IAM-REV-01 e CI-REV-01 permanecem explicitadas. A repetição da geração de ID resolve colisões simultâneas em memória, não constitui garantia distribuída ou controle de disponibilidade de RNG. O checklist não reivindica testes de MFA real, HTTP, auditoria ou implementação em banco distribuído.

Snapshot SHA-256 final de IAM/AUTHZ:
3b18f920168e6b41f8e24a92c6b2169785569b6ef0187b2bafd19ae6fe5d8553  examples/identity_access.py
1e91db4ad397821ab94876ebec0f50d1e6332ae2bd0629872aead605b0abe56c  tests/test_identity_access.py
500138d7b00d74c71cc33111d7cf6bd0bf8a1e85ffef615cb0b9a5e0abdf3a37  policies/identity.md
8e4bb9265a30df1cd2328a28caebc97d2d61f0ed435cb54b7b40e2948ad2ce03  policies/authorization.md
5babb0102c02935819d7c3d7986920df25460b3eed3aa8fecbc9da9b7282e9ac  checklists/identity-authorization.md
17302d7a37db4848105e54dce4f0aca3fb41e941cedafa4d32a01563812340c7  agents/identity-sessions.md
71d91ade093e60f3f66c2db84c8d7ce85f4c31f37012c696fe5ddbf07a3d6439  agents/authorization-isolation.md
