# V5 — abrangência obrigatória da revisão de fonte

Avaliar cada grupo com evidência específica ou justificativa e aprovação de não aplicabilidade. Não usar configuração isolada para declarar revisão completa. Não confundir código de inicialização, fixtures e artefatos de build com funções de runtime: ambos podem afetar a segurança, mas a exposição exige evidência.

| Grupo obrigatório | Rastrear |
|---|---|
| Entradas de aplicação | Rotas/métodos, middlewares, ações internas, tarefas, interfaces alternativas e inicialização |
| Identidade e sessões | Cadastro, login, recuperação, renovação, revogação, privilégios e ações sensíveis |
| Autorização e isolamento | Objeto, organização, campos, contexto atual, canal alternativo, revalidação no efeito |
| Entradas, saída e arquivos | Parsing, consultas, validação, template/DOM, uploads/downloads, subprocessos, integrações externas |
| Integridade de negócio | Valor, destinatário, estados, repetição, concorrência e reconciliação; não presumir que exibir dado equivale a confirmar |
| Proteções efetivas de resposta | Revisar cada superfície sensível, não apenas middleware global: proteção de enquadramento, cache, cookies, transporte e política de origem; separar esses controles de autorização de objeto |
| Bootstrap e provisionamento | Scripts de seed, onboarding, migração e provisionamento, contas iniciais, mecanismos de configuração e credenciais de emergência. Verificar política de criação/rotação e impossibilidade de reutilização indevida fora do ambiente. Não revelar ou tentar descobrir valores, não realizar criptoanálise e não executar scripts desconhecidos |
| Artefatos públicos | Inventário de arquivos destinados ao build/publicação, documentos, exemplos, backups e diagnósticos; conferir classificação e acesso efetivo à informação, sem coletar valores sensíveis ou buscar credenciais. Revisar o produtor e a fronteira de publicação; excluir material de treinamento do deploy real |
| Integrações e workers | Identidade de serviço, mensagens repetidas, autorização no efeito, confiança de eventos, contexto de ferramentas de IA e falhas |
| Erros e auditoria | Resposta genérica adequada, visibilidade de estados, logs redigidos, trilha por efeito e falha |
| Dependências e runtime | Versões reais, inicialização, configurações e fronteiras de implantação; evidência de runtime separada de análise estática |

Para a revisão de uma aplicação, o grupo de entradas/fluxos da aplicação exige revisão efetiva e não pode ser dispensado integralmente. Os 11 grupos fazem parte do [registro de revisão](../templates/source-review-record.json). Um grupo sem evidência impede fechamento de metadados; uma declaração completa não prova que o revisor foi independente, que o código foi compreendido ou que o sistema é seguro.
