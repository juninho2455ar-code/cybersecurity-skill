# Checklist operacional — infraestrutura, segredos e CI/CD

Preencher por ativo, ambiente e commit/versão, sem segredo nem dado real. Consulte [servidor](../policies/server.md), [segredos](../policies/secrets.md), [cadeia de entrega](../policies/supply-chain.md) e [fontes](../references/infrastructure-sources.md).

Data/hora: ___  Ativo e ambiente: ___  Versão/commit: ___  Dono: ___
Autorização de revisão: ___  Exclusões: ___
Inclui host autogerenciado? ___ Containers? ___ CI/CD? ___
Responsabilidades do provedor documentadas? ___

## A. Procedimento
1. Confirmar escopo. Sem projeto, **não preencher como verificado**; testar apenas exemplos sintéticos.
2. Coletar evidência mínima sanitizada pelo dono ou por revisão autorizada. Registrar onde a evidência está protegida, não copiá-la integralmente. Diferenciar configuração, estado efetivo e teste local.
3. Avaliar cada item abaixo. Para não aplicável, justificar tecnicamente a ausência do componente, e não a ausência de acesso ou de ferramenta.
4. Encaminhar contradições, pendências, lacunas e plano de correção ao arquiteto. Usar matriz de risco. Separar implementador do revisor.
5. Validar novamente controles afetados após correção. Em mudanças de acesso, usar staging autorizado e plano de recuperação antes de executar qualquer ação.

### Servidor e nuvem

| ID | Pergunta objetiva | Evidência a solicitar | Bloqueador de aprovação quando pertinente |
|---|---|---|---|
| INF-01 | Inventário coincide com serviços efetivamente expostos? | lista com papéis e revisão do estado efetivo | serviço administrativo desconhecido exposto |
| INF-02 | Entrada/saída e acesso administrativo/de dados restritos nas camadas efetivas? | regras de rede/provedor/runtime, teste sintético aprovado | banco ou controle administrativo desnecessariamente público |
| INF-03 | Acesso privilegiado individual, MFA apropriado e revogação? | IAM sanitizado, teste com conta sintética | acesso administrativo sem proteção exigida |
| INF-04 | Processos e arquivos usam privilégios estritamente necessários? | UID/GID, proprietários, ACLs efetivos | processo não confiável com autoridade global |
| INF-05 | Versões suportadas e patches triados? | inventário, avisos, janela e confirmação de reinício/recuperação | risco crítico confirmado sem mitigação |
| INF-06 | Ambientes usam identidades e dados separados? | mapa de confiança e testes sintéticos | staging capaz de agir sobre produção |
| INF-07 | Limites realmente impostos e alertas? | export do runtime/plano e teste sintético não disruptivo | workload capaz de consumir recursos sem contenção necessária |
| INF-08 | Logs de segurança, relógio, acesso e retenção definidos? | evento sintético correlacionável | ausência de auditoria crítica exigida |
| INF-09 | Restauração e consistência exercitadas? | teste de recuperação, RTO/RPO e integridade | não há recuperação demonstrável de dados críticos |
| INF-10 | Containers sem autoridade excessiva? | execução efetiva, capabilities, volumes, socket | modo privilegiado/socket sensível em workload não confiável |
| INF-11 | Volumes e egress isolados conforme risco? | configuração efetiva e teste entre contextos sintéticos | acesso cruzado confirmado a dado/credencial |
| INF-12 | Mecanismos de isolamento suportados e adequados? | evidência runtime/host e avaliação do modelo de confiança | quebra de fronteira ou controle necessário inexistente |
| INF-13 | Processos de cliente não recebem autoridade da plataforma? | revisão de API/identidade, teste de opções permitidas | usuário comum controla recursos além do escopo autorizado |
| INF-14 | Falhas preservam autorização e integridade? | testes simulados de falha, limites de retry | erro amplia privilégio ou falsifica sucesso |

### Segredos e dados

| ID | Pergunta objetiva | Evidência | Bloqueador possível |
|---|---|---|---|
| SEC-01 | Segredos ausentes de código, builds, log, relatório? | análise redigida com marcador sintético | exposição confirmada não contida |
| SEC-02 | Segredos isolados por consumidor/ambiente? | matriz IAM e teste sintético | privilégio transversal indevido |
| SEC-03 | Canal de distribuição e armazenamento protegidos? | configuração e ACL sem conteúdo de segredo | credencial crítica legível por papel não autorizado |
| SEC-04 | Troca e revogação funcionam sem reusar segredo exposto? | registro de exercício sintético | antigo autenticador de máquina permanece válido após revogação requerida |
| SEC-05 | Criptografia suportada e chaves geridas? | configuração/biblioteca e testes de integração | chave/algoritmo inadequado para fluxo crítico confirmado |
| SEC-06 | Exportação, retenção e minimização autorizadas? | política e teste com dados sintéticos | exportação não autorizada de dado sensível |
| SEC-07 | Auditoria útil sem segredos/dados excessivos? | evento simulado e controle de acesso | valores de segredo presentes em log |
| SEC-08 | Jobs não confiáveis sem segredos/deploy? | configuração de PR, pipeline e IAM | contexto não revisado recebe autoridade de produção |

### Dependências e entrega

| ID | Pergunta objetiva | Evidência | Bloqueador possível |
|---|---|---|---|
| SUP-01 | Manifestos e resolução revisáveis/reproduzíveis? | lockfile e origem | origem de componente sensível não confiável |
| SUP-02 | Componentes identificáveis por artefato? | SBOM/inventário e digest | componentes críticos desconhecidos |
| SUP-03 | Avisos aplicáveis triados com data? | relatório redigido, versão e decisão | vulnerabilidade crítica confirmada sem resposta |
| SUP-04 | Código de instalação/build revisado? | scripts/ações e configuração | execução não revisada em contexto sensível |
| SUP-05 | Contextos de PR e publicação isolados? | jobs, runner, cache, fluxo de artefatos | fluxo não confiável altera release |
| SUP-06 | Permissões/credenciais de CI específicas? | IAM sanitizado, escopo e teste sintético | autoridade de publicação sem controle |
| SUP-07 | Revisões e checks críticos impedem integração? | rule/branch export e teste | alteração crítica sem gate requerido |
| SUP-08 | Dependências de pipeline fixadas e verificadas? | SHA/digest e fonte | referência de ação privilegiada não confiável |
| SUP-09 | Gates reais cobrem regras essenciais? | execução com falha válida/controle positivo | scanner/teste obrigatório ignorado |
| SUP-10 | Release promove artefato de origem verificada? | commit/digest/proveniência | divergência inexplicada de artefato |
| SUP-11 | Migração e reversão exercitadas? | plano e resultado de staging | alteração irreversível sem recuperação adequada |
| SUP-12 | Exceções possuem justificativa, dono e validade? | registro aprovado | exceção crítica vencida/sem autorização |

## B. Registro por item
Duplicar para cada controle:
- ID:
- Aplicabilidade e fundamento:
- Comp. / commit / ambiente:
- Evidência (referência sanitizada, data e origem):
- Estado (hipótese, confirmado, corrigido, verificado, pendente, não aplicável):
- Lacuna e consequência:
- Teste de aceitação:
- Resultado/limitação:
- Dono e prazo:
- Risco residual/decisão do revisor:

## C. Pré-revisão automatizada das declarações
O [check_config.py](../scripts/check_config.py) lê um manifesto JSON de tamanho limitado, sem rede e sem mutação. A ferramenta **não coleta evidência** nem verifica infraestrutura/pipeline. Usa apenas estados literais para impedir que informações potencialmente sensíveis ingressem no relatório. As evidências reais continuam em registros sanitizados separados, revisados por pessoa/agente independente.

Requisitos: Python 3.10+ padrão; leitura de arquivo com suporte POSIX a `O_NOFOLLOW` e `O_NONBLOCK` (Linux/macOS). Usar uma pasta local confiável, sem alteração concorrente por terceiros.

Da raiz do pacote:
```sh
python3 scripts/check_config.py --template > manifesto-local.json
# Edite o arquivo local sanitizado conforme estados abaixo; não grave dados reais.
python3 scripts/check_config.py --input manifesto-local.json
```

- `schema`: inteiro 1.
- `scope.host`: existe host autogerenciado; `scope.containers`: há containers; `scope.ci`: há pipeline CI/CD. `true` indica aplicável, `false` que o grupo está explicitamente fora do escopo com justificativa registrada fora do arquivo, `null` desconhecido. Falta de acesso não significa `false`.
- `facts` contém exatamente os IDs modelados; para controles de grupo não confirmado, usar `null`. Para cada item, `true` declara evidência suficiente no relatório associado, `false` declara lacuna, `null` falta de revisão. Não inserir strings, valores de configuração, notas, caminhos ou segredos.
- Saída fixa por ID: `declared_ok`, `declared_gap`, `not_assessed`, `not_applicable` (somente exclusão de grupo explícita). Não é o estado oficial do achado: o revisor deve comparar com a evidência.
- Código de saída 0: todas as declarações aplicáveis completas, **sem certificação/aprovação técnica**; 1: há lacuna ou item não avaliado; 2: entrada/argumentos inválidos.
- Itens não aplicáveis individuais, quando o grupo existe, devem ser justificados no relatório. O verificador deliberadamente não oferece exclusão individual automática; se a representação não for adequada, registrar a limitação e não forçar saída 0.

Teste dos próprios mecanismos:
```sh
python3 -B -m unittest discover -s tests -p 'test_check_config.py' -v
```
Não usar o resultado desta suíte como prova de segurança em servidor real. O exemplo [CI inativo](../examples/ci-security.yml.example) executa testes do pacote se instalado em um GitHub autorizado. Não inclui deploy, pipeline financeiro, scan de dependências real nem monitoramento contínuo.
