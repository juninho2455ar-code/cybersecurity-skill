# Laboratório de alçadas de saque: aprovação independente e revogação

Este laboratório demonstra barreiras adicionais de integridade financeira em um banco SQLite descartável. É deliberadamente separado de [ledger.py](../examples/ledger.py). Não transfere dinheiro, não consulta PSP, não cria outbox, não reserva saldo, não faz KYC nem autentica identidades. O estado máximo é **ready**, que significa somente que uma intenção fictícia passou pelas condições locais naquele commit; não equivale a envio, crédito, reserva ou liquidação.

## Executar

Na raiz da skill, em ambiente local dedicado a exemplos sintéticos:

```sh
python examples/payout_approval.py
python -m unittest discover -s tests -p test_payout_approval.py -v
```

Dependências: Python 3.11+ com SQLite da biblioteca padrão. A demonstração gera seu próprio arquivo temporário e não lê configurações de rede, segredos ou dados financeiros. Testes executados em Python 3.12.16 e SQLite 3.55.0. São 31 testes (aprovação legítima, negativas de papéis e escopo, vínculos de valores, MFA simulado, revogação, expiração, persistência, concorrência e recuperação de falha local). Duas threads no máximo por caso concorrente e timeouts limitados.

## Papéis e alçadas

A alçada mais restritiva aqui é de **dois aprovadores independentes além do solicitante**, com quarto papel exclusivo para decisão de prontidão. Nem todas as operações reais exigirão essa mesma quantidade de pessoas. O desenho do produto deve determinar alçadas por risco, volume, valor e papel; uma alçada configurável exige auditoria de configuração e testes próprios.

| Papel | Ações permitidas | Restrições |
|---|---|---|
| maker | Criar intenção com dados exatos | Sem aprovar ou marcar pronta; não pode mudar intenção existente |
| approver | Aprovar valor/moeda/destino específicos | Sem criar ou despachar. Repetição da mesma identidade não incrementa alçada; aprovador precisa ser diferente do maker |
| dispatcher | Marcar prontidão local | Não cria/aprova; distinto dos participantes anteriores; revalida todos os vínculos e permissões |
| fixture_admin | Provisionar memberships e catálogo fictício de destino | Funções internas de laboratório, NÃO expor como API; nenhuma identidade real |

Cada organização possui seu próprio namespace. O contexto do processo assume que a identidade foi autenticada pelo sistema upstream e a organização foi atribuída por decisão confiável no servidor. Não confie em um campo de papel, tenant ou MFA enviado pelo navegador.

A identidade de teste é `AuthContext(actor, tenant, membership_epoch, mfa_at)`. Trata-se de **representação de confiança para teste**, não prova de presença, token, autenticação ou verificador MFA. Um chamador Python consegue instanciar a classe: jamais desserialize o objeto de uma requisição. Um projeto deve integrar provedor de identidade, sessão revogável e verificação do contexto autenticado; vincular a intenção a uma operação específica e tratar desafios de reautenticação/resistente a phishing com bibliotecas/provedor estabelecido. Não implementar criptografia própria.

## Invariantes e pontos de decisão

| Propriedade | Implementação do laboratório | Limites da prova |
|---|---|---|
| Cada intenção pertence a um tenant e é imutável | PK composta; consulta usa tenant do contexto; retry com conteúdo divergente rejeitado | Não prova isolamento do banco em face de conexão administrativa direta |
| Aprovação vinculada ao objeto exato | Registro replica amount, currency, destination, destination_epoch; comparação em approve e mark_ready | Não há assinatura transacional, interface de confirmação nem PSP |
| Dois aprovadores distintos | Unicidade por intenção e identidade; validação da contagem no commit | Não prova que duas contas correspondam a duas pessoas distintas; isso depende da governança de identidade |
| Destino está autorizado e não foi alterado | Catálogo por tenant com versão vigente; desabilitar ou atualizar invalida intenção | Referência fictícia, sem dados bancários e validação real do beneficiário |
| Papéis atuais e revogação | Cada mudança increments epoch; mark_ready compara geração e estado atuais de maker, ambos aprovadores e dispatcher | Uma mudança externa à mesma transação/diretório real precisa de sincronização/contexto confiável e nova decisão imediatamente antes de dispatch |
| MFA recente | Valor sintético vindo do contexto interno; janela de 300s; futuro e ausência rejeitados | Não prova MFA real, histórico de sessão nem resistência a phishing; timestamp de fixture não deve ser aceito de cliente |
| Aprovação/solicitação temporárias | Relógio interno, aprovação 900s, intenção 1800s (exemplos, não prescrições universais) | Mudanças de relógio e vida útil devem ser tratadas no projeto; aprovação vencida pede nova intenção |
| Estado e audit atômicos | Transação `BEGIN IMMEDIATE`, registro de mudança e auditoria na mesma conexão; exceção reverte ambos | Somente no banco local; auditoria não é armazenamento imutável/externo nem captura automática de tentativas negadas |
| Resultado confiável | Nenhuma chamada externa; estado ready só indica decisão local. Repetição não grava outro ready. | Não vale como autorização reutilizável após o commit, nem como confirmação financeira |

O desenho falha fechado quando papel, membro, versão, tempo, destino ou alçada não satisfaz critérios. Não há ação posterior em rede. Se o registro está ready e alguém é revogado depois, o estado local histórico permanece ready, mas tentar novamente o método de prontidão revalida autorizações e pode negar. Em produção, o worker não pode considerar ready uma permissão atemporal: deve revalidar ou usar um mecanismo de decisão atual e de expiração/revogação adequado no ponto de saída. Se o diretório estiver indisponível, suspender saída em vez de assumir autorização. A janela entre verificação e envio externo precisa de  política de transição/outbox, recuperação e proteção contra operação duplicada. Não confundir transação local com atomicidade de rede.

## Falhas, auditoria e recuperação

- Falha ao gravar audit de aprovação ou readiness reverte a mutação local. Testes simulam erro do SQLite em banco descartável. O cliente deve receber falha/resultado indisponível e não interpretar exceção como sucesso.
- A auditoria embutida guarda metadados mínimos: tenant, ator, recurso, tipo, horário e estados. Aprovação/versão/valor ficam nas tabelas conectadas. Em produto real, eventos de alto impacto exigem trilha protegida contra alterações, autenticação do ator, correlação, retenção e controle de acesso, preservação de histórico e alertas sobre falhas de gravação.
- Transações rejeitadas revertem o próprio histórico de estados, não geram linha de sucesso. Em projeto, o serviço deve registrar tentativa negada de forma separada com razão sanitizada conforme política, sem criar efeito de valor; se o destino de segurança falhar, ainda negar operação. O laboratório não possui esse sink.
- Não há edição de dados da intenção. Mudança de beneficiário/quantia exige nova intenção e novas aprovações. Se for implementado cancelamento, assegurar que a intenção anterior/outbox correspondente não sejam executáveis.
- Identidade revogada antes do commit de prontidão não passa; revogação posterior não retroage automaticamente. O teste concorrente ordena revogação primeiro e confirma a negativa; não alega serializar diretórios, PSP e banco distribuído.

## Transferência para arquitetura real (não copiar sem adaptação)

1. Mapear alçada por operação com responsável financeiro e controles de identidade, suporte, admin, worker, reautenticação e segregação de funções. Definir o que significa “pessoa distinta”, prevenção de múltiplas contas vinculadas e revisão de privilégios.
2. Amarrar aprovação ao objeto, valor determinado no servidor, moeda, taxas, beneficiário/destino validado, competência, expiração e riscos aplicáveis. Aprovação para operação alterada torna-se inválida; revisão de interface deve comprovar os dados apresentados.
3. Carregar contexto verdadeiro de identidade, organização, fator/horário e geração de autorização por mecanismo confiável, não DTO de entrada. Se autenticação MFA exigir desafio, planejar verificação oficial, recuperação e revogação.
4. Persistir aprovação, autoridade vigente, estado, reserva, auditoria e outbox conforme a fronteira transacional real; revalidar permissão antes da saída. Não executar ou aprovar automaticamente quando uma verificação falhar.
5. Aplicar [política financeira](../policies/payments.md) para idempotência, concorrência, timeout, incerteza, consulta PSP autenticada e reconciliação. Reservar e consumir saldo conforme razão e limites. Nenhum resultado desse laboratório substitui verificação do PSP e auditoria do projeto.
6. Definir janelas de tempo conforme risco (não copiar números do exemplo), alçadas, comportamento de indisponibilidade, controle de destino e trilha de eventos protegida. Autorizar mudanças de configuração separadamente.
7. Testar em local/staging sintético aprovado com tecnologia, serviço de identidade e adaptador reais (sandbox permitido), usando revisão independente. Não usar operações de dinheiro real para validar controle.

## Referência e mapeamento

Consulta de fontes em 2026-12-24. Use [registro de fontes financeiras](payments-sources.md): FIN-S1 (ASVS 5.0.0), FIN-S2 (OWASP Business Logic Security), FIN-S3 (OWASP Transaction Authorization), FIN-S4 (OWASP Authorization), FIN-S7 (SQLite transactions/isolation) e FIN-S8 (Python sqlite3). Os controles internos mapeados são FIN-01/02/04/06/07/12/13 da política. Em especial, alçadas são decisões próprias deste laboratório, não obrigação universal ou requisito regulatório copiado. Nenhuma certificação, aprovação regulatória ou invulnerabilidade é demonstrada.

**Ressalva da revisão independente:** o retorno de uma repetição de `create()` pode mostrar o estado histórico do registro (inclusive `ready`) após expiração ou revogação. Esse retorno nunca é decisão atual de autorização. Para avaliar prontidão no laboratório, `mark_ready()` revalida o contexto; uma integração real ainda exige a decisão confiável na fronteira de envio.

Para o ledger sintético, sequências terminais fora de ordem também são verificadas por `test_ledger_sequence_properties.py` (27 sequências de cobranças e 27 de saques, comprimento três). O primeiro resultado terminal compatível não é revertido por eventos pendentes tardios nem múltiplas confirmações. Resultados terminais incompatíveis são recusados localmente e exigem conciliação real. São propriedades do modelo, não prova de exactly-once externo.
