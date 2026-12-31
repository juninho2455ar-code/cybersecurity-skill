# V4 — revisão independente e correções

Revisor separado reproduziu, apenas em fixtures, os seguintes problemas e a equipe corrigiu:

- Pontuador contava previsão ausente como acerto quando o gabarito era inconclusivo. Corrigimos precisão exata; regressão.
- Configuração systemd aceitava sintaxe de usuário/grupo própria do Docker como aprovação. Sintaxe fica inconclusiva; regressão.
- Dockerfile com instrução superior desconhecida podia ser aprovado. Agora fica inconclusivo; regressão.
- Registros de avaliação inválidos podiam causar AttributeError. Validamos registros antes de classificá-los; regressão.
- YAML 1.1 de PyYAML convertia yes/no implicitamente; optamos por aceitar apenas bool literais true/false para o contrato. Regressão.
- Metadados systemd com ActiveState ou DynamicUser inválidos ou caracteres de controle podiam aprovar. Regras estritas e três regressões; revisor final confirmou 17/17 e as três assertivas diretas.

O revisor executou 45 métodos (inspector, pontuador e YAML) na revisão inicial após correções; no fechamento confirmou também os testes YAML e runtime com adaptador simulado. Nenhum systemctl, serviço, host, processamento de arquivo externo ou teste invasivo foi executado pelo revisor. O uso real do coletor permanece condicionado a comando explícito em host devidamente autorizado.

Avaliação separada: autor de cinco projetos de configuração produziu chave de 70 casos antes do congelamento da previsão; outro autor criou três módulos fictícios para 18 contratos. Um terceiro agente fez revisão de fonte sem a chave. As duas comparações preservam resultados e limitações. Não confundir com desempenho generalizável ou auditoria da aplicação WattzGOAT.
