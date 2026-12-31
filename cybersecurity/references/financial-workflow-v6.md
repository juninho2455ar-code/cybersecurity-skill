# Laboratório Python V6: API de domínio, worker e PSP simulado

Arquivos locais: `examples/financial_workflow_v6.py` e
`tests/test_financial_workflow_v6.py`. Python 3.11+ e biblioteca padrão,
sem rede, credenciais, dinheiro ou dependências externas.
Execute na raiz da skill:

```sh
python -B -m unittest discover -s tests -p test_financial_workflow_v6.py -v
```

## Fluxo

1. A API de domínio recebe identidade já autenticada pelo adaptador confiável
   (fixture), verifica estado ativo, organização, titular do objeto, moeda e
   valor inteiro em unidade mínima. Não é uma rota HTTP.
2. Uma transação SQLite serializa a reserva, criação da intenção durável
   (equivalente a mensagem pendente) e os dois lançamentos. A chave de
   repetição é exclusiva por organização e vinculada a titular, objeto, moeda
   e valor; divergência é negada.
3. O worker interno reclama a intenção durável por mudança atômica para
   `sending`; reentrega não inicia outro envio. A chave do provedor é criada
   no servidor antes de enviar. O PSP é outro arquivo SQLite, independente:
   uma vez aceito/rejeitado, seu fato permanece canônico para a mesma chave.
4. Timeout após commit do PSP não é sucesso; estado local fica `unknown` e
   mantém a reserva. Uma interrupção após o commit externo e antes do registro
   local deixa `sending`. Reconciliação busca o fato no PSP configurado,
   confere chave/organização/objeto/moeda/valor e só então encerra a reserva.
   Ausência de fato não é rejeição: continua incerto, sem reenvio automático.
5. Aceitação transfere de reservado para externo; rejeição devolve para
   disponível. Lançamentos e estado final são confirmados em uma só transação.
   Erro entre os dois lançamentos reverte tudo. Repetição de reconciliação não
   acrescenta lançamentos.

## Invariantes verificadas

- Valores monetários inteiros positivos limitados, sem float ou bool; moeda
  isolada por conta (não há conversão cambial).
- Cada grupo de lançamento tem dois itens, mesma organização/conta/moeda,
  soma zero. Disponível, reservado e externo não ficam negativos. Auditoria
  local também compara estado da intenção aos lançamentos esperados e verifica o inverso: grupos órfãos e aberturas duplicadas não são aceitos.
- Saldo disponível não é comprometido duas vezes por solicitações concorrentes,
  com threads sincronizadas e conexões próprias SQLite; uma repetição
  concorrente da mesma chave reserva uma só vez.
- Entrega concorrente da mesma mensagem gera um único fato no PSP simulado e
  uma única liquidação. Identidades de organizações diferentes ou proprietários
  diferentes não obtêm detalhes de objetos ou lançamentos alheios, mesmo com identificadores
  iguais em organizações diferentes.
- Falhas antes de commit local, timeout após commit externo, interrupção
  entre lançamentos terminais e reconstrução das instâncias são verificadas
  separadamente. Não se presume resposta positiva em falhas.

## Resultado e limitações

Foram executados 23 métodos na primeira construção e 25 após revisão independente, todos aprovados neste
ambiente. Os dois arquivos SQLite são temporários durante o teste. A
concorrência utiliza threads reais e conexões independentes, não simula
concorrência no MongoDB. Interrupções são exceções injetadas e reconstrução
de objetos sobre arquivos duráveis; não são ensaios de perda de energia,
processos mortos à força ou falha física de disco. `count()` no PSP conta
fatos persistentes (inclusive rejeições), não dinheiro movimentado.

O esquema é um exemplo de contabilização de reservas local, com partidas
opostas por grupo, não uma implementação contábil bancária integral.
Autenticação, autorização de serviço/worker, revogação persistente de
identidade, ingressos/webhooks assinados, controle de chaves, multi-moeda
com câmbio, limites transacionais de produção, extratos reais, transações
distribuídas, recuperação operacional de envios eternamente incertos,
conciliação contábil e integridade de armazenamento contra adulteração
exigem mecanismos e revisão próprios. Identidade e fatos internos são
fixtures confiáveis, nunca entrada pública.

O mecanismo não promete entrega externa exatamente uma vez: só demonstra
propriedades delimitadas de duas bases SQLite e de um PSP que explicitamente
suporta idempotência e observação canônica. Um provedor real pode ter política
de repetição, disponibilidade, confirmação ou expiração de chaves distinta;
verificar seu contrato oficial e executar testes autorizados na infraestrutura
de staging. Nenhum provedor ou serviço externo foi usado.

A chave de intenção é compartilhada por tenant neste modelo. A rejeição por conflito não revela dados do titular, mas pode revelar a ocupação de uma chave dentro do tenant. Para requisitos mais estritos, projetar chave opaca de servidor ou escopo por conta/titular e ajustar o worker e as respostas; não afirmar isolamento completo de metadados com este exemplo.
