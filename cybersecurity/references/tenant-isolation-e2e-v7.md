# V7 — isolamento multiempresa de ponta a ponta

Em aplicação multiempresa, a identidade do tenant e autorização do usuário devem permanecer válidas do pedido até o **efeito** e até a **entrega** de um resultado. Não basta proteger o controller. A aprovação exige uma matriz de evidências por superfície, versão e escopo. Esta é orientação para aplicações reais autorizadas, não autorização de teste em produção.

| Superfície | Decisão verificável | Contraste mínimo de teste |
|---|---|---|
| API | Identidade atual do servidor, papel, tenant, ação e objeto; seleção de tenant autorizada | Duas empresas e titulares, acesso legítimo, acesso cruzado negado, revogação efetiva |
| Banco | Filtro/relacionamento tenant em todas as consultas e mutações, contexto do serviço independente de entrada | Identificadores iguais em empresas diferentes, operação/criação atômica e não vazamento |
| Cache | Chave e namespace com tenant e autorização relevante, invalidar dados quando papel/objeto muda | Colisão de ID entre tenants, leitura após revogação e falha do cache |
| Fila/worker | Intenção e escopo persistidos, autorização atual no ponto de efetivação | Mensagem legítima, contexto de outra organização negado, mensagem atrasada após revogação |
| Arquivos | Chave de objeto resolvida e vinculada ao proprietário, armazenamento separado e entrega autorizada | Download legítimo e tentativa cruzada sintética negada; revalidar após alteração |
| Exportação | Filtro de tenant/colunas e autorização antes de gerar e antes de entregar arquivo | Conteúdo exclusivo do tenant, outro titular não acessa, revogação durante job e link |

Em projeto sem uma superfície, registrar não aplicável fundamentado e com aprovação de escopo; API/banco não podem ser dispensados integralmente em uma aplicação multiempresa deste perfil. Diferencie prova do serviço real, teste local integrado, teste do domínio e mock. Não proclamar isolamento distribuído com apenas um processo. Não fazer sondagens em contas ou dados de produção.

[Validador de evidência declarada](../scripts/tenant_isolation_evidence.py) e [template](../templates/tenant-isolation-record.json) exigem 18 propriedades (3 por superfície) se todas existem, versão e escopo atuais por evidência, ambiente sintético autorizado e exclusões separadas sem casos contraditórios. Ele não executa testes nem autentica as evidências. O gate fica inconclusivo se qualquer propriedade pendente ou falha; risco de isolamento nunca desaparece pela média de resultados. Ver [política de autorização](../policies/authorization.md).
