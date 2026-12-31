# V2: configuração ilustrativa de runtime sem implantação

Duas amostras deliberadamente inativas: [unit systemd](../templates/systemd-web.service.example), [Compose em JSON](../templates/compose-web.json.example). Não usar diretamente nem como comando de instalação. A unit usa caminho de executável inexistente, conta fictícia e não possui seção Install; o Compose usa domínio reservado não acessível, sem portas, volumes ou rede, perfil explícito. Não baixar imagens ou iniciar workloads por causa destes exemplos.

## Adaptação autorizada
- Inventariar dependências, usuário do serviço, caminhos graváveis estritamente necessários, bibliotecas e mecanismos de autenticação; confirmar compatibilidade com o SO/hospedagem, LXC/NAT e kernel. As diretivas podem não ser suportadas ou aplicadas em determinados ambientes. Limites demonstrativos devem ser dimensionados e testados.
- Validar permissões e origem de imagem/artefato, não embutir segredos em unit, imagem, YAML ou env pública. Separar rede e identidade conforme função; nenhuma montagem do runtime/docker socket é requisito deste exemplo.
- Antes de qualquer alteração real, obter autorização específica, documentar conexões necessárias e canal de recuperação independente. Testar em staging. Não fazer restrição global de firewall ou de acesso administrativo do host.
- Confirmar estado efetivo da sandbox, limites e funcionamento legítimo; código declarativo ou um comando de inspeção não prova proteção.

O verificador `python -B scripts/check_runtime_examples.py` confirma apenas diretivas planejadas das duas amostras fixas; não executa systemd/Docker, não verifica schema completo de Compose ou semântica do kernel e não é auditor de qualquer manifesto externo. Testes usam mutações sintéticas em memória.

Fontes oficiais consultadas 2026-12-24 UTC (documentação contínua): [systemd.exec](https://freedesktop.org/software/systemd/man/latest/systemd.exec.html), [Docker Compose services](https://docs.docker.com/reference/compose-file/services/), [Docker rootless](https://docs.docker.com/engine/security/rootless/), [modelo de confiança Compose](https://docs.docker.com/compose/trust-model/). Versões e compatibilidade devem ser reavaliadas no sistema real.
