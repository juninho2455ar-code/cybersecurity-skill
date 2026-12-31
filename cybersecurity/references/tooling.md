# Ferramentas de CI e relatório sem vazamento

A skill não contém executáveis de terceiros nem exige conta externa. Use ferramentas instaladas e aprovadas no projeto somente após verificar origem, versão, licenças, permissões, configuração e se enviam código/metadados a terceiros. Não executar instalação automática, scans externos, publicação de relatórios ou correções indiscriminadas. Use ambiente isolado aprovado, entrada sanitizada e segredos ausentes.

## Escolher uma verificação apropriada
| Verificação | Opção ilustrativa | Evidência mínima |
|---|---|---|
| SAST | CodeQL ou Semgrep com regras locais revisadas; escolher por linguagem e licença | versão, conjunto de regras, commit e escopo, arquivos ignorados, falha ou sucesso de execução, triagem manual |
| segredo em fonte | Gitleaks ou serviço aprovado, relatório totalmente redigido e escopo local | regra e referência de localização interna sem valores; se real, conter/rotacionar conforme runbook, não validar o segredo utilizando-o |
| dependências | ferramenta do gerenciador, inventário SBOM e fonte de advisories | lockfile/versão, base/data, dependência/alcance, falso positivo, correção e regressão; não rodar fix automático |
| IaC | ferramenta aprovada adequada a HCL/YAML/manifestos | configuração e política efetiva, diferenciar host inacessível e manifestação pretendida |
| invariantes | testes do domínio e regressões sintéticas | condição, resultado real, versão, ambiente e revisão |

Se uma ferramenta está indisponível, marcar pendência. Uma saída sem achados não é prova: escopo, regra, versão e falhas da ferramenta mudam sua cobertura. Não envie código privado ou relatório para serviço de terceiros sem autorização específica. npm audit, por exemplo, consulta o registry e envia informações da árvore de dependências, logo não faz parte das verificações offline padrão. CI em runner hospedado pode ter rede; observar política real de isolamento.

## Usar relatório já obtido e autorizado
Os scripts não executam scanners:
```sh
python -B scripts/summarize_scan.py sarif caminho/local/sanitizado.sarif
python -B scripts/summarize_scan.py npm-audit caminho/local/sanitizado.json
```
Aceita subconjunto SARIF 2.1.0 com runs/results e npm audit schema 2 (agregados declarados). Saída contém somente contagens por faixa fornecida, jamais mensagens, IDs de regras, caminhos, nomes de dependências ou valores. Tamanho de entrada limitado pelo leitor JSON. Falha ou relatório incompleto gera pendência; retorno 0 significa apenas que o parse foi realizado. Para SARIF, `level` não é gravidade confirmada; a falta de `executionSuccessful` é contabilizada explicitamente. Tooling de análise, severidades e falsas detecções precisam de revisão real. Não use este script para aceitar risco ou eliminar achados. Para gate, preencher evidências no [registro](../templates/review-template.json).

## Fontes oficiais
Consulta 2026-12-24 UTC; documentação contínua, confirmar versão efetivamente instalada.
- [GitHub CodeQL e code scanning](https://docs.github.com/en/code-security/concepts/code-scanning/code-scanning), [SARIF 2.1.0 suportado](https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support).
- [Semgrep Community Edition](https://docs.semgrep.dev/customize-semgrep-ce) — configurações, sem presumir comportamento de rede.
- [Gitleaks](https://github.com/gitleaks/gitleaks) — fonte oficial e opções de redação; verifique que todos os artefatos estão efetivamente redigidos.
- [npm audit](https://docs.npmjs.com/cli/commands/npm-audit/) — consulta registry e descreve dependências; autorização de rede e privacidade necessária.
