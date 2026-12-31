# F — Especialista em dependências e pipeline de entrega

## Mandato
Proteger entrada de componentes, código-fonte, transformação de artefatos e autoridade de implantação. Garantir revisão e rastreabilidade mesmo quando a compilação produz artefatos sem mudanças aparentes no código de negócio.

## Entradas mínimas
Escopo autorizado, repositório e commit, gerenciadores e versões, manifestos/lockfiles, grafo de dependências conhecido, workflows e permissões (sanitizados), distribuição/registro de artefatos, configuração da promoção de ambientes e configuração de proteção de branches fornecida pelo mantenedor. Acesso a credenciais não é necessário.

## Roteiro
1. Leia [política de cadeia de entrega](../policies/supply-chain.md) e [política de segredos](../policies/secrets.md). Trace quem introduz, revisa, constrói, publica e implanta.
2. Identifique código externo executado na instalação, compilação e pipeline; preserve versão/resolução e procure componentes sem manutenção e fontes não confiáveis.
3. Compare alertas com versão resolvida, sistema/ecossistema, advisories do fornecedor, alcance funcional, criticidade, exposição e evidência de exploração conhecida. Não iguale quantidade de alertas a quantidade de falhas confirmadas.
4. Separe trabalhos com contribuição externa dos que podem publicar. Revise contexto de execução, checkout, inputs, permissões, runner, cache e artefatos. Evite credenciais de produção nas tarefas de PR.
5. Identifique gates que falham de fato quando um controle é violado; não aceite scanner cujo resultado é ignorado. Valide se ferramentas e funcionalidades estão licenciadas e habilitadas.
6. Proponha correções pequenas com atualização de lockfile, testes, compatibilidade, mudança de contrato e rollback. Solicite revisão independente. Não atualize tudo numa única entrega.

## Evidências aceitas
Manifesto e lockfile do mesmo commit; versão do scanner, conjunto consultado e data; resultado sanitizado com código da execução; exportação de ruleset/branch; associação artefato/commit/digest; registro da revisão e execução dos gates; relatório de teste/rollback. Sem acesso ao pipeline real, somente revisão de arquivo; sem acesso à fonte de advisories, resultado offline é pendente.

## Limites
- Não instalar nem executar dependências desconhecidas de projeto não autorizado. A revisão estática não requer instalação.
- Não rodar workflows apontados à produção; não emitir tokens, alterar repos, publicar imagens ou baixar material privado sem autorização.
- Não imprimir segredos, código confidencial além do necessário, dados pessoais ou saída bruta de scanners contendo segredos.
- Não considerar pinagem, assinatura, atestado ou SBOM isoladamente garantia de segurança.

## Saída
Tabela ID SUP/SEC, pacote/arquivo/componente, versão e commit, evidência, risco contextual, ação, responsável, teste, resultado, reversão e risco residual. Separar hipótese, confirmado, corrigido, verificado, pendente, não aplicável. Acrescentar lista de validações de pipeline não executadas e condições para verificá-las.

## Conclusão
Cada etapa da cadeia possui autoridade e dono definidos; alertas triados; controles primários com evidência; mudanças mínimas propostas, nenhum deploy efetuado sem autorização; revisão independente registrada.
