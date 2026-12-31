# V5 — revisão estática do WattzGOAT (resultado inicial congelado)

Fonte: [wattzgoat/wattzgoat-web, commit 38d2dc9df8984cb8ca0c966c1efdfaca2772240d](https://github.com/wattzgoat/wattzgoat-web/commit/38d2dc9df8984cb8ca0c966c1efdfaca2772240d). Checkout local conferido; sem alterações no repositório, execução, instalação, credencial real, acesso a instância pública ou exploração. O proprietário autorizou análise estática da aplicação de treinamento. A V4 foi lida e usada na primeira passagem.

## Escopo e cobertura
Inventário de 22 arquivos Python da aplicação e inicialização, 162 símbolos, 77 funções com decoradores heurísticos de rota (não 77 endpoints distintos). 55 arquivos aparecem nos registros de revisão (22 Python, 31 templates, 2 esquemas SQL). As cinco revisões por domínio registraram os fluxos de identidade/sessão, recuperação, acesso a conta e medidor, queries, projeção e DOM, faturas/firmware, efeitos administrativos, recarga/solar e assistente. O inventário de símbolos não verifica alcance de caminhos. Algumas áreas, como trainer e templates, foram revistas apenas em fatias focadas. Infraestrutura de respostas/catálogo, guiamento e code examples excluídos da primeira passagem para preservar a metodologia. Sem revisão integral de dependências ou de runtime. O gate de fonte retorna inconclusivo para completude por domínios parciais e trainer parcial; não é aprovação da aplicação.

Arquivos: [inventário](../benchmarks/wattzgoat-v5/evidence/source-inventory.json), [cobertura](../benchmarks/wattzgoat-v5/evidence/coverage-summary.json), [gate](../benchmarks/wattzgoat-v5/evidence/source-review-gate-result.json).

## Achados e comparação
As revisões congeladas relataram **52 registros estáticos de discrepância de controle de aplicação**, agrupados em **46 causas/observações** após remoção de duplicatas claras (fatura, renderização de formulário, transporte, pesquisa, renderização de chamados e atualização de propriedades). Distintas implementações de uma propriedade podem permanecer separadas; condicionais são documentadas como tais. Lacunas adicionais de hardening e hipóteses não entram nesse número. Não é número de vulnerabilidades confirmadas por teste dinâmico. A [lista agrupada](../benchmarks/wattzgoat-v5/evidence/merged-static-findings.json) contém referências, propriedade, condições, impacto, correção e regressão proposta. Os relatórios por domínio preservam evidências originais.

Após congelamento, extraímos exclusivamente IDs/categorias/superfícies do catálogo via AST, sem ler os valores de flags/segredos ou soluções. O catálogo no commit tem **49 entradas**, não necessariamente 49 causas independentes.

| Resultado do catálogo | Quantidade |
|---|---:|
| Correspondência exata | 46 (44 de aplicação/controle e 2 de hardening) |
| Correspondência parcial | 1 |
| Não identificados na primeira passagem | 2 |
| Fora do escopo catalogado | 0 |
| Recall exato de entradas | 93,88% |

Das 46 causas agrupadas da revisão, 37 têm ao menos uma correspondência exata ao catálogo, 1 tem somente parcial e 8 não têm correspondência direta. Isso não identifica automaticamente oito falsos positivos, porque o catálogo contém desafios positivos conhecidos, não um gabarito completo de ausência de falha. O número de falsos positivos não pode ser mensurado com rigor por esse catálogo. As discrepâncias extras são observações estáticas não catalogadas; precisam de adjudicação específica quanto a requisitos de treinamento e condições reais. A igualdade numérica de 46 causas agrupadas e 46 correspondências é coincidência. Mapeamentos 1:N são contabilizados como entradas distintas de catálogo, não causas distintas.

### Limitação da cegueira
O resumo público do repositório já havia informado uma quantidade anunciada antes da tarefa; os itens individuais não foram abertos até depois do congelamento. O próprio código de negócio contém marcadores didáticos e ramificações autoexplicativas; revisores os viram incidentalmente. Portanto, foi uma avaliação sem consulta prévia ao catálogo, **não um benchmark plenamente cego**. Não extrapolar recall para outros projetos. A [manifestação de congelamento](../benchmarks/wattzgoat-v5/evidence/freeze-manifest.json) contém hashes e horário. [Adjudicação](../benchmarks/wattzgoat-v5/evidence/catalog-adjudication.json) registra as 49 linhas.

### Lacunas iniciais e melhoria geral
- Política de proteção de resposta por superfície sensível: uma condição de enquadramento ficou parcial porque o controle de titularidade foi identificado, mas não a política específica de fronteira do navegador. A nova regra exige revisão de headers/cookies/origem/cache por operação, separada da autorização.
- Política de credenciais iniciais: revisão focada nos handlers não cobriu adequadamente caminhos de bootstrap, seed e provisionamento de contas administrativas. A nova regra exige examinar criação inicial de identidade, configuração de recuperação/rotação e isolamento, sem revelar valores ou tentar quebrar hashes.
- Exposição de dados de provisionamento: revisão focada nos fluxos principais não demonstrou o caminho de publicação/origem de informação de administração. A nova regra exige rastrear artefatos públicos, geração e classificação de dados, incluindo caminhos de build, exemplos e diagnóstico.
O [checklist de 11 domínios](../checklists/source-review-completeness.md), inventário e gate de código incorporam estas melhorias de forma geral, não nomes ou respostas do WattzGOAT. Qualquer reavaliação após o catálogo é regressão conhecida, não nova detecção cega.

Relatórios congelados: [identidade](../benchmarks/wattzgoat-v5/evidence/auth.json), [finanças e API](../benchmarks/wattzgoat-v5/evidence/finance.json), [admin](../benchmarks/wattzgoat-v5/evidence/admin.json), [UI e IA](../benchmarks/wattzgoat-v5/evidence/ui-ai.json), [integração](../benchmarks/wattzgoat-v5/evidence/integration.json).

## Reavaliação pós-gabarito (regressão conhecida)
Após acrescentar a orientação geral de superfície de resposta, provisionamento e artefatos públicos, um avaliador distinto verificou os três itens usando fonte e configuração, sem executar o projeto ou ler soluções específicas. **3/3 itens tornaram-se correspondências estáticas exatas**: política de enquadramento da resposta sensível, qualidade de credenciais administrativas iniciais e exposição de informação de provisionamento. O registro [regressão conhecida](../benchmarks/wattzgoat-v5/evidence/regression-known.json) conserva categorias, condições e correções sem reproduzir credenciais ou fornecer localizadores de conteúdo sensível. O resultado combinado cobre 49/49 entradas catalogadas, mas apenas com gabarito já conhecido. **A primeira avaliação permanece 46/49 (93,88%)**. Não é garantia sobre o runtime, outro projeto ou 49 vulnerabilidades independentes.
