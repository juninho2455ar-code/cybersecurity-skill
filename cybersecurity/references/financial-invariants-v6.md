# V6 — revisão de integridade financeira e arquitetura empresarial

Aplicar aos fluxos de banco, gateway, Pix, cartão, carteira, marketplace ou qualquer sistema que movimente valor. SaaS e micro-SaaS necessitam sobretudo isolamento entre organizações, identidade, autorização contextual, cobrança e segurança de integrações. Para banco/instituição regulada, confirme atribuições e requisitos oficialmente aplicáveis com responsáveis; a skill não se declara certificação bancária, nem presume conhecer sistemas privados. Consulte [fontes financeiras](payments-sources.md) e [política](../policies/payments.md).

## Invariantes verificáveis antes do release
1. Valor representado por unidades menores inteiras ou decimal exato; moeda, escala, arredondamento e limites tipados. Não confiar no preço do cliente. Não usar ponto flutuante binário para valores monetários.
2. Por operação e moeda, a soma algébrica dos lançamentos é zero. Contas de ativo/passivo/receita definidas pelo responsável contábil; reserva move valor entre estados sem inventar dinheiro. Diário e projeções conciliados por versão.
3. Identidade e autorização no servidor, vínculo da organização/conta/origem/destino, guarda de mudanças sensíveis. Não aceitar a conta ou privilégio enviado pelo cliente como contexto verificado.
4. Idempotência persistente por identidade da operação, incluindo conteúdo, moeda, destino e tenant. Repetições e concorrência não duplicam efeito. Uma chave já usada com conteúdo diferente gera conflito.
5. Transição válida e estado terminal monotônico; reserva liberada só após confirmação de falha terminal; timeout ou interrupção fica indeterminado e exige reconciliação; não declarar sucesso por resposta local.
6. Um evento autorizado do PSP e o fato financeiro correlacionado têm unicidade de efeito; eventos atrasados/repetidos não regressam estados. Reversão é lançamento compensatório explícito, não edição arbitrária.
7. Proteção de dados, mínimo de privilégios de serviço, trilha auditável e recuperação com RTO/RPO próprios. Intervenções operacionais precisam de aprovação independente proporcional ao risco.

## Matriz mínima de regressões
Cada cenário deve registrar versão, tecnologia/DB efetivo, contexto sintético geral, estado inicial, operação, evento/falha, resultado observado, número de efeitos externos simulados, diário, saldo/reserva, divergência, prova de isolamento e revisão.

| Cenário | Propriedade esperada |
|---|---|
| Ação legítima | exatamente uma reserva/postagem equilibrada na conta autorizada |
| Duas solicitações iguais simultâneas | efeito único persistente, mesma intenção |
| Duas solicitações distintas acima do saldo | somente reservas permitidas; saldo não negativo |
| Outro tenant / papel removido | negar antes do efeito; nenhuma alteração na outra conta |
| Mesma identidade, conteúdo diferente | conflito, sem novo efeito |
| PSP aceita e resposta se perde | resultado desconhecido; reserva permanece; nenhuma nova remessa pelo timeout |
| Mensagem repetida ou antiga | deduplicar por evento e fato; não regredir estado |
| Interrupção antes de salvar resultado | recuperar pelo mesmo ID e conciliar; sem sucesso fictício |
| Falha durante transação local | lote íntegro ou rollback, sem metade de lançamento |
| Extrato divergente | estado pendente de revisão, alerta e contenção proporcional; sem ajustar saldo silenciosamente |

Executar somente em local/staging autorizado com dados sintéticos. Teste concorrente precisa de múltiplos threads/conexões reais ou concorrência do DB; simples loop não prova corrida. Se o banco estiver simulado, marcar explicitamente e não contar como isolamento real de armazenamento distribuído. Provedor simulado não certifica PSP. Separar testes de unidade, integração local, DB real e implantação.

## Avaliação por domínio
Reportar autorização, pagamentos, identidade/sessões, isolamento entre clientes, entradas/saídas, infraestrutura/observabilidade separadamente; uma nota global alta nunca libera fluxo financeiro com falha crítica. Para cada domínio, contar casos positivos/negativos e inconclusivos, falsos positivos e falsos negativos contra gabarito válido, marcações fora de escopo e revisão de evidências. Registrar denominadores (não aplicável não é acerto). Comparar a mesma propriedade em fontes muito parecidas, com controle presente versus ausente, sem pressupor que uso de API conhecida garante segurança.

## Perfis técnicos
- Node.js: revisar handler/service/worker, tipos monetários JS, limites, transações, reprocessamento, filas e ordem de middleware.
- Python: revisar framework, tipos exatos, transações de DB, dependências, worker e vínculo de autorização.
- MongoDB: [contrato transacional](mongo-reservation-contract.md) com índices compostos e callback sem ação externa; verificar transações reais, isolamento de tenant, BSON Long/Decimal128, topologia, limites de schema e writeConcern. O exemplo local usa driver simulado; validar em réplica própria autorizada.
- SQLite: laboratório executável local; não confundir com concorrência de um cluster MongoDB ou PostgreSQL de produção.

Laboratórios: [Python/SQLite e PSP simulado](financial-workflow-v6.md), [Node/SQLite e workers](node-financial-workflow-lab.md) e [contrato MongoDB](mongo-reservation-contract.md). [Revisão independente](../checkpoints/v6-financial-independent-review.md) registra defeitos demonstrados e regressões.
