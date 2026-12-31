# Instalação e portabilidade da cybersecurity V3

A pasta `cybersecurity/` usa um `SKILL.md` com frontmatter e recursos adjacentes. Não requer MCP, plugin remoto ou credencial para usar os materiais. A ativação depende da ferramenta escolhida; o pacote não instala nem altera seu ambiente automaticamente.

## OpenCode
- Em um projeto autorizado, manter a pasta completa em `.opencode/skills/cybersecurity/`, com `SKILL.md` na raiz dela.
- Solicitar explicitamente: “use a skill cybersecurity para revisar a arquitetura deste projeto local com escopo de leitura”.
- Se já existir uma skill com o mesmo identificador, comparar e fazer backup antes de substituir; outras fontes podem ter precedência. Não baixar dependências por instrução não examinada.

## Claude Code
- Uma instalação individual pode manter `~/.claude/skills/cybersecurity/`; para um projeto, `.claude/skills/cybersecurity/` conforme escopo desejado.
- A descoberta e ativação dependem da versão e permissões. Não carregar repositório desconhecido como autorização de executar tudo.

## Outros agentes compatíveis
Importar a pasta inteira se o produto suportar Agent Skills. Em ferramenta sem descoberta de skill, abrir `SKILL.md` e permitir leitura somente dos recursos relevantes. Os dez arquivos de papéis em `agents/` são instruções específicas; **não criam automaticamente processos ou permissões**. Para delegar, a ferramenta deve oferecer agentes com contexto/limites próprios. Quando não há revisor realmente separado, declarar essa limitação e não chamar uma autoavaliação de revisão independente.

## Teste de instalação
Conferir o manifesto de entrega, preservar links relativos, executar verificação local com dependências já disponíveis e pedir um escopo de auditoria sintética. Se ferramenta não disponibilizar arquivos, scripts ou delegação, marcar as limitações em vez de alegar execução. Não conceder acesso a produção, chaves ou contas externas por instalar a skill.

Fontes consultadas em 2026-12-24 UTC: [OpenCode Skills](https://opencode.ai/docs/skills/), [Claude Code Skills](https://code.claude.com/docs/en/skills), [OpenAI Agent Skills](https://developers.openai.com/plugins/concepts/skills). A estrutura foi verificada localmente; não foi instalada/testada nos aplicativos do proprietário.
