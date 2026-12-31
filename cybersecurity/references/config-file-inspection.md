# V4 — inspeção de arquivos de configuração, não de declarações

`scripts/check_config.py` continua avaliando um manifesto preenchido; não confunda sua saída com evidência de infraestrutura. Novo [inspector](../scripts/inspect_config_files.py) lê os bytes dos **arquivos selecionados** e calcula SHA-256, IDs de regras, linhas quando disponíveis e resultado. Não executa arquivos, comandos, Docker, systemd, imports do projeto, requisições externas ou alterações no host. Não imprime valores, comandos, nomes reais de serviços ou segredos. Exige arquivo regular local e ancestrais estáveis/confiáveis. Não use caminho de diretório ou arquivo que contenha informações que você não esteja autorizado a ler.

## Uso sobre cópias autorizadas
```sh
python -B scripts/inspect_config_files.py --kind dockerfile /caminho/autorizado/Dockerfile
python -B scripts/inspect_config_files.py --kind systemd /caminho/autorizado/app.service
python -B scripts/inspect_config_files.py --kind compose /caminho/autorizado/compose.json
python -B scripts/inspect_config_files.py --kind compose-yaml /caminho/autorizado/compose.yml
```
A opção YAML necessita PyYAML já instalado e aprovado; sem dependência, retorna inconclusivo. Sem tags explícitas, aliases, âncoras ou mesclagem; chaves repetidas recusadas. Booleanos literais true/false são reconhecidos; yes/no não são usados como prova. Nenhuma instalação automática.

## Regras operacionais
| ID | Evidência de política explícita | Limite |
|---|---|---|
| DKR-01 | USER não root declarado na última etapa | não conhece UID efetivo, usuário herdado ou imagem construída |
| DKR-02 | HEALTHCHECK explícito com CMD e não NONE | não prova saúde, comando válido ou comportamento |
| SYS-01 | User não root explícito em Service | não resolve sistema de usuários ou drop-ins |
| SYS-02 | NoNewPrivileges explicitamente ligado | não prova execução da unidade |
| SYS-03 | PrivateTmp explicitamente ligado | não prova isolamento real |
| SYS-04 | ProtectSystem full/strict explícito | compatibilidade e exceções exigem revisão própria |
| CMP-01 | privileged falso ou omitido conforme default declarado | não prova permissões adicionais ou runtime |
| CMP-02 | read_only explicitamente true | não prova volumes ou filesystem do host |
| CMP-03 | user não root explicitamente declarado | ausência é inconclusiva; UID efetivo e imagem exigem evidência |
| CMP-04 | cap_drop contém ALL | cap_add, demais opções e runtime precisam ser examinados |

Pass indica conformidade com o **critério específico**, não configuração segura. Gap indica ausência/contradição à política explícita, não vulnerabilidade explorada. Inconclusive indica sintaxe ou dados insuficientes: não aprovar. Perfis, includes, overrides, variáveis, Docker build target, usuário efetivo, Compose merge, variáveis de ambiente, permissões de host, firewall, WAF, TLS e serviço vivo não são verificados. O Dockerfile suporta continuação padrão de linha; heredoc, escape alternativo e instruções desconhecidas ficam inconclusivos. systemd repetido/ambíguo fica inconclusivo. Compose usa aliases de serviço por ordem lexicográfica, jamais imprime os nomes. Os IDs são critérios próprios, não declaração de conformidade ASVS.

Para evidência real de servidor, solicite cópias autorizadas da configuração efetiva e planeje verificação de runtime isolada com responsável. Não aplicar firewall, reiniciar serviço, modificar infraestrutura ou executar comandos não auditados apenas para passar esses critérios.

Fontes oficiais consultadas em 24/12/2026 UTC: [Dockerfile](https://docs.docker.com/reference/dockerfile/), [Compose services](https://docs.docker.com/reference/compose-file/services/), [systemd.exec v263](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html). Consulte a versão instalada e a documentação aplicável.


## Metadados efetivos do systemd (opcional, host autorizado)
[Coletor](../scripts/inspect_systemd_runtime.py) consulta somente uma unidade explicitamente indicada, com `systemctl show` local de propriedades fixas. Exige autorização, não enumera unidades, não aciona rede, não utiliza elevação, não reinicia serviços e não imprime nome, variáveis, comandos ou conteúdo bruto. Exemplo de uso pelo responsável, em ambiente próprio autorizado:

```sh
python -B scripts/inspect_systemd_runtime.py --authorized-local minha-aplicacao.service
```

Retorna classificação estreita dos metadados do gerenciador, distingue unidade inativa e falha/ausência, não confirma UID de processo, namespaces ou configuração efetiva de outros controles. Testado com adaptador simulado e saídas sintéticas; **não foi executado em nenhum servidor do proprietário ou em serviço real nesta entrega**. Verifique a autorização e o contexto local antes de executá-lo. Não confundir a existência da opção com autorização real.
