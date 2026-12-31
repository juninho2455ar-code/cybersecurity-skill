<p align="center">
  <img src="assets/logo.png" width="220" alt="Logo da skill cybersecurity">
</p>

<h1 align="center">cybersecurity</h1>

<p align="center">
  <strong>Engenharia de Segurança Avançada para agentes de IA</strong><br>
  Skill defensiva V7 para aplicações web, SaaS multiempresa, APIs, painéis administrativos e plataformas financeiras.
</p>

<p align="center">
  <img alt="Versão" src="https://img.shields.io/badge/vers%C3%A3o-7.0-0891b2">
  <img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-059669">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-2563eb">
  <img alt="Node" src="https://img.shields.io/badge/Node-22%2B-16a34a">
</p>

## O que é

Uma skill portável e defensiva para revisar arquitetura, desenvolver com segurança, auditar com evidências e corrigir vulnerabilidades de forma verificável. Ela combina instruções para agentes, especialistas por domínio, políticas, checklists, runbooks, laboratórios sintéticos, benchmarks e uma suíte extensa de testes.

A skill trabalha somente com código e configurações fornecidos pelo dono, dentro de escopo autorizado. Não é uma ferramenta ofensiva, não promete invulnerabilidade e não substitui validação em ambiente real.

## Destaques da V7

- Revisão de código com cobertura, evidências sanitizadas e gates de aprovação
- Modelagem de ameaças e matriz papel × ação × recurso
- Isolamento multiempresa e autorização por objeto
- Identidade, sessões, recuperação de conta e administração
- APIs, uploads, arquivos, exportações, webhooks e filas
- Fluxos financeiros, ledger, idempotência, alçadas e reconciliação
- Infraestrutura, CI/CD, dependências, segredos e hardening
- Observabilidade, resposta a incidentes, backup e restauração
- Laboratórios Python, Node, FastAPI opcional e MongoDB opcional
- Benchmarks e evidências de revisão em aplicações de treinamento

## Instalação

Clone o repositório e copie a pasta `cybersecurity/` para o diretório de skills do seu agente.

```bash
git clone https://github.com/juninho2455ar-code/cybersecurity-skill.git
cp -R cybersecurity-skill/cybersecurity ~/.codex/skills/cybersecurity
```

Para outros agentes compatíveis, importe a pasta `cybersecurity/` inteira ou forneça `cybersecurity/SKILL.md` junto dos arquivos referenciados. Veja [portabilidade](cybersecurity/references/portability.md).

## Uso

```text
$cybersecurity revise este projeto web local, apenas leitura por enquanto;
faça inventário, matriz de acesso, cobertura e relatório de riscos com evidências.
```

## Validar localmente

```bash
cd cybersecurity
python -B scripts/verify_manifest.py
python -B scripts/verify_all.py
```

Requisitos principais: Python 3.11+ e Node.js 22+ para os laboratórios Node. A suíte padrão usa bibliotecas padrão; integrações opcionais só rodam com dependências já instaladas e aprovadas.

## Estrutura

```text
cybersecurity/
├── SKILL.md          # instruções principais da skill
├── agents/           # especialistas por domínio
├── policies/         # políticas defensivas
├── checklists/       # verificações de release e domínio
├── runbooks/         # resposta a incidentes
├── references/       # arquitetura, fontes e laboratórios
├── examples/         # exemplos sintéticos
├── scripts/          # validadores e ferramentas locais
├── templates/        # escopo, inventário, achados e relatórios
├── benchmarks/       # evidências e cenários de avaliação
└── tests/            # testes automatizados
```

## Segurança e limites

- Use apenas em sistemas próprios ou com autorização explícita.
- Não execute testes invasivos em produção.
- Não inclua segredos ou dados reais em relatórios e evidências.
- Exemplos são sintéticos e didáticos; adapte e valide antes de usar em produção.
- Consulte [SECURITY.md](SECURITY.md) para relatar problemas neste repositório.

## Documentação completa

A documentação detalhada da skill está em [`cybersecurity/README.md`](cybersecurity/README.md), e o relatório da versão em [`cybersecurity/DELIVERY.md`](cybersecurity/DELIVERY.md).

## Licença

MIT. Veja [LICENSE](LICENSE).
