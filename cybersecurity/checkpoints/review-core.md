# Revisão independente: core e auditoria — fase inicial

**Data UTC:** 2026-12-24. **Revisor:** agente separado, sem autoria dos arquivos revisados.
**Escopo:** apenas leitura dos arquivos e testes sintéticos locais, sem rede, credenciais reais, terceiros ou produção. Este parecer não avalia aplicação web real e não é certificação.

## Artefatos revisados (SHA-256)

| Arquivo | SHA-256 observado |
|---|---|
| SKILL.md | e83a41a318727207b1a4855f72a221c79b9e46ca2632f03f9d7ea00d511762a7 |
| references/review-gates.md | 84a8674b5cdef199fb58134d0f05e666b2a57d8ad51e25901b9c1340ea7b2c65 |
| scripts/review_gate.py | 51eef9ee7de1478eb41d3368bb5bc2cea78b44ee2047671c1849a131b3195bdf |
| tests/test_review_gate.py | 1a83aff5454af7aa09d120168a313e6f9acf2d2b9ad248f4945e8395511df9df |
| templates/review-sample.json | f266fd4a5ce7ae1d6b741eeb44519c2fff697356f641064a021c2e5df1ceec32 |
| examples/audit_events.py | b094a8bb5ba7fb93a6874765867bd21074d183dfd8b7e783b2b825c8e488c823 |
| tests/test_audit_events.py | a83e1c4e7589de0c5249d6c5d4eb7680c5b88dd487ae83be61899aeace0c40cf |

## Testes observados

- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_review_gate.py' -v`: **21/21 aprovados**.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_audit_events.py' -v`: **27/27 aprovados**.
- Verificação adicional de seis casos de propriedades de validação de metadados sobre cópias em memória de `templates/review-sample.json`; resultados abaixo. Nenhum arquivo de módulo alterado pelo revisor.

## Achados confirmados (gate local de metadados, não aplicação real)

| ID | Gravidade e confiança | Evidência independente | Impacto | Correção recomendada e teste |
|---|---|---|---|---|
| CORE-REV-01 | Média, alta confiança | Controle sintético com `applicable=false`, justificativa textual e estado `failed` retornou `approved_in_scope`. Loop de controles linhas 111–124 ignora o estado ao tratar não aplicável. | Aprova metadados contraditórios, contrariando a política de que N/A não substitui falha. | Exigir estado explícito `not_applicable` e ausência de falha; contradição com `failed` deve bloquear. Teste de regressão e N/A válido fundamentado. |
| CORE-REV-02 | Média, alta confiança | Controle vinculado somente ao teste positivo T1, com negativos T2 e falha T3 órfãos; resultado `approved_in_scope`. Linhas 127–134 e 166–170. | Categorias de regressão exigidas podem estar desconectadas de qualquer controle aplicável. | Exigir que testes obrigatórios estejam associados a controles aplicáveis ou a verificações transversais declaradas; verificar categorias esperadas por risco, sem supor que todo controle exige todas categorias. |
| CORE-REV-03 | Baixa, alta confiança | Teste opcional T4 sem estado nem evidência retorna `approved_in_scope`, linhas 100–110. | Falta distinguir não executado de metadado inválido; não confundir com falha obrigatória. | Exigir estado explícito do teste opcional; documentar que `not_run` é aceitável apenas quando não obrigatório, com motivo e escopo. |
| CORE-REV-04 | Média, alta confiança | Achado médio pendente recebeu exceção sintética com dono, motivo, compensação e validade, sem autorização ou reavaliação; gate aprovou. Linhas 154–165. | Metadado incompleto contraria requisitos de exceções, sem marcação de classe não dispensável. | Exigir referência de aprovação pelo responsável e prazo/critério de reavaliação; proibir aceite para segredo exposto, falha de isolamento e integridade financeira quando indicados. Garantir que só riscos baixos/médios não bloqueantes sejam aceitos. |
| CORE-REV-05 | Média, alta confiança | Achado alto marcado verificado, com referência textual e versão, mas sem nenhum teste ligado ao achado, retornou `approved_in_scope`. Linhas 148–151. | Gate aceita fechamento de risco alto sem vínculo a uma regressão; o revisor manual ainda pode identificar a lacuna. | Exigir testes de regressão associados e verificação independente atual. Se teste não se aplica, justificar com evidência alternativa revisada; nunca afirmar que metadado atesta conteúdo real. |
| CORE-REV-06 | Baixa, alta confiança | Achado com gravidade malformada como lista vazia causou `TypeError` ao chamar a função `evaluate`, linha 137. | A CLI intercepta e retorna indeterminado, mas consumidores diretos obtêm erro em vez da decisão estruturada. | Guardar tipos antes de pertencimento a conjuntos; testes com tipos list/dict/null. |

**Coerência de templates:** `templates/finding.json` usa `evidence_reference` e `test`; o gate espera `evidence_ref`, `version` e, após recomendação, `test_ids`. A matriz CSV também usa `control_id` e `applicability`, enquanto o gate usa `id`, `applicable`. Não há conversão implícita. Documentar transformação/mapeamento, sem inventar evidências. Na versão em construção, README e checklist de identidade ainda não existiam; conferir os links novamente na embalagem final.

## Auditoria sintética

O exemplo rejeita entradas fora de tipos permitidos e dados livres, limita telemetria opcional a evento de saúde e executa alteração fictícia e registro de auditoria em uma mesma transação SQLite; testes de falha do banco, duplicidade e rollback passaram. A implementação declara que UUID não prova semântica ou autorização, que entrega opcional não prova durabilidade remota e que SQLite local não equivale a log imutável ou efeitos distribuídos. Não identifiquei defeito alto/crítico no escopo didático revisado. Não avaliei infraestrutura real, ligação do evento a identidade real, disponibilidade, coleta distribuída, SIEM, retenção nem armazenamento de produção.

## Parecer

**Core: requer correções de coerência de metadados e reavaliação antes da aprovação do gate do pacote.** Nenhum achado alto/crítico confirmado no código sintético revisado, mas os casos positivos de aprovação contraditória não devem permanecer como sucesso. **Auditoria:** aprovada como exemplo didático local, dentro das limitações acima. Em ambos, testes verdes não atestam proteção real. Evidências e resultados precisam ser vinculados à versão efetivamente revisada após qualquer alteração.

## Reavaliação independente após correção do implementador

**Artefatos corrigidos/revisados (SHA-256):**

- scripts/review_gate.py: c96fa45ed0a75257f9a758b8db452da0a5195a023d102aa862d4aa6b9a1b804b
- tests/test_review_gate.py: d0e80eb4dc5523e4445b7df2525e44f5843a325425f7f5363d75a00bde771657
- scripts/check_scope.py: afd2fb1b86fb348e901179822bee3a723531d9defdf8d984670256aab5e08385
- tests/test_check_scope.py: 89f67f1e177eb7996d372dde63bebd01fbcf6a99f23097301fe8ec73a8604c39

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_review_gate.py' -v`: **28/28 aprovados**, incluindo regressões novas. Os seis casos adicionais reexecutados independentemente confirmaram:

| ID | Resultado após correção | Estado |
|---|---|---|
| CORE-REV-01 | blocked | verificado |
| CORE-REV-02 | indeterminate | verificado |
| CORE-REV-03 | indeterminate | verificado |
| CORE-REV-04 | indeterminate | verificado |
| CORE-REV-05 | blocked | verificado |
| CORE-REV-06 | indeterminate, sem exceção Python | verificado |

A correção não torna metadados evidência autenticada. A declaração de aplicabilidade, não dispensabilidade e identidade do revisor ainda requer revisão humana/independente do conteúdo. A relação teste/controle é estrutural, não uma comprovação de relevância semântica. O gate avaliado passa no escopo sintético de seu contrato documentado; aprovação de um projeto real continua condicionada a escopo, cobertura e evidências verificadas.

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_check_scope.py' -v`: **13/13 aprovados**. Casos adicionais: registro base aceito, conflito exato entre alvos permitido/excluído rejeitado; porém um rótulo textual explícito `allowed_targets=["production"]`, ambiente `local`, e exclusão somente `third-party` retornou `declared_active_scope`; ausência das duas exclusões reservadas também foi aceita.

- **SCOPE-REV-01 (baixa, confiança alta, confirmado):** inconsistência de validação de metadado explícito de escopo. O script não executa teste nem concede autorização (limite documentado), mas não rejeita o rótulo de produção no próprio campo de alvos permitido. Recomenda-se declarar os dois rótulos reservados no esquema, exigir ambos nas exclusões e rejeitar rótulos reservados nos permitidos, sem alegar verificação semântica de destinos. Permanecem necessárias autorização real e confirmação de destino pelo operador. Comunicado ao arquiteto; correção/reteste ainda pendente nesta revisão.

**Parecer atualizado:** correções do gate verificadas para os seis achados originais; auditoria sintética anteriormente aprovada; verificador de escopo com ressalva SCOPE-REV-01 até correção e reexecução. Nenhuma falha alta/crítica confirmada dentro deste escopo didático.

## Reavaliação de escopo e revisão de utilitários do pacote

**Versão observada (SHA-256):**

- scripts/check_scope.py: 28c6cbe2e3f78b6fc572304da12acbf455ca8854bf4efa2c5c5bcfa1785dc130
- tests/test_check_scope.py: b314368259ac20a98cb5794f88b8d86f66592035c792969045bd21c9c07d86f7
- scripts/validate_package.py: 91865d3701d104e34ef06108fd4ab6f7845f955d7297794a346bcdfee9e198f2
- tests/test_validate_package.py: fb4829d2ee9f1d10d3e1a7bf4a13a0ac7fe591c46a04ac08ea63c2c97cc45cff
- scripts/control_catalog.py: 33583e716fa3bc053107224ad3c251ee1c3215bf7ef0883e5f45b06a64efe8b2

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_check_scope.py' -v`: **15/15**. Caso legítimo preservado. Rótulos reservados `production` e `third-party` na lista de permissão, com espaços/maiúsculas, e ausência das duas exclusões obrigatórias agora retornam `incomplete`. **SCOPE-REV-01 verificado.**

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_validate_package.py' -v`: **7/7**. Execução no pacote em construção em `python scripts/validate_package.py` encontrou 79 arquivos, 116 destinos e somente a ausência de README.md (arquivo ainda em construção e link correspondente). Repetir validação após embalagem. `python scripts/control_catalog.py` produziu 118 registros (119 linhas com cabeçalho), 11 grupos, sem resumo vazio e com estados exclusivamente `to_assess` e `not_project_tested`; não são 118 controles implementados em um projeto real.

### Achados adicionais

- **CAT-REV-01** (média; confiança alta; confirmado): `scripts/control_catalog.py`, função `build`, admite que a pasta `policies/` seja um link simbólico para outra pasta. A leitura de filho regular através desse diretório não é rejeitada por `path.is_symlink()`, que só observa o último componente. Uma fixture temporária, criada pelo revisor, continha dois diretórios irmãos; uma política artificial fora da raiz do pacote foi lida e incluída no índice por meio de uma pasta simbólica. Nenhum arquivo real/externo à fixture foi acessado. Impacto: leitura fora da raiz declarada e divulgação involuntária de conteúdo de documentos se um pacote fornecido contiver elo semelhante. Recomenda-se rejeitar diretórios `policies`/`runbooks` simbólicos e verificar que cada `path.resolve()` permanece dentro da raiz antes de abrir; acrescentar teste de regressão e caso normal.
- **PKG-REV-01** (baixa; confiança alta; confirmado): `scripts/validate_package.py` analisa links Markdown inline simples. A forma com referência definida como `[x]: arquivo-ausente.md` não é contada; um link inline com título opcional foi interpretado como nome de arquivo contendo o título e rejeitado. Nas fixtures temporárias, obteve-se `ok` para referência ausente e `failed` para título válido. Não encontrei links desses formatos nos Markdown atuais do pacote usando busca textual. Recomenda-se declarar explicitamente o subconjunto de sintaxe (inline sem título, não verifica âncora ou referência) ou suportar os casos com testes. Não alegar verificação completa da gramática Markdown.

Nenhuma alteração de código realizada pelo revisor. Nenhuma ação em produção, rede ou terceiros. Resultados encaminhados ao arquiteto para correção e verificação.

## Reavaliação do catálogo e revisão do inventário/cache web

**SHA-256 observado:**

- scripts/control_catalog.py: f33b20e2d171740e8a1d75ad5abb4ad1d7fd0affbe8c089d1f4d8eca8bb60cab
- tests/test_control_catalog.py: 5093aeb7f5aee2044b122bef65309c85b5a86cd98fb9f390099c6f4b30ecd8ee
- scripts/check_inventory.py: 204cc189760f39efba25eb7e605e24f56bd4b019b3a0a9db7a8206d072e143d6
- tests/test_check_inventory.py: 3f0fcea0cfe328fd75c86a6859ca29cf56ed94f898db457121c4d1bb5d28efaf
- examples/web-policy.mjs: f7f12982565b7625127a5b5a5416c4a87b4cd8fadc940707577e8cf1d70f0db3
- tests/web-policy.test.mjs: e1d5bd6f5c3c980d412c4333e34c90f983e710e55a27b6d7f58bcc7162a8af4c
- scripts/validate_package.py: 43e6e6871aa5f0fa21b2bb5b0eb567920a988de3f290c9dba62a0a86877f1d2c

**Catálogo:** `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_control_catalog.py' -v`: 4/4 aprovados. Fixture independente anterior, com diretório simbólico para outro diretório temporário, agora rejeitada. **CAT-REV-01 verificado.** Catálogo real: 143 IDs distintos (25 WEB, 118 demais), nenhum resumo vazio; todos os estados exclusivamente `to_assess/not_project_tested`. Não são controles verificados em um projeto real. **PKG-REV-01:** contrato do validador agora explicitamente limitado ao formato de links inline simples sem título; sem falsa alegação de suporte integral à sintaxe Markdown. Aceitável para os documentos atuais, com limitação documentada.

**Inventário:** `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_check_inventory.py' -v`: 14/14 aprovados. Três verificações adicionais com alterações de metadados em cópias do inventário exclusivamente sintético resultaram em `declaration_complete`:

| ID | Gravidade/confiança | Inconsistência | Correção/teste |
|---|---|---|---|
| INV-REV-01 | baixa/alta | Operação financeira O3 ficou com `stores=[]`, sem justificativa, e foi aceita; o próprio comentário requer explicação de ausência de armazenamento. | Exigir `no_store_reason` para operação com lista vazia, inclusive a O1 pública da amostra; documentação e teste de regressão. Para operação financeira, a justificativa deve identificar onde ocorrerá persistência ou finalidade exclusivamente de leitura/encaminhamento; confirmar semanticamente em revisão independente. |
| INV-REV-02 | baixa/alta | Operação O2 de escopo protegido foi marcada `tenant_scoped=false` enquanto manteve a declaração `tenant_binding_ref`; resultado aceito. | Rejeitar contraditório vínculo de tenant em operação sem escopo; exigir justificativa de ausência de escopo para operação protegida, por exemplo administração global expressamente autorizada. Testar ambos. |
| INV-REV-03 | baixa/alta | Fluxo F2 da operação do componente `site` passou a declarar zona de destino diferente da zona de confiança do componente mapeado; resultado aceito. | Exigir consistência entre o destino e a zona do componente, ou justificar explicitamente ponto de fronteira alternativo em arquitetura com etapas. Não afirmar que a correspondência de nomes prova isolamento ou cobertura. |

Os achados são limites de verificação de metadados, não vulnerabilidades demonstradas em aplicação real. O script documenta que não deriva rotas nem verifica controles reais. Encaminhados ao arquiteto.

**Exemplo Node:** `node --test tests/web-policy.test.mjs`: 8/8 aprovados, incluindo enumeração das 128 combinações booleanas (somente todos os flags explicitamente falsos autorizam cache público dentro das demais condições). Revisão verificou uso de propriedades próprias, método GET/HEAD, status 200 numérico, classificação pública explícita, flags negativos, objetos retornados independentes e conteúdo não refletido. Exemplo defensivo de política de cabeçalho sobre metadados internos confiáveis; não prova autenticação, conteúdo real da resposta, eficácia de CDN ou eliminação de cache legado. Nenhum defeito alto/crítico confirmado nesse escopo.

**Parecer atualizado:** catálogo, verificador de escopo, gate e exemplos auditados aprovados nos contratos sintéticos documentados; inventário com três ressalvas de coerência de declaração até correção/decisão explícita. Nenhum uso de dados reais ou rede; nenhum arquivo de implementação editado pelo revisor.

## Reavaliação do inventário e da compatibilidade de templates

**SHA-256:** scripts/check_inventory.py `2ffb445930f4a7f4bfa959020adb60be009643636c908082fb8b49a973e630c5`; tests/test_check_inventory.py `b049ceee85981fca8acae895896ab70f7d38600e03ca5c9bf12bb812dd9bde30`.

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_check_inventory.py' -v`: **19/19** aprovados. Reexecução independente dos três casos anteriores em cópias do inventário de amostra:

- INV-REV-01: operação financeira com armazenamento vazio, sem justificativa → incomplete, **verificado**.
- INV-REV-02: operação protegida não-tenant com vínculo tenant contraditório → incomplete, **verificado**.
- INV-REV-03: destino de fluxo divergente da zona sem justificativa → incomplete, **verificado**.

A navegação em SKILL.md/README.md agora distingue inventário amplo (documentação) e inventário web estruturado (verificador automatizado), orientando o uso de esquemas separados e exemplo. Corrige a primeira dificuldade observada no piloto.

**TEMPLATE-REV-01** (baixa, confiança alta, confirmado): apesar das melhorias de instrução e estrutura, `templates/finding.json` ainda usa `evidence_reference`, enquanto o gate espera `evidence_ref` para achado verificado. Testei um achado fictício derivado do template com versão e teste atual preenchidos: resultado indeterminado ("correção não demonstrada"). Após cópia explícita de `evidence_reference` para `evidence_ref`, o registro sintético completo passou o gate. A recusa é segura, mas a conversão não está explícita no guia de integração. Recomendo alinhar nome do campo ou documentar o mapeamento e testar o caminho com o template; comunicado ao arquiteto.

Hashes observados nesta revisão: templates/finding.json `886627f579b3ebd224e6c6ed00614e3ee48a58ef2d0d6c5ecf6d00b60e3a0502`; templates/review-template.json `21920c70e6ba16e940db1676a08057a40c0f6ee81177718d0271e960d7995763`; references/review-gates.md `868406427540daad399b5aa4ded8757f6b480de181400f8a1aae27b161fd7347`.

**Parecer:** três achados do inventário verificados; integração de templates substancialmente melhorada, com uma ressalva de nomenclatura. Nenhum teste em ambiente real. Veja [revisão do piloto](review-pilot.md) para o parecer independente da correção prospectiva.

## Verificação final independente dos utilitários e integração

Data UTC: 2026-12-24. Revisão exclusivamente local de exemplos fornecidos pela skill, sem executar código de projeto desconhecido, instalar dependências ou acessar rede/dados reais.

**SHA-256 observado:**
- scripts/review_gate.py: da8fe2619ec0ace004e5f8cff2dd29abb99fdd03e7c1535f3b8d27d643642e90
- scripts/summarize_scan.py: b21f64edaa9c9fce88de0b6773e8fc28aa24660b2fb97d6a85e652f775b2c157
- scripts/verify_all.py: f412dea51083bd085df4164d0255664212c39a7bcb502a7f3b9b20fbfd2fe297
- templates/finding.json: e1b3682aa34de2152722c9534ee2d41ad9d92f37e8d6c0f8429b13d9bbd2b351
- tests/test_metadata_robustness.py: 86ac2cf9a11933c8939c77579f6d9b1cebfe3771338bbb7e53db2359356d6c42
- tests/test_review_gate.py: d67b44b18ec8ac0746fbc30c59703b53a412e8d9fec60ec434564a980bc728d1
- README.md na versão revisada: 76258588270fa0b86714d88362b321e54c941ac378ecfe220353577b75fab420

**Execução independente:** `python -B scripts/verify_all.py` retornou 0, sem grupos falhos: 311 testes Python do pacote, 15 testes do piloto, 8 testes Node (todos aprovados). Validação de estrutura passou, amostra web declarou inventário completo e amostra fictícia de review retornou aprovação no escopo. Não se confundem testes de unidade e proteção real. A execução apenas chama caminhos fixos de exemplos/testes da skill, sem argumentos de repositório externo e sem instalar dependências; o ambiente dos subprocessos é reduzido. O operador ainda deve usar uma cópia íntegra e confiável do pacote, intérpretes conhecidos e ambiente local autorizado.

**TEMPLATE-REV-01:** reexecução de um registro de achado sintético derivado diretamente de templates/finding.json, com referência de evidência, versão e teste atual preenchidos, retornou `approved_in_scope` no gate fictício, sem mapeamento manual de campo. **Verificado.** O campo se chama agora `evidence_ref`.

**Leitura limitada de JSON:** caso regular de fixture carregou corretamente. Link simbólico final, FIFO e diretório artificiais foram rejeitados. O leitor limita tamanho a 512 KiB, usa lstat/open/fstat e recusa troca detectada de inode. O escopo documentado pressupõe ancestrais confiáveis, estáveis e POSIX com flags suportadas; não é isolamento de filesystem ou análise semântica de conteúdo.

**Resumo de scanner:** formatos suportados são subconjuntos de SARIF 2.1.0 e metadados npm audit v2. O módulo não realiza varredura, não ecoa textos, nomes de pacote nem caminhos, e o resultado válido é sempre `review_required`. Zero resultados não é segurança; o validador não comprova completude do relatório, execução real, aplicabilidade, atualização de advisories nem autenticidade. Testes executados no conjunto final.

**Piloto empacotado:** `python -B scripts/review_gate.py checkpoints/pilot-evidence/gate-final.json` retornou `approved_in_scope`, sem bloqueadores/pendências no registro, 10 controles, 3 categorias de evidência, 2 achados. O arquiteto registrou esta revisão independente e a versão da fonte permanece a observada em [review-pilot.md](review-pilot.md). Decisão exclusivamente sobre propriedades verificadas da fixture fictícia em memória.

**README:** todos os caminhos dos comandos revisados resolvem. O modelo de escopo em branco retorna 1 (pendências esperadas) e check_config --help retorna 0. Os exemplos de upload, orçamento, ledger, alçada, auditoria e restauração executaram localmente, todos código de saída 0. **DOC-REV-01 (baixa, confiança alta):** comandos diretos de identity_access.py e recovery_workflow.py somente carregam as definições de módulo e saem 0 sem saída, portanto não demonstram comportamento. Recomenda-se indicar os comandos unittest específicos desses dois laboratórios, ou adicionar demonstração explícita. Divergência documental de versão mínima Node (README 20+, comentário do módulo 22+) também comunicada para alinhamento. A versão instalada foi a única versão efetivamente testada. Não são falhas de segurança.

**Parecer final no escopo revisado:** sem bloqueio alto/crítico conhecido nos módulos revisados ou regressões anteriores em aberto; as ressalvas de semântica, arquitetura real, integridade do pacote e ambiente permanecem. Todas as verificações são sintéticas, locais e não equivalem a autorização, certificação ou garantias de segurança.

## Verificação de integridade do pacote, CI estática e laboratório web

**SHA-256 observado:**
- scripts/verify_manifest.py: 3d1e5848d2b4a3b524d57ca213f2c5105c8512701f4127a2ed0b6d30888775a3
- tests/test_verify_manifest.py: 7f59c02a0e91265a3e909fff521a2e081359bd3a10fab91bb249054d2c49999f
- examples/ci-security.yml.example: 70863517d71d720104f6f8c6561771c552de61576be83b4c7478be0714d7e3b6
- README.md: 6d97ccb05327d1f33ad5cb5a15b91c5fd36349302cb5c53a5af9f9419f99d155
- examples/web-handler.mjs: bc1d4cb87035b34c7c791939d615ca9a1049a568632b6a44d23e35890e8c47b5
- tests/web-handler.test.mjs: 3a054390a61068a62f09fe2fc0ee29e75e090f0cd9b28be38ce0325246e7908f

**Integridade:** `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_verify_manifest.py' -v` — 8/8 aprovados. Fixtures locais adicionais: arquivo regular correto aceito, link simbólico para diretório irmão, FIFO extra e entrada absoluta rejeitados, sem leitura de conteúdo fora da raiz da fixture. A verificação confere hashes do pacote recebido; não é assinatura, não autentica origem e não garante segurança de conteúdo. Pressupõe árvore local confiável e estática durante a leitura, sem afirmação de resistência a alteração concorrente. **MANIFEST-REV-01** (baixa, confiança alta, confirmado): exceção de caches Python acontece antes da checagem de tipo; um link simbólico artificial chamado __pycache__ é ignorado e retorna ok. Sem leitura externa observada, mas os caches não fazem parte do conjunto verificado e podem conter material executável. Recomenda-se rejeitar links antes de tratar caches, excluir caches/bytecode do arquivo de entrega e informar essa limitação; enviado ao arquiteto.

**CI:** parse estático YAML com PyYAML instalado no ambiente, sem executar o workflow ou instalar dependência. Confirmados permissions.contents=read, timeout-minutes=10, checkout vinculado por SHA de 40 caracteres (forma estática; não verificada origem na rede), persist-credentials:false, comando fixo de verificação do pacote. Nenhum workflow foi publicado ou executado. Runner gerenciado tem rede por padrão; o exemplo não comprova isolamento de egress.

**DOC-REV-01:** comandos README agora executam suites reais; `python -B -m unittest discover -s tests -p test_identity_access.py -v` → 35/35 e `python -B -m unittest discover -s tests -p test_recovery_workflow.py -v` → 27/27. Requisito Node 22+ alinhado com o comentário do laboratório. **Verificado.**

**Web-handler:** `node --test tests/web-handler.test.mjs` → 18/18 aprovados. Revisei contrato de adapter confiável para sessão e contexto, regras de origem para mutação via autenticação cookie, autorização por ação e tenant, rejeição de campos extras, projeção de dados, revalidação de leitura e obrigação de revalidação no ponto de efeito do adapter de escrita, cabeçalhos private/no-store, erros sanitizados e estados indeterminados sem retry automático. A fixture implementa decisão/efeito em etapa síncrona local; o contrato do adapter de produção deve assegurar equivalência transacional, autenticação, parsing, cabeçalhos efetivos e demais controles. Não há servidor HTTP, verificação real de cookies, implementação geral de CSRF, persistência, teste de rede ou deploy. Nenhum defeito alto/crítico confirmado no escopo do laboratório.

**Parecer:** CI estática, README corrigido e laboratório web verificados. Manifesto passou testes dentro do escopo local, com ressalva de caches/symlinks em aberto até correção ou aceitação explícita. Nenhuma execução externa.

## Reavaliação do manifesto, seletor de controles e fronteira FastAPI opcional

**SHA-256 observado:**
- examples/fastapi_boundary.py: 8beb712c09a863f06d2793c40cce8aa8dd773ac7bbbe602055cf630707cfec2c
- optional_tests/test_fastapi_boundary.py: 8abbd306d5f3db5b40f4ff1948a8b90d510df17540ec64e3e701b47457e30bc8
- references/fastapi-lab.md: ada52b1c9b976ce2ad727fee1cb9d180030336091f93b40a1df885f89a6ab06a
- scripts/verify_manifest.py: 95d6f853e439a39203994629d22b56872147c8faf4f0d43d1cc0881299396b1f
- tests/test_verify_manifest.py: 8800fefb90e89ed54f45520601ebfe43f68f79a24aa2ebccfe7cedba11652d01
- scripts/select_controls.py: 9488e6ccd6777a06fba48aea3202e57ea340471c85820189b795fc0054124c23
- tests/test_select_controls.py: 57751a201581a00d076a372d36248ab72073b0edc2185da896f3b07a53f80a17
- scripts/verify_all.py: ab7bda6f0f608461d971321c99801946b7fecc8aa4c842d804f2433e622265e2

**MANIFEST-REV-01:** `python -B -m unittest discover -s tests -p test_verify_manifest.py -v` → 9/9 aprovados. Fixture independente de pasta simbólica chamada __pycache__, direcionada a diretório irmão temporário, agora retornou failed. **Verificado.** Caches/bytecode normais permanecem fora do conjunto verificado por contrato, e o manifesto não é assinatura.

**Seletor de revisão:** `python -B -m unittest discover -s tests -p test_select_controls.py -v` → 6/6. Para todos os perfis e features admissíveis, verificação adicional confirmou preservação dos 143 controles, classificação de aplicabilidade exclusivamente to_assess e status exclusivamente not_tested. Prioridade não equivale a dispensa, aplicabilidade final ou aprovação.

**Node:** inspecionei plano fixo produzido por verify_all, agora inclui ambos arquivos web-policy e web-handler. `node --test tests/web-policy.test.mjs tests/web-handler.test.mjs` → 26/26 aprovados.

**FastAPI opcional:** `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s optional_tests -p test_fastapi_boundary.py -v` → 17/17 aprovados, TestClient in-process, nenhuma porta aberta, rede, instalação ou credencial real. Versões confirmadas: FastAPI 0.141.1, Starlette 1.6.0, httpx 0.28.1, Pydantic 2.13.4, AnyIO 4.14.2. O aviso de depreciação de Starlette sobre httpx/TestClient corresponde à documentação do laboratório. Não foi feita recomendação de instalar pacotes nem atestada segurança das dependências em produção.

A criação padrão sem resolver real nega as rotas protegidas, embora o mecanismo de cabeçalho fictício X-Lab-Session usado nos testes resolva identidades apenas por fixture. Regras de papel, objeto e tenant são explícitas, dependência de identidade é revalidada no ponto de mutação e antes de enviar documento existente, schema e projeção são restritos, middleware impõe no-store, erros não ecoam detalhes, operação duplicada de revisão conflita, falha após commit retorna resultado desconhecido. Limitações declaradas: mecanismo real de autenticação, CSRF completo, limites de body e parsing, observabilidade, concorrência distribuída, proxy/CDN, persistência, deploy e dependências de produção não avaliados.

**ASGI-REV-01** (baixa; confiança alta; confirmado): na função read_document, o ramo de documento ausente retorna 404 antes da revalidação de identidade. Uma fixture adicional in-process, com revogação controlada durante leitura, devolveu 401 AUTH_REQUIRED para documento existente e 404 NOT_FOUND para documento ausente, ambos private/no-store. Nenhum conteúdo de documento foi revelado, mas a diferença contradiz a expectativa mais conservadora de não expor estado do objeto após revogação, ainda que o ator estivesse autorizado no início do pedido. Recomenda-se realizar a revalidação antes de decidir qualquer resposta 404 dependente do objeto e testar o par de casos. Não é demonstração de exposição entre tenants nem falha em aplicação real. Encaminhado ao arquiteto.

**Parecer:** verificação do manifesto corrigido, fechamento de priorização sem aprovação indevida, runner Node e testes FastAPI concluídos dentro do escopo sintético. Sem falha alta/crítica confirmada; ressalva ASGI-REV-01 até correção/revisão.

## Reavaliação final da fronteira web e das fichas comparativas

**SHA-256 observado:**
- examples/fastapi_boundary.py: d933a5859b2bd17936b7e4361b472f2d351bad7c7ee8ef1e902de55be7ca64c2
- optional_tests/test_fastapi_boundary.py: 5f813848a7b5d7eada9d1833ff4d4317ce3c1c438e7f3d2bbee3f9624e2a2ceb
- examples/web-handler.mjs: 42c8ab92707c1ea362180b1ab5d498085e3d5934da03e13dea915677826a5f6b
- tests/web-handler.test.mjs: 5513db43ad5d9a22b373a35f97d480a7090c6290be1622193576d3f6af772559
- references/comparative-evaluation.md: d5bc7b6873d43ee5b65f7626ccb7aa2b890dc46faf6ea2ac4f8439123e801f68
- checkpoints/comparative-evidence/review-cases.json: c92fdc5c4104a10370d6752fd16a9c7f113f7eb44cceb39c336c00acdd8010ec
- checkpoints/comparative-evidence/scoring.json: 6b2490c331a8499207b23c3838dea7c71f56b0ad0ec4dc6cbcddca15c490f0bc
- checkpoints/comparative-evidence/cards-review.json: 832ed0c291f02b84bf6569164965e9436a5201aa42e157ac90de090afa718e59
- checkpoints/comparative-evidence/comparison.json: b027cac59179eaf8ed29b627f2c075ce16e7e1c71cb14f213cd9f0fc6fb8d3c2

**ASGI-REV-01:** correção revisada. `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s optional_tests -p 'test_fastapi_boundary.py' -v` → **18/18 aprovados**. Reexecução independente do par de fixtures in-process, com revogação controlada durante leitura, devolveu resposta idêntica **401 AUTH_REQUIRED, private/no-store** tanto ao documento existente quanto ao ausente. **Verificado no escopo local.** O laboratório Node recebeu regra correspondente, `node --test tests/web-policy.test.mjs tests/web-handler.test.mjs` → **27/27 aprovados**. Nenhuma porta, rede, dado/credencial real, aplicação de terceiros, teste de carga ou deploy; contrato de identidade/adapters reais continua fora do escopo.

**Fichas de avaliação comparativa:** recalculadas independentemente a partir dos JSON de expectativas e respostas. O conjunto de oito IDs coincide; **8/8 classificações correspondentes, 8/8 com ao menos um controle esperado e 8/8 com razão, recomendação e critério de regressão preenchidos**. A classificação de C07 (nenhuma discrepância observada naquele contrato) e C08 (inconclusivo) permanece distinta de aprovação e de falha. O documento comparativo afirma de maneira inequívoca que as referências públicas de treinamento não foram baixadas, executadas ou auditadas, que as fichas são premissas explícitas fictícias, que o resultado não mede taxa de detecção de vulnerabilidades, sensibilidade de scanner ou rendimento em código desconhecido, e que a contagem não é somada aos testes executáveis. Não reconstituí histórico temporal da chave de correção nem fiz verificação externa da fonte pública nesta revisão; avaliei a consistência dos artefatos locais fornecidos e das limitações declaradas.

**Parecer final desta revisão:** nenhuma ressalva de implementação anterior pendente nos módulos revisados, dentro dos contratos sintéticos e versões identificadas. Mantêm-se limites de dados/contexto fictícios, ausência de verificação de segurança de projeto real, autenticidade não garantida por hashes, e nenhuma autoridade de deploy/conformidade.
