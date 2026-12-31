# V2 — revisão independente das ferramentas de rastreabilidade e segurança de execução

Escopo: código do próprio pacote, declarações artificiais em memória, árvore temporária de teste criada localmente, testes de unidade e execução de laboratórios sintéticos. Não foram usados repositórios externos, tráfego, rede, host real, Docker, systemctl, execução de templates de runtime, configuração de infraestrutura ou dados/credenciais reais. O revisor não alterou os códigos examinados.

## Artefatos observados (SHA-256)

- scripts/lab_coverage.py: 1243e6bc64868a36a07d2245551dbe216e7320701b16cc7f0b39084c3af2de17
- scripts/verify_offline.py: 694588c1a5632213de4351339ed62aa324507efd8b45ba784ba398eb7eca1173
- scripts/check_runtime_examples.py: 66355763b507723135e4dc800a6b8549a3f3e9b2c8695cbed26daaf3e1370f6c
- tests/test_lab_coverage.py: 91e9a3dda7c76b0d40e2c358bf3bcff678f2707ea66dc6b33587ff452cc120f4
- tests/test_verify_offline.py: 3454e5483b547018e048b630776f1c2569c088018c99268415921b66f1c661a4
- tests/test_runtime_examples.py: 8406a1f853e81d1871f81a0494653c40440342b012ae82b820bab0b9485d9650
- references/lab-coverage-guide.md: 53e958ddd9b86ba7cb97b789bd272d104ce950735ef51d32b03ca6be0a2a837f
- references/runtime-hardening-examples.md: 8e3e1cac4197fe8d77ddb569dd64cb7d189dce1b2e7cedbec902c565c5b28f0a
- templates/systemd-web.service.example: 701095cea13cc18c3c36473e195845da9136723d513bff6f0304c34cfc477b1d
- templates/compose-web.json.example: 0b3bb90da4305aac37e66c09f928891d20abe0152abe36e4149f821c9931e26d

## Execuções independentes

- `python -B -m unittest discover -s tests -p test_lab_coverage.py -v` → **5/5 aprovados**.
- `python -B -m unittest discover -s tests -p test_verify_offline.py -v` → **2/2 aprovados**.
- `python -B -m unittest discover -s tests -p test_runtime_examples.py -v` → **6/6 aprovados**.
- `python -B scripts/lab_coverage.py` produziu CSV que corresponde byte a byte ao arquivo de referência observado: 159 controles, 70 com referência de laboratório **parcial** e 89 sem referência executável específica afirmada. Todos os 159 estados de projeto são not_project_tested. Não é porcentagem de segurança nem evidência de execução ou relevância semântica do teste. A AST encontra classes/métodos declarados; não prova que são testes descobertos nem executados (limite adequado ao tipo de ferramenta).
- `python -B scripts/check_runtime_examples.py` → declared_examples_match na fixture empacotada, sem executar suas configurações.
- `python -B scripts/verify_offline.py --with-fastapi` → **583/583 testes aprovados**, zero eventos de rede bloqueados observados, saída 0. Aviso de depreciação TestClient/httpx observado. Teste adicional em processo independente registrou Guard como audit hook e enviou dois eventos artificiais via sys.audit, não criou sockets; ambos foram recusados, contador 2, argumento sintético não refletido. Evento comum não foi bloqueado. O resultado de execução é observação dos eventos auditados por CPython naquele processo; não garante isolamento OS, tráfego de bibliotecas nativas ou subprocessos, não é sandbox e não cobre Node. A documentação informa essa distinção.

## Achados demonstrados em fixtures locais

| ID | Gravidade/confiança | Evidência | Recomendação |
|---|---|---|---|
| TOOL-REV-01A | média/alta | Função lab_coverage.test_ids percorre tests/ simbólico quando o último componente é arquivo regular; fixture temporária com diretório irmão forneceu método AST que foi lido fora da raiz de pacote declarada. | Recusar diretório simbólico, exigir caminho resolvido dentro de raiz e arquivo regular, impor limite de tamanho antes de ler (FIFO não deve ser aberto). Testar symlink de pai, como no catálogo. Não foi lido conteúdo real externo à fixture. |
| TOOL-REV-01B | baixa/alta | build_rows recebeu lista malformada em vez de dicionário mapping e lançou AttributeError não capturado pela CLI. Catálogo vazio também gera indexação posterior sem tratamento. | Validar tipos, catálogo não vazio, IDs/referências e mapping, recusar entradas inconsistentes com resultado estável e sem traceback. |
| TOOL-REV-02A | média/alta | assess de runtime retornou declared_examples_match para três mutações artificiais: serviço adicional Compose com porta/rede, limites systemd TasksMax/MemoryMax alterados para infinity e ExecStartPre adicional. Nenhuma configuração foi aplicada. | Não usar verificador parcial para alegar que todas amostras continuam inativas/com limites. Para amostras fixas, admitir estrutura/chaves e valores ilustrativos exatos, rejeitar serviços/seções/diretivas adicionais e conferir limites previstos. Alternativamente reduzir a afirmação de status a subconjunto, mas proteger invariantes de não implantação do exemplo. |
| TOOL-REV-02B | baixa/alta | compose.services=[] levou AttributeError dentro da função assess. | Verificação de tipo dos contêineres de dados e decisão incomplete em caso de declaração inválida; teste de regressão. |

**Parecer:** catálogo de cobertura e evidência offline demonstram honestidade de seus limites nas execuções observadas. Os achados são problemas de validação de arquivo/metadados e abrangência do verificador estático, não falhas demonstradas em servidor ou rede. Encaminhados ao arquiteto para correção/revisão. Nenhuma configuração de exemplo foi instalada ou executada.

## Reavaliação após correções e consistência dos catálogos

**SHA-256 observado:**
- scripts/lab_coverage.py: 409d3281910cbda57428c02b29c3887689406221ac64b45a5c629ff5961dc490
- tests/test_lab_coverage.py: 48afcbf8b35e950a3aa06d95fe79dbf756445a805d6cc71f2e691895a688e9ae
- scripts/check_runtime_examples.py: 625643ae3435d8d68760349c51a7e4436287f83636dd757a6cfdbda80caa4a68
- tests/test_runtime_examples.py: cac1c4ee1f5582fac81ef04f34f1750fd64670a8e26d2f1c7e06c7d26447e61f
- scripts/verify_catalogs.py: 1d02ea9fcde1c4e59ae8b6e49f8c840ca3516b6998e991aa0bf94bb00315db90
- tests/test_verify_catalogs.py: 3574d18387861511293b0e454eba2934ec92cce645fd3b7ce45463b7accb2e63

- `python -B -m unittest discover -s tests -p test_lab_coverage.py -v` → **8/8** aprovados.
- `python -B -m unittest discover -s tests -p test_runtime_examples.py -v` → **10/10** aprovados.
- `python -B -m unittest discover -s tests -p test_verify_catalogs.py -v` → **3/3** aprovados.
- `python -B scripts/check_runtime_examples.py` → declared_examples_match nas amostras fixas empacotadas, agora comparadas por estrutura/tipo/valor exatos. `python -B scripts/verify_catalogs.py` → ok, sem inconsistências.

Reverificação das condições anteriores em memória/árvore temporária independente:

- TOOL-REV-01A: diretório-pai tests/ simbólico e FIFO com nome de teste recusados antes da leitura. **Verificado.**
- TOOL-REV-01B: mapeamentos sintéticos malformados e catálogos vazios ou sem campo obrigatório recusados por ValueError. **Verificado.**
- TOOL-REV-02A: perfil conhecido válido preservado, serviço Compose adicional, valores de limite infinity e diretiva adicional de execução recusados. **Verificado.**
- TOOL-REV-02B: services=[] retorna incomplete sem exceção. **Verificado.**
- Comparador de índices: mesma estrutura aceita; referência de política alterada ou estado de projeto falsamente verificado fazem comparação falhar. Não mede semântica nem cobertura real de segurança.

Nota de precisão (baixa): a comparação exata de Compose atualmente ocorre após JSON parser; o decoder padrão aceita nomes de chave repetidos sobrescrevendo o anterior. Para evitar ambiguidade textual em arquivo declarado inativo, recomenda-se usar o carregador JSON estrito e limitado existente também para o Compose e mapeamentos, ou declarar que a comparação é exata somente sobre o objeto parseado. Nenhum efeito de configuração real ou execução de template foi testado.

**Parecer atualizado:** todos quatro achados reproduzidos na versão inicial estão verificados após correção; verificador de consistência passa e detecta discrepâncias estruturais da fixture. Nenhum bloqueio de alta prioridade restante no escopo local. Não constitui configuração efetiva de host, proteção de runtime, rede, atestação de projeto ou certidão.
