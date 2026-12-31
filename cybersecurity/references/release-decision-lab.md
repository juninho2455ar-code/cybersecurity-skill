# Laboratório: decisão de liberação vinculada a evidências

## Finalidade e escopo

Este laboratório local demonstra uma decisão negativa por padrão para mudanças
de alto risco. Não implanta aplicações, não chama GitHub, não autentica usuários,
não executa código de terceiros e não aplica configurações à infraestrutura.
Todos os atores, artefatos, achados e relatórios são fixtures sintéticas em memória.
O código é Python 3.11+ usando apenas a biblioteca padrão.

- Implementação: [release_decision.py](../examples/release_decision.py).
- Testes: [test_release_decision.py](../tests/test_release_decision.py).
- Política relacionada: [supply-chain.md](../policies/supply-chain.md).
- Referências complementares: [infrastructure-sources.md](infrastructure-sources.md).

`Decision(eligible=True)` significa somente que o **snapshot sintético** satisfez
esta política na hora informada. Não é autorização reutilizável, certificado de
segurança, prova de ausência de vulnerabilidades nem comprovação de deploy.

## Fronteiras de confiança

| Origem | Pode controlar | Não deve controlar |
|---|---|---|
| Autor | Proposta da mudança e revisão candidata | Própria aprovação independente; resultados observados; inventário canônico |
| Runner de testes confiável | Resultado, horário e referência de execução | Identidade do revisor; exceções de risco |
| Revisor autenticado | Revisão exata do snapshot, revogação | Alteração silenciosa da evidência revisada |
| Responsável por risco | Exceção limitada e revogável | Exceção para achado alto/crítico aberto nesta política |
| Adaptador IAM interno | Papel, estado ativo, época de identidade | Aceitar papéis enviados pelo navegador como verdade |
| Executor de promoção real | Operação autorizada e auditada | Reutilizar resultado antigo sem revalidar |

Os dicionários de `ReleaseLab` representam esses serviços confiáveis, mas **não os
implementam**. Quem consegue editar esses dicionários pode fabricar evidências.
Não exponha o laboratório diretamente como endpoint de aprovação.

## Modelo e regras verificáveis

1. O manifesto exige ID, digest dos bytes, autor/época, revisão, horário,
   referências únicas de testes e plano de rollback.
2. A política fixa exige `authorization`, `security-regression` e `rollback`.
   O autor não consegue reduzir esse conjunto retirando um teste do manifesto.
   Checks adicionais declarados também precisam passar.
3. Cada teste deve ser observado, `passed`, para o digest exato, com referência
   não vazia, posterior à criação da mudança, não futuro e não expirado.
4. Rollback exige destino anterior diferente do candidato, referência e ensaio
   observado aprovado para o candidato exato. Um texto “tem rollback” não basta.
5. O inventário canônico de achados para o digest precisa corresponder ao
   manifesto: omitir um achado conhecido bloqueia a decisão.
6. Achado `corrected` sem verificação não é aceito. `verified-fixed` é uma
   afirmação do adaptador confiável, que numa integração real exige reteste.
7. Achados altos/críticos abertos bloqueiam; baixo/médio aberto exige exceção
   válida, explicada e com referência de controle compensatório.
8. Exceções vinculam achado, digest, responsável e época. Precisam de prazo,
   não podem estar revogadas e não podem ser aceitas pelo próprio autor.
   No instante `now == expires_at`, a exceção já não vale.
9. A revisão se vincula por SHA-256 ao manifesto **e aos snapshots exatos** de
   testes, rollback, achados, exceções e identificador da política.
   Trocar relatório mantendo o mesmo ID invalida a aprovação.
10. Um revisor distinto do autor, com papel atual, identidade ativa e época
    atual, deve revisar esse snapshot. Revisão revogada/expirada não vale.
11. Os resultados e ensaios devem existir antes da revisão; nenhuma aprovação
    antecipada de um relatório futuro é aceita.
12. Mudança de digest, revisão, evidência, papel, época ou revogação exige uma
    nova avaliação. A avaliação não altera registros nem causa efeitos externos.

Os limites de exemplo são 24 horas para evidências e 1 hora para revisão. São
parâmetros didáticos, não valores universais recomendados para toda empresa.
Clock vem do chamador interno e deve ser confiável, nunca do request público.

## Fluxo de uso

```bash
python -B -m unittest discover -s tests -p test_release_decision.py -v
```

A fixture `setUp` mostra uma mudança válida com três evidências, rollback,
autor e revisor distintos. Os testes alteram uma propriedade de cada vez e
conferem os motivos da recusa. Não são exigidas credenciais ou dependências.

Para incorporar os princípios em um projeto real:

1. Escolher política por risco e incluir requisitos de migração, integridade
   financeira, autenticação, isolamento e desempenho realmente aplicáveis.
2. Obter resultados de runners autorizados; preservar IDs, logs redigidos,
   versão de teste, digest do artefato e procedência dos relatórios.
3. Manter inventário de achados fora do controle exclusivo do autor.
4. Registrar revisão do snapshot completo por identidade independente.
5. Revalidar estado IAM, exceções, revisão e artefato no ponto de promoção,
   numa transação/controle de concorrência apropriado à plataforma.
6. Promover **os mesmos bytes revisados**, sem reconstrução silenciosa.
7. Registrar a decisão em auditoria persistente e tratar falha da auditoria
   conforme a política de operações críticas; conservar recuperação disponível.

Não copie as fixtures de aprovação como mecanismo de autenticação. Não aceite
`observed`, `verified-fixed`, `reviewer` ou `roles` enviados pelo cliente.

## Evidência executada

Em 2026-12-24 UTC, o comando acima executou **38 métodos de teste**, todos
aprovados no ambiente local. Diversos métodos usam subcasos; não são contados
como “sites” ou vulnerabilidades descobertas. Os casos incluem:

- caminho positivo e avaliação sem efeitos colaterais;
- alteração de artefato, manifesto e evidência sob o mesmo identificador;
- autor/revisor iguais, revisor desativado, retirada de papel e época alterada;
- revogação de aprovação que anteriormente passava;
- testes ausentes, ignorados, falhos, futuros, antigos ou de outro artefato;
- rollback ausente, não observado, malsucedido ou incompatível;
- achados conhecidos omitidos e inventário corrompido;
- alto/crítico não excepcionável, correção sem reteste, correção verificada;
- exceção válida, expirada exatamente no limite, revogada ou sem responsável atual;
- metadados inválidos e varredura combinatória de falhas de testes obrigatórios.

Resultado: comportamento funcional deste exemplo validado por sua suíte local.
Revisão independente do pacote permanece separada; o implementador não é a
única fonte de aprovação final. Esses testes não executam scanners, não atestam
qualidade dos testes de uma aplicação real e não auditam um site externo.

## Limitações e riscos residuais

- Estado volátil, sem banco, persistência de auditoria, autenticação ou trilha
  de identidade. Não é resistente a alteração pelo processo hospedeiro.
- Sem transação entre avaliação e deploy: não resolve TOCTOU em produção.
  Um resultado positivo anterior fica obsoleto após qualquer mudança relevante.
- SHA-256 é usado somente para identidade de bytes/metadados. Não fornece
  autenticidade, assinatura, identidade humana ou procedência do build.
- Evidência `passed` é um registro sintético, não valida que um runner foi
  honesto nem que a cobertura dos testes é suficiente.
- Achados `verified-fixed` dependem de verificação real e independente no
  adaptador. “Nenhum achado” não equivale a “aplicação segura”.
- Rollback aqui comprova formato/estado de fixture; não restaura infraestrutura,
  não garante reversibilidade de migração, nem recuperação de dados.
- Política considera uma revisão independente, não múltiplas alçadas. Uma
  organização pode exigir dois revisores e segregação por equipe.
- Não há prova formal, garantia de segurança bancária ou certificação automática.

## Rastreabilidade de controles

| Controle | Mecanismo local | Evidência |
|---|---|---|
| SUP-07 | Revisor atual, distinto, revogação e snapshot | `test_self_review_rejected_even_with_role`, testes de revogação/época |
| SUP-09 | Checks fixos e evidência observada | `test_all_required_checks_mandatory`, varredura de falhas |
| SUP-10 | Digest dos bytes e binding do snapshot | `test_artifact_change_invalidates_review_and_tests`, substituição de referência |
| SUP-11 | Rollback ensaiado e revisão candidata | `test_rollback_required_and_observed`, manifesto alterado |
| SUP-12 | Exceção rastreada, limitada e expirada | `test_expiry_boundary_revokes_exception_without_edit`, casos negativos |

## Fontes e aplicabilidade

Referências públicas da pesquisa do pacote; consulta registrada em 2026-12-24.
Este arquivo não afirma uma auditoria de conformidade a todas as cláusulas.

- NIST SP 800-218, SSDF **v1.1 final** (2022): proteção do software, revisão,
  testes e resposta a vulnerabilidades.
  https://csrc.nist.gov/pubs/sp/800/218/final
- NIST SP 800-204D, **final 2024-02-12**: integração da segurança da cadeia de
  software ao CI/CD; aplicável à separação e rastreabilidade do build/promoção.
  https://csrc.nist.gov/pubs/sp/800/204/d/final
- GitHub Docs, documentação contínua sem versão fixa: uso seguro de Actions.
  Referência para adaptadores futuros, não configuração aplicada pelo laboratório.
  https://docs.github.com/en/actions/reference/security/secure-use
- GitHub Docs, proteção de branches e revisões obrigatórias, documentação
  contínua. O exemplo não cria branch rules ou requer GitHub.
  https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches

Versões, data de consulta e registros mais amplos estão em
[infrastructure-sources.md](infrastructure-sources.md). SSDF v1.2 em discussão
não deve ser rotulado como final sem consultar o estado oficial atualizado.

Revisão V2 detectou que uma seleção antiga de testes poderia omitir resultado mais recente no registro de evidência. Agora cada verificação exigida precisa apontar para a evidência canônica mais recente do digest, incluindo resultados não aprovados; empate ambíguo bloqueia. Alterar o conjunto de evidência exige nova revisão vinculada ao manifesto. Um registro de testes real precisa de integridade, identidade do produtor, relógio e governança; a comparação local não autentica o registro. 
