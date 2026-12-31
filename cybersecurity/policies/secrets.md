# Política de segredos e proteção de dados
Versão interna 1.0. Fontes: [SEC-1 e SEC-2](../references/infrastructure-sources.md).

## Inventário sem valores
Registrar somente identificador lógico do segredo, tipo, ambiente, titular técnico, consumidores, permissões, autoridade emissora, local lógico de armazenamento, expiração, processo de troca e revogação verificada. Evitar identificadores sensíveis nos relatórios compartilhados; usar apelidos técnicos, nunca token, senha, chave ou dump de configuração.

| ID | Controle | Verificação e teste de regressão | Dono típico |
|---|---|---|---|
| SEC-01 | Segredos não entram em código, histórico Git, documentação, builds públicos, imagens, frontend, diffs, stdout, logs ou relatórios. Templates contêm somente exemplos inertes. | verificação local autorizada com ferramenta estabelecida e saída redigida; revisar bundle/artefato em ambiente isolado; teste com marcador sintético, sem valor real. | App/CI |
| SEC-02 | Segregação por ambiente e por função, privilégio mínimo; identidade de workload ou credenciais curtas preferíveis quando suportadas. | matriz de permissões sanitizada + teste de autorização com identidade de teste; acesso a um segredo não concede acesso a todo o cofre. | IAM |
| SEC-03 | Provisionamento por canal protegido do provedor, armazenamento em cofre/KMS quando adequado, injeção controlada em runtime sem persistir em imagem; arquivos restritos quando inevitáveis. | configuração de integração, ACL e log redigido; verificar ausência em builds e dumps permitidos. | Infra |
| SEC-04 | Definir expiração/rotação de credenciais de máquina e chaves com revogação e processo de recuperação. Senhas humanas não recebem troca periódica arbitrária sem justificativa; seguir orientação específica de identidade. | evidência de rotação sintética e rejeição da antiga após intervalo aprovado. Mapear consumidores para evitar indisponibilidade. | IAM |
| SEC-05 | Criptografia usa bibliotecas, serviços e protocolos reconhecidos, com validação de modo/contexto, ciclo de vida e acesso às chaves. | revisão de configuração/documentação, teste de integração autorizado com chaves sintéticas e erros controlados; não criar algoritmo próprio. | App/IAM |
| SEC-06 | Minimizar dados, mascarar por padrão quando cabível, autorizar exportações e controlar retenção/descarte, inclusive cópias e backups. | mapa de dados, política e amostra sintética de exportação, teste de exclusão/retenção em staging. | Dados/App |
| SEC-07 | Registro auditável de acesso a segredos, alteração, rotação e falhas com correlação, sem registrar valores nem excesso de dados pessoais. | simulação de eventos; confirmar alerta e ACL de logs; revisar retenção aprovada. | SOC/IAM |
| SEC-08 | Pipeline não dá acesso a credenciais de produção para PR externo ou código não revisado; deploy utiliza credencial separada, mínima e de validade limitada quando suportado. | configuração de jobs/ambientes, regras IAM, execução isolada com dados fictícios; não testar credenciais reais. | CI/IAM |

Criptografia em repouso não prova que leitura, logs, backups, exportação ou tráfego estão protegidos. Uma conta que consegue solicitar decriptação pode permanecer privilegiada na prática.

## Resposta a exposição suspeita/confirmada
1. Não copie nem tente validar o valor real. Registre identificador lógico, origem, horário, alcance potencial, interfaces e quem tem acesso. Preserve evidências redigidas em repositório restrito.
2. Acione o titular do segredo conforme plano de incidente; conter uso indevido prioritariamente. Solicitar autorização para revogar/rotacionar e avaliar impacto no serviço.
3. Inventariar consumidores, criar substituto pelo mecanismo aprovado e atualizar referências, sem redistribuir valores em chat/relatório. Para exposição confirmada, reduzir o intervalo de coexistência conforme risco, ou revogar imediatamente quando necessário.
4. Confirmar revogação pelo estado do provedor e testes adequados sem reutilizar o segredo comprometido. Verificar novo fluxo, auditoria, possíveis operações indevidas e logs redigidos.
5. Remover artefatos expostos quando autorizado; não reescrever histórico sem aprovação. Tratar histórico compartilhado, clones e backups como potencialmente expostos; exclusão de um commit não revoga uma credencial.
6. Documentar risco residual e acompanhamento. Se a troca interromper operação, recuperar usando segredo novo e autorizado, não reativar o exposto.

## Exceções
Alternativas existentes devem ter justificativa, dono, prazo, controle compensatório, aprovação independente e reavaliação. Nunca permitir impressão de segredo como compensação. Distinguir exigência normativa da organização de sugestão.
