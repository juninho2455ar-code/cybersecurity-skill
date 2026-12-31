# Registro de fontes primárias — infraestrutura, segredos e cadeia de entrega

Consulta realizada em 2026-12-24 UTC (24/12/2026 no horário de Brasília), por busca/abertura das referências oficiais indicadas. A versão de documentação dinâmica deve ser reconciliada com a versão de cada projeto antes da aplicação. Não há declaração de conformidade, certificação ou reprodução integral dos manuais. As regras INF/SEC/SUP são uma síntese contextual do cybersecurity, não uma numeração oficial de NIST/OWASP/CISA.

## Infraestrutura

| Ref | Fonte primária (URL) | Versão/estado consultado | Aplicação no cybersecurity |
|---|---|---|---|
| INF-1 | [Canonical — Ubuntu security updates](https://documentation.ubuntu.com/security/security-updates/) | Documentação contínua; descreve releases, atualizações e mecanismos de manutenção | INF-05: verificar suporte e política de patching, não ignorar possíveis correções retroportadas. |
| INF-2 | [Canonical — Unnecessarily open ports](https://documentation.ubuntu.com/security/common-mistakes/unnecessarily-open-ports/) | Documentação contínua, sem versão estática na página consultada | INF-01/02: inventário de serviços e restrição da exposição. |
| INF-3 | [Canonical — Firewall](https://documentation.ubuntu.com/security/security-features/network/firewall/) | Documentação contínua; distingue mecanismos Linux por versão | INF-02: selecionar mecanismos suportados; validar camadas efetivas. |
| INF-4 | [Docker — Engine security](https://docs.docker.com/engine/security/); [Docker — Rootless mode](https://docs.docker.com/engine/security/rootless/) | Docker Engine docs contínuas, versão instalada deve ser conferida | INF-04/10/12/13: identidade, limites de privilégio, runtime/sockets, isolamento. |
| INF-5 | [Docker — Resource constraints](https://docs.docker.com/engine/containers/resource_constraints/) | Docker Engine docs contínuas | INF-07: confirmar quotas efetivas em cgroups e runtime, não apenas configuração. |
| INF-6 | [Docker — Rootless tips](https://docs.docker.com/engine/security/rootless/tips/); [Canonical — DISA-STIG compliance](https://documentation.ubuntu.com/security/compliance/usg/disa-comply/) | Documentações contínuas | INF-07/12 e plano de mudança: avaliar dependência do host e risco de remediação automática. |

## Segredos

| Ref | Fonte oficial | Versão/estado | Aplicação |
|---|---|---|---|
| SEC-1 | [OWASP — Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) | Cheat Sheet mantida continuamente, sem edição estática na página consultada | SEC-01/02/03/04/05/07: ciclo de vida, autoridade mínima, revogação, auditoria sem segredos. |
| SEC-2 | [OWASP — Cloud Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cloud_Secrets_Management_Cheat_Sheet.html) | Cheat Sheet contínua | SEC-02/03/05/07/08: soluções gerenciadas, identidade de serviço, permissões e integração com provedor. |

## Cadeia de entrega

| Ref | Fonte oficial | Versão/estado | Aplicação |
|---|---|---|---|
| SUP-1 | [NIST SP 800-218](https://csrc.nist.gov/pubs/sp/800/218/final) e [lista de publicações SSDF](https://csrc.nist.gov/Projects/ssdf/publications) | SSDF 1.1 final de 2022-02-03; listagem consultada traz 1.2 como **rascunho**, não como requisito vigente. [Rascunho 1.2](https://csrc.nist.gov/pubs/sp/800/218/r1/ipd), 2025-12-17; consulta pública encerrada. | SUP-01 a SUP-12: práticas de desenvolvimento, proteção de artefatos, revisão e resposta a falhas. Base desta versão: final 1.1. |
| SUP-2 | [CISA — Secure by Design and Default principles](https://www.cisa.gov/sites/default/files/2023-06/principles_approaches_for_security-by-design-default_508c.pdf) | Documento oficial, edição 2023 (URL da edição consultada) | Controles de segurança relevantes devem estar disponíveis desde o desenho, com responsabilidade e defaults adequados; sem transferir toda a decisão para o cliente. |
| SUP-3 | [CISA — Reducing the Significant Risk of Known Exploited Vulnerabilities](https://www.cisa.gov/sites/default/files/publications/Reducing_the_Significant_Risk_of_Known_Exploited_Vulnerabilities_20211103.pdf) e [catálogo KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) | Diretriz BOD 22-01 de 2021-11-03; catálogo dinâmico. Documento oficial consultado; **página do catálogo não acessível diretamente pela ferramenta de busca durante esta consulta**, nenhuma lista de CVEs ou estado de atualização individual verificada. | SUP-03: priorização de dependência com exploração conhecida; não importar prazos mandatórios federais dos EUA como obrigação universal. |
| SUP-4 | [NIST SP 800-204D](https://csrc.nist.gov/pubs/sp/800/204/d/final) | Final de 2024-02-12 | SUP-04/05/06/08/09/10: cadeia de software e processo CI/CD com práticas de garantia e origem dos artefatos, especialmente cloud-native. |
| SUP-5 | [GitHub — Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use); [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax); [Checkout release 7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1); [commit fixado](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) | Docs GitHub.com contínuas; release 7.0.1 e SHA completo verificados na página oficial de release/commit | SUP-04/05/06/08/09: tarefas de PR sem autoridade privilegiada, pinagem e revisão. Pinagem do exemplo é um snapshot; revalidar antes de ativar. |
| SUP-6 | [GitHub — About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) | GitHub.com docs contínuas | SUP-07: revisar quem pode alterar branches, checks obrigatórios e bypass; verificar limitações de plano e diferenças entre rulesets e regras. |
| SUP-7 | [GitHub — Dependency review](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review); [Supply chain security](https://docs.github.com/en/code-security/concepts/supply-chain-security/supply-chain-security); [Workflow artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts) | Docs contínuas | SUP-02/03/09/10: inventário, triagem de dependências, vínculo de origem e verificação de atestados; ferramentas requerem disponibilidade e configuração. |
| SUP-8 | [GitHub — Configuring OpenID Connect in cloud providers](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-cloud-providers); [OIDC reference](https://docs.github.com/en/actions/reference/security/oidc) | Docs contínuas; formato de claims pode mudar | SEC-08, SUP-06: credencial de vida curta, confiança explícita do provedor por identidade/ambiente, emissão apenas no job adequado. |

## Limites e manutenção de referências
- O uso de Docker, Ubuntu e GitHub é condicional. Para outros runtimes, SO, orquestradores ou provedores, consultar documentação primária das versões instaladas e fazer uma revisão de aplicabilidade.
- Não foi consultado estado privado de banco, VPS, nuvem nem pipeline de cliente. Nenhuma verificação de CVE de um projeto real foi executada.
- Na próxima aplicação, manter data, título, versão, link, trecho de decisão em paráfrase e justificativa da pertinência. Se a fonte não estiver acessível, registrar a lacuna, não presumir que está atualizada.
