# Política financeira e integridade de negócio — FIN

## Aplicabilidade
Cobranças, Pix, cartão, marketplace, assinatura, créditos promocionais, saques, estornos e saldos internos. Ajustar às regras comerciais e à jurisdição. Sem produto financeiro, selecione apenas invariantes de valor e estado aplicáveis; registre o motivo das exclusões. A seguir, os IDs FIN são controles internos da cybersecurity, não números normativos oficiais. Fontes e mapeamento em [referências](../references/payments-sources.md).

## Controles e evidências obrigatórias

| Controle | Ponto de aplicação | Verificação / regressão mínima | Responsável típico |
|---|---|---|---|
| FIN-01 Valor e moeda | Checkout, API, worker e lançamento | Valor recomputado em regra servidor; moeda e precisão exatas; teste de valores negativos, zero, fração inesperada, limites e divergência | Backend/financeiro |
| FIN-02 Autorização contextual | Serviço de domínio e armazenamento | Duas organizações e papéis; origem/destino vinculados ao autorizado, aprovação registrada e permissões atuais | Identidade/backend |
| FIN-03 Unidade contábil | Banco e integração PSP | Inteiros em unidades menores ou decimal exato com arredondamento documentado; conferir limites do tipo; nunca ponto flutuante binário para dinheiro | Financeiro/backend |
| FIN-04 Idempotência de intenção | Persistência e adaptador externo | Mesma chave+mesma intenção retorna estado existente; conteúdo diferente gera conflito; repetição depois de reinício e em conexões independentes | Backend |
| FIN-05 Exclusividade do efeito | Unicidade no banco, inbox e diário | Evento repetido ou evento diferente com mesmo fato final não credita duas vezes; confirmar ausência de duplicidade e saldo correto | Backend/DBA |
| FIN-06 Reserva atômica | Transação local de saque | Duas reservas concorrentes acima do disponível produzem somente a quantidade permitida; falha de diário reverte estado e saldo | Backend/DBA |
| FIN-07 Máquina de estados | Todas as transições de domínio | Fato atrasado não regride etapa, incompatibilidade terminal não altera saldo; não usar confirmação do navegador | Backend |
| FIN-08 Autenticação de evento | Webhook e consulta autenticada | Mecanismo do PSP validado com biblioteca oficial, conta/ambiente/valor/objeto conferidos; inválido não cria efeito | Integrações |
| FIN-09 Resultado desconhecido | Outbox/worker e estado de saque | Timeout/reinício preserva reserva; consulta posterior por identidade original; nenhum novo saque automático | Integrações |
| FIN-10 Conciliação | Job independente e processo contábil | Diário, saldos e reservas batem; comparar extrato/relatório PSP por identificadores, moeda, taxas, liquidação; divergência alerta sem ajuste silencioso | Financeiro/SRE |
| FIN-11 Estorno/devolução | Banco, regras de negócio e PSP | Lançamento compensatório vinculado ao original; limite cumulativo e idempotência; saldo/recebível negativo tratado explícita e autorizadamente | Financeiro/backend |
| FIN-12 Destinos e alçadas | Cadastro, configuração, suporte e saque | Reautenticação, notificação, conta autorizada, revisão adicional conforme risco; mudança não altera destino já reservado sem novo fluxo autorizado | Identidade/financeiro |
| FIN-13 Trilha de auditoria | Entradas críticas, DB e observabilidade | Horário UTC, correlação, ator, conta PSP, versão, operação, decisão, motivo, estado anterior/novo; sem segredos ou payloads desnecessários | SRE/financeiro |
| FIN-14 PCI e minimização | Fluxo de dados, frontend, fornecedor e contratos | Delimitar CDE e componentes capazes de impactá-lo; verificar obrigações com adquirente; ausência de dados de cartão em logs, código e armazenamento indevido | Segurança/compliance |
| FIN-15 Contenção e recuperação | Processos de operação e gestão de incidente | Plano de bloqueio autorizado de fluxos sensíveis, recuperação sem duplicar efeitos, evidências, monitoramento e aprovação para retomada | Operações/financeiro |
| FIN-16 Equilíbrio contábil por lote e moeda | Diário imutável, lançamento e projeção | Soma algébrica de débitos/créditos igual a zero por moeda em cada operação; limites exatos, vínculo com intenção/efeito, reconciliação do saldo com diário; erro reverte lote inteiro | Financeiro/DBA |
| FIN-17 Matriz de concorrência e falha observável | API, transação, fila, worker, PSP e reconciliação | Teste positivo e negativo de pedidos simultâneos, mensagens duplicadas, timeout após aceitar, falha antes/depois de commit e reinício; verificar saldo, diário, estado, efeito externo simulado e ausência de confirmação fictícia, separando DB real de mock | Backend/QA independente |


## Modelo e invariantes
Desenhe a razão de saldos antes da implementação. Exemplo simplificado de carteira em BRL, sem taxa:
- Crédito confirmado aumenta disponível uma vez.
- Reserva desloca disponível para reservado atomicamente; a soma não muda.
- Liquidação do saque reduz reserva uma vez.
- Falha terminal confirmada libera reserva de volta ao disponível uma vez.
- Um saque de resultado desconhecido continua reservando; não presume liberação nem débito definitivo.
- Nenhuma conta pode consumir saldo de outra. Não permita saldo negativo a menos que exista regra explícita de crédito/dívida, limites, contabilidade e aprovação.
- Projeções de saldo podem ser reconstituídas do diário. Estados de operação devem corresponder aos lançamentos esperados.
- A fonte de verdade externa para liquidação é a evidência autenticada do PSP, não o frontend.
- Em produção, modelar recebíveis ainda não disponíveis, taxas brutas/líquidas (inclusive arredondamento), reservas/garantias, devoluções e chargebacks, moedas e conversões, passivos, custódia e separação contábil; definir se saldo negativo operacional gera dívida, bloqueio ou outro tratamento formal.
- Não considerar o exemplo uma solução contábil de partidas dobradas. Se a arquitetura requer livro geral, cada transação deve equilibrar débitos e créditos em moeda apropriada, com contas de contrapartida e regras próprias de reversão; validar com financeiro.

## Transições mínimas a adaptar

| Objeto | Estado anterior | Fato confiável | Novo estado | Efeito |
|---|---|---|---|---|
| Cobrança | inexistente | intenção do servidor | pendente | nenhum |
| Cobrança | pendente | pagamento definitivo conforme contrato | paga | crédito definido pelo modelo |
| Cobrança | pendente | cancelamento final confirmado | cancelada | nenhum |
| Cobrança | paga/cancelada | evento pendente antigo | inalterado | nenhum |
| Cobrança | terminal | outro terminal incompatível | inalterado + incidente | nenhum automático |
| Saque | inexistente | autorização + saldo | reservado | transferir disponível → reserva |
| Saque | reservado | falha ambígua, timeout | desconhecido | manter reserva |
| Saque | reservado/desconhecido | liquidação final | liquidado | consumir reserva |
| Saque | reservado/desconhecido | falha final comprovada | liberado | devolver reserva |
| Saque | terminal | repetição igual | inalterado | nenhum |

O esquema real pode ter liquidação parcial, pagamentos parcelados, disputas e reversões legítimas. Não trate pagamento confirmado como irrevogável. Adicione transições específicas e lançamento compensatório; um evento atrasado não deve ser confundido com uma devolução autêntica.

## Persistência, concorrência e recuperação

1. Identifique cada intenção com ID durável, vinculado a organização, operação, moeda, valor determinado no servidor e destino confirmado. Evite incluir dados pessoais na chave. Nunca permita que o cliente escolha a conta de outro lojista.
2. Faça autorização e validação do contexto no servidor; para alçada ou privilégio alterados durante a ação, política de autorização no ponto de commit/dispatch ou condição de versão apropriada. A confirmação de uma operação deve ficar vinculada a seus dados relevantes, e alterações exigem nova aprovação.
3. Em uma transação local: bloqueie/serialize o recurso conforme o banco, valide saldo, persistir intenção/conteúdo canônico e alterar diário/reserva/projeção, criar mensagem de outbox para envio quando aplicável. Uma falha antes do commit não pode realizar envio externo.
4. O worker recupera a outbox com identidade mínima, usando o mesmo identificador externo durável. Não segure transação do banco aberta durante chamada de rede. Não confunda lease de fila com garantia de unicidade. PSP e banco não fazem commit atômico juntos.
5. Se a API externa expirar, falhar ambiguamente ou o worker parar após enviar, registre resultado desconhecido, retenha reserva e concilie com o PSP. Repetição só com estratégia expressamente suportada pelo contrato, limite de tentativas, mesma intenção e dentro da janela do PSP. Fora da janela, conciliação e revisão, não repetir às cegas.
6. Ao receber resultado definitivo, use transação local com condição de estado prévio, unicidade do efeito e identidade do objeto. Se o armazenamento falhar, a fila retém a tarefa; a próxima entrega faz reconciliação idempotente.
7. Se divergência ou conflito terminal, mantenha estado anterior, registre evidência restrita e tarefa de reconciliação. Não creditá-lo novamente para “corrigir” a UI. Mudanças financeiras manuais demandam autorização, alçada, motivo e lançamentos compensatórios auditáveis.

## Webhooks: fronteira de confiança
- Adapte ao mecanismo real (por exemplo, assinatura de mensagem, mTLS ou procedimento específico do PSP). Use SDK/verificador oficial atualizado para a linguagem e versão do protocolo. Nunca invente criptografia ou reduza a assinatura a um cabeçalho qualquer. TLS não substitui identidade do remetente.
- Preserve os bytes originais se o contrato assinar corpo bruto; selecione segredo por endpoint/conta/ambiente confiável, não por URL ou identidade arbitrária fornecida pelo corpo. Verifique resultado antes do parsing semântico/efeitos. Limite tamanho, valide esquema e tipos do evento suportado.
- A janela temporal e rotação simultânea de chaves dependem do provedor; configure relógios confiáveis e gestão segura. Controles de rede complementam autenticação, não a substituem.
- Valide a conta do PSP, ambiente, referência previamente vinculada, moeda, valor, beneficiário/destino (quando aplicável) e estado segundo contrato. Um evento autenticado comprova origem, não necessariamente que o lançamento é autorizado para seu cliente.
- Chave de recebimento: provedor + conta PSP + ambiente + identificador documentado. Diferencie deduplicação de recebimento do evento e deduplicação de efeito de negócio (objeto + transição identificada). Não descarte eventos distintos que sejam necessários a efeitos legítimos posteriores.
- Persistir inbox/dado mínimo durável antes de reconhecer confirmação de entrega. Responder rapidamente após aceitação persistente, deixando processamento complexo ao worker. Se não persistir, não simular aceitação; seguir política de retry/erro documentada do PSP. Não fazer efeitos externos antes de garantir persistência.
- Se a origem não fornece autenticação confiável de evento, não confiar em seu status para liberar valores: quando o contrato permitir, usar evento apenas como sinal limitado de consulta autenticada ao PSP e vincular o resultado a intenção conhecida.
- Registre apenas metadados necessários de auditoria; não logar corpo bruto, segredos, cartão ou identificadores pessoais desnecessários.

## Conciliação e incidentes financeiros

A conciliação interna compara saldo calculado, projeção, objetos e diário em snapshot consistente. A externa autentica o relatório/consulta do PSP e cruza IDs estáveis, conta, estado, valores bruto/líquido, taxas, currency, horário e calendário de liquidação. Compare também operações presentes em somente um dos lados; lidar com páginas, períodos sobrepostos, dados atrasados e progresso durável. Uma divergência não prova fraude: classifique atraso esperado, diferença de taxa, inconsistência de identificador ou resultado terminal contraditório.

Alertas: contagem de efeitos duplicados, rejeições de fatos por conflito, reservas desconhecidas envelhecidas, falhas de conciliação, fila acumulada e tentativas de mudar destino com risco. Definir thresholds por SLA e volume medidos, responsável de plantão e ação. Em suspeita real, conter conforme autorização, preservar trilha, definir janela de impacto e bloquear apenas o fluxo necessário. Após correção, reconciliar toda a janela afetada e exigir aprovação financeira/operacional antes de reabrir. Evite correção direta de saldos sem diário.

## Cartões e PCI DSS
Aplique avaliação de escopo se dados de cartão forem armazenados, processados ou transmitidos ou se outros componentes puderem afetar a segurança do ambiente de dados de cartão (CDE). O uso de checkout terceirizado não elimina automaticamente as responsabilidades do comerciante. Determine responsabilidades compartilhadas e comprovação com adquirente/entidade responsável, conforme PCI DSS v4.0.1 e modalidade específica. Para Pix sem dados de cartão e sem impacto no CDE, registre se FIN-14 PCI é não aplicável (com justificativa); outras obrigações de segurança e proteção de dados continuam aplicáveis. Não certifique nem dê parecer regulatório automaticamente.

## Laboratório executável

Python 3.11+ e módulos padrão; a demonstração [ledger.py](../examples/ledger.py) cria banco temporário sintético. Comando a partir da raiz da skill:

```sh
python examples/ledger.py
python -m unittest discover -s tests -p test_ledger.py -v
```

A amostra testa atomicidade local, isolamento de partição por merchant em consultas internas, consistência de eventos, reserva, timeout, idempotência, duas threads com conexões distintas e conciliação interna. Não implementa API, autenticação, autorização de usuários, assinatura de webhook, consulta PSP, fila/outbox, contabilidade por partidas dobradas, chargeback, taxas, múltiplas moedas, idempotência do PSP nem conciliação externa. O código representa apenas fatos sintéticos já validados; um dataclass não autentica uma chamada. Use o esquema como material de ensino, não como código pronto de produção. Reproduza invariantes com a tecnologia real, papel financeiro e revisores independentes.

**Limitação confirmada na revisão independente:** um fato terminal conflitante é rejeitado e a transação local é revertida. O exemplo não conserva uma entrada durável do conflito nem abre uma tarefa de conciliação. Uma integração real deve persistir o incidente sanitizado em inbox/registro restrito e uma tarefa de conciliação durável, sem alterar o saldo por causa do conflito. Esse controle permanece pendente no laboratório.

**Precisão de saldo (V2):** distinguir saldo elegível bruto antes de descontos/reservas, saldo comprometido por reservas ativas, saldo disponível líquido e lançamentos efetivos. Não testar a desigualdade incorreta “reservado ≤ disponível líquido”: uma reserva legítima pode superar o líquido restante. O invariante do modelo é soma de reservas ativas e outros compromissos elegíveis não superar o saldo bruto aplicável, líquido nunca negativo e conciliação com o diário. Para concorrência, avaliar commits, não só decisões em memória. A contabilidade real pode incluir bloqueios, taxas e outros estados; especificar fórmula aprovada pelo responsável financeiro.

Para evidência por domínio, use [invariantes e cenários de falha V6](../references/financial-invariants-v6.md). Não reduzir aprovação financeira a uma média de casos web: um bloqueio de saque/débito não resolvido exige tratamento próprio.
