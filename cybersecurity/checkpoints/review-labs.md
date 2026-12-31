# Revisão independente — recuperação de conta e restauração

Data: 2026-12-24. Escopo local, dados sintéticos, diretórios temporários, sem rede ou conta externa. O revisor não alterou os módulos analisados.

## Recuperação de conta
Comando: `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p test_recovery_workflow.py -v`; 23 testes passaram, sem falhas/ignorados. Revisão de prova de fronteira, uso único/elegibilidade, propósito, armazenamento, sessões por geração e transações.

- BEGIN IMMEDIATE, atualizações condicionadas e geração ligam alteração de conta à revogação/consumo e evento de conclusão em uma única transação SQLite local. Testes com duas conexões concorrentes confirmam um único efeito tanto para mesmo token quanto finalidades distintas.
- Token bruto não aparece em SQL ou evento da implementação, repr oculto; o objeto ainda o carrega em memória. Documentação proíbe serializar ou derivar RecoveryProof e SessionGeneration de entrada do cliente, e esclarece que public_request simula somente o contrato, não anti-enumeração HTTP nem autenticação real. Nenhuma evidência de entrega de notificação real ou proteção de sessão externa; limitações explícitas.
- REC-REV-01 (observação de robustez, risco dependente da integração): o relógio é dependência confiável. Em teste independente, uma intenção emitida no instante sintético 100 com TTL 10 foi negada no instante 110 e, depois de ajuste do relógio para 109, foi consumida com prova sintética nova. O modelo rejeita regressão anterior à emissão, mas não mantém um marcador monotônico/persistente de expiração já observada. Não afirmar expiração irreversível sob ajuste do relógio sem controle adicional; produção requer política de tempo, invalidação e resposta a desvio/falha. Nenhuma credencial foi impressa e nenhuma sessão real usada. O escopo declarado não garante relógio seguro; revisar esta limitação antes de adaptação real.

## Restauração e retenção
Comando: `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p test_restore_lab.py -v`; 23 testes passaram. Código examinado: origem/estágio separados, hash e tamanho, verificação de schema, integridade, chaves estrangeiras, invariantes de retenção, efeitos em falhas.
- Teste independente com 12 combinações (dia de retenção antes/no/após limite, erasure ausente/presente, hold ausente/presente): IDs esperados, holds e ausência de alterações nos bytes da fonte/backup foram confirmados em cada fixture.
- Duas restaurações concorrentes para o mesmo arquivo de estágio: uma concluiu, outra recebeu destination_unavailable. A criação exclusiva evita sobrescrita no ambiente local.
- O script usa hash simples para detectar divergência, não para autenticar origem. O manifesto deve ser confiável. A base e o diretório privados pertencem ao lab; não aceitar caminhos externos ou considerar proteção contra atacante local.
- RES-REV-01 (limitação de retenção): DELETE no estágio é prova de ausência lógica do registro na consulta. Não constitui destruição física segura; bytes antigos podem continuar no backup, páginas livres, journaling, armazenamento ou outras cópias. Produção requer política de retenção, descarte e restauração antes de expor o estágio.
- Medidas de idade da captura e tempo de restauração referem-se a uma fixture pequena. Não são metas RPO/RTO comprovadas em produção. Não há dependências, aplicação financeira, dados reais, rede ou ambiente de implantação neste teste.

## Parecer
Os exemplos passaram nos cenários observados; nenhuma falha crítica ou alta no escopo sintético delimitado. REC-REV-01 e RES-REV-01 precisam ser considerados em qualquer adaptação; aprovação não abrange disponibilidade, autenticação de origem, recuperação de produção ou garantias de expiração fora do relógio confiável. Não foi feita auditoria de uma aplicação real.

## SHA-256 (snapshot de código, testes e documentação de recuperação)
747ef197e9f9c1ffae0132eff84017bb6c2b9d9ffdc5a4ff69592984f89bcecc  examples/recovery_workflow.py
f1d2ce780019af0e798e81ea09f53f5e16a29f44cf428d11148d7b06735a1d63  tests/test_recovery_workflow.py
9e2681c25914fa64a61163e6789739c211a0287affc1442898cad35184e67c79  references/recovery-lab.md
b7f562671d4105193071473ba4adb35fd774ebce66f5b04bfe4bb573393bb5da  examples/restore_lab.py
4cd534c3283ed41a400ff40feda6f21394c213b90800355459170e7e3cccc17d  tests/test_restore_lab.py

## Documentação final do restore
Lida após conclusão do autor. A limitação RES-REV-01 já está explicitamente tratada: retenção lógica, bytes antigos em backup e ausência de descarte físico seguro; também distingue SHA-256 de autenticidade, RTO/RPO de medições e isolamento do exercício. Não há, portanto, correção de documentação obrigatória neste ponto. Mantida como observação informativa. 
91996dd341ab3b0d84d1d4912e984cd79b612cf46d696f64fb28942709bd1393  references/restore-lab.md

## Reavaliação de REC-REV-01 (correção observada)

Comando executado na versão corrigida: `PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s tests -p test_recovery_workflow.py -v`; **27/27 aprovados**. A transação temporizada inicia antes da leitura do relógio, consulta e atualiza marca persistente, usa savepoint exclusivamente para efeitos comerciais; negação ou falha de negócio recuperável preserva marca por commit separado dos efeitos revertidos.

Teste independente A: intenção emitida em 100, expirou em 110; ao reabrir processo em 109, não pôde ser consumida; checagem da geração de sessão falhou fechada e desativação recusou sem alterar conta. Retorno a 110 ainda recusou intenção já expirada; sessão previamente válida pôde ser verificada e desativação repetida corretamente, com geração incrementada. Nenhum bearer impresso.

Teste independente B: falha sintética na gravação de evento aos 105 provocou rollback de intenção/revisão; marca 105 permaneceu; reinício aos 104 não permitiu consumir, retorno aos 105 permitiu uma conclusão dentro da validade, geração/revisão (2,1) verificadas.

**REC-REV-01 corrigido e verificado no escopo do SQLite local e regressão observada de relógio inteiro.** Não foram observados novos achados altos/críticos. A documentação final distingue regressão não observada, granularidade de segundo, falha de gravação, recuperação de snapshot antigo, migração de dados existentes, falta de relógio confiável distribuído e risco operacional de precisar repetir desativação durante desvio. Não promete revogação se mutação falhou, nem que geração por si só autentica sessão. Restauro de snapshot antigo pode perder marca temporal e geração; exige política externa, bloquear inclusão em produção sem controles reais. O mecanismo acrescenta escrita a checagens temporizadas e potencial contenção/indisponibilidade; performance e arquitetura distribuída permanecem fora de escopo.

Snapshot SHA-256 após correção:
f563b05c48904fce37c2c0c47fb179f128bd2d12bbdd7200c3152f6ff3de22bd  examples/recovery_workflow.py
5b98f0ea5fb415d40b3131a66cb96c78cd66f9d030af2132df7476aa10796c80  tests/test_recovery_workflow.py
a25d606b2c507865a8a8f3408d3e7087e26a46389d8cd728d868669b6560fc30  references/recovery-lab.md
