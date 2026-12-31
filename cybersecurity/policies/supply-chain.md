# Política de dependências e cadeia de entrega
Versão 1.0. Fontes: [SUP-1 a SUP-8](../references/infrastructure-sources.md).

## 1. Construir mapa da cadeia
Para cada repositório/artefato identifique: autor e revisor; branch protegida; origem de cada pacote; versão resolvida (direta e transitiva); scripts de instalação; runner; identidade de build; cache; registro de artefatos; identidade de publicação e de deploy; promoção staging/prod; possibilidade de rollback; dados/segredos necessários. Compare configuração declarada com configuração efetiva.

## 2. Regras verificáveis
| ID | Regra | Evidência/teste de regressão | Dono |
|---|---|---|---|
| SUP-01 | Manifestos e lockfiles coerentes, versões resolvidas estáveis quando o gerenciador suporta, origens explícitas e componentes de origem confiável. | diffs revisados de manifesto/lockfile, instalação reproduzível no ambiente permitido, registrar versão de runtime/gerenciador. | Dev |
| SUP-02 | Inventário direto/transitivo e SBOM por artefato quando aplicável; reavaliar bibliotecas sem manutenção e ambientes fora de suporte. | SBOM/inventário associado ao digest/commit + data; amostragem do artefato. | Dev/CI |
| SUP-03 | Triar advisories por versão, ecossistema, alcance, impacto e exposição; usar avisos do fornecedor e exploração conhecida como fatores de prioridade. | ferramenta/versão/base/data, advisory, pacote efetivo, decisão, mitigação e responsável; rerodar após correção. | Segurança |
| SUP-04 | Revisar novos scripts de instalação, plugins, registries, ações e código executado durante build. Reduzir privilégios e rede no ambiente de build, segundo compatibilidade. | diff de scripts e lockfile; execução em runner isolado sem credenciais reais; mudanças de origem acionam revisão. | CI |
| SUP-05 | PRs de confiança menor executam em jobs separados dos privilegiados; não processar código externo em contexto com acesso de publicação ou segredos; runner efêmero ou segregado. | eventos, permissões e runner sanitizados; validar política via PR sintético, confirmar que não há trabalho de deploy no job. | CI |
| SUP-06 | Permissões explícitas mínimas por job, credenciais curtas quando possível, condições de confiança do provedor vinculadas à identidade e ambiente autorizados; não autorizar domínio amplo de repos/branches. | exportação IAM/contextos; registro de aprovação; teste de política com identidades simuladas. | IAM/CI |
| SUP-07 | Branch/release protegida conforme plataforma: revisão de mudança sensível, checks mandatórios, revisão nova após alterações, proteção contra deleção e force push indevidos, caminhos de bypass revisados. | exportação ruleset, proteção e auditoria; demonstrar que um check reprovado bloqueia integração no ambiente autorizado. | Maintainer |
| SUP-08 | Código de terceiros em workflows pinado a commit imutável verificado no repositório correto; imagens pinadas por digest quando adequado e processo de atualização deliberada. | revisão de diff e origem/commit/digest; política de dependências; monitorar riscos novos apesar da pinagem. | CI |
| SUP-09 | Gates adequados de SAST, segredos, dependências, infraestrutura e testes funcionais críticos; nenhum gate obrigatório mascarado por sucesso artificial. | versão e saída sanitizada + código de saída e checks mandatórios; fixtures sintéticas positivas e negativas. | Segurança/CI |
| SUP-10 | Artefato aprovado identificável por commit e digest; verificar proveniência/assinatura/atestado quando suportados, promover o mesmo artefato revisado em vez de rebuild não controlado. | associação digest/commit/origem e verificação independente de política; preservar evidências. | Release |
| SUP-11 | Migrações compatíveis, mudanças sensíveis condicionadas à autorização, release rastreável, rollback ensaiado sem reativar defeito de segurança; guardar material de recuperação protegido. | roteiro e teste em staging, plano para dados incompatíveis e gates pós-publicação; documentação de pendências. | SRE/DB |
| SUP-12 | Exceções registradas e com vencimento; ferramentas que não rodaram/serviços desabilitados permanecem pendências. | responsável, escopo, regra, fundamento, evidência, controle compensatório, vencimento, aprovação independente. | Segurança |

## 3. Triage e atualização
Distinguir ausência de advisory encontrado da prova de ausência de vulnerabilidade. Registrar data/fonte da base, lockfile e versão real. CVSS isolado não determina prioridade; exposição, uso do componente e criticidade do fluxo importam. Verificar advisories do pacote/distribuição, inclusive possível backport documentado. Componentes sem patch: limitar exposição, substituir, desabilitar recurso com aprovação ou registrar mitigação e prazo. Atualizar minimamente e revisar mudanças no lockfile; não aplicar atualizações em massa sem revisão. Reexecutar regressão afetada e testes de invariantes do domínio, inclusive pagamentos/autorização quando envolvidos.

## 4. GitHub Actions (apenas se utilizado)
- Usar tarefas sem segredos nem deploy para revisão de PR com contribuição externa; evitar contexto privilegiado que execute código da contribuição.
- Configurar revisão de arquivos de workflow e políticas de branch incluindo quem pode ignorar regras. Nem toda funcionalidade existe em todo plano/repositório.
- Restringir permissões de repositório e jobs; não confiar em máscara automática de logs, pois ela não cobre todo formato possível de segredo. Não interpolar dados não confiáveis diretamente como instruções de shell.
- OIDC quando suportado: política de confiança no provedor com claims apropriadas do workflow/ambiente/identidade; habilitar emissão somente no job autorizado, depois que gates e aprovação forem satisfeitos. Token curto não resolve política de confiança ampla.
- Manter artefatos e caches de confiança distinta separados; não reutilizar uma entrada originada em contexto não confiável numa tarefa privilegiada sem validação de proveniência e conteúdo.
- Revisar ações e fixar SHA completo conforme documentação atual. Atualizar a pinagem após revisão da release e compatibilidade de runner.
- Exemplo de CI isolado em [ci-security.yml.example](../examples/ci-security.yml.example). Ele não está ativo e não instala ferramentas de terceiros automaticamente; seus testes são somente do pacote, não de uma aplicação ainda não fornecida.

## 5. Seleção de ferramentas
Para cada ferramenta externa registrar fornecedor, versão, documentação, parâmetros, fonte da base, custo/licença, formato de relatório/mascaramento, escopo e se executa código. Exemplos candidatos (selecionar conforme ecossistema e disponibilidade, não instalar automaticamente):
- SAST: CodeQL ou outra opção com regras relevantes ao framework.
- Segredos: funcionalidade nativa do repositório ou scanner local aprovado; executar com redaction e não anexar dumps.
- Dependências: ferramenta oficial do gerenciador, revisão de PR, base do ecossistema ou serviço contratado. Acesso à rede/base depende de autorização.
- IaC/container: scanner de manifesto/imagem apropriado e revisão de configuração efetiva.
- SBOM/proveniência: ferramenta do ecossistema, formato SPDX/CycloneDX conforme necessidade, verificação no momento da promoção.
Nenhuma ferramenta substitui revisão de regras de negócio, isolamento ou comportamento após falhas.

## 6. Cadência e gate
Em cada PR: surgimento de dependência/autoridade/segredo, alteração de workflow, testes relevantes. Em cada release: verificar gates críticos, revisão de dependências com base datada, origem do artefato e recuperação. Periodicamente conforme risco: dependências sem suporte, privilégios de CI, alertas, validade de exceções, runners e processo de restauração. Um alerta crítico confirmado sem mitigação, um gate ausente requerido ou uma divergência de proveniência impede aprovação técnica da entrega afetada até decisão formal do risco. O script local é auxiliar de pré-revisão, não substitui os gates reais.
