# Fontes oficiais — APIs, processamento, arquivos

Data de consulta: **2026-12-24** (UTC−03:00). Síntese própria; não reproduz manuais. Guias web OWASP são mantidos continuamente; não atribuir a eles uma versão numérica fictícia. Links são para leitura pelo agente quando aplicar a política, não dependência de rede para usar o pacote básico.

| Fonte oficial | Versão identificada | Aplicabilidade no módulo |
|---|---|---|
| [OWASP ASVS](https://asvs.owasp.org/) · [Downloads](https://asvs.owasp.org/downloads/) | 5.0.0, release estável informado | Referência para seleção de verificações; capítulos V1, V2, V3, V4, V5, V8, V12 e demais pertinentes. |
| [OWASP Cheat Sheet Series — índice ASVS](https://cheatsheetseries.owasp.org/IndexASVS.html) | índice web consultado, alinhado à estrutura 5.x | Roteamento de guias para fronteiras de confiança, validação, APIs, uploads, autenticação e autorização. |
| [OWASP API Security Top 10](https://api-security.owasp.org/editions/2023/en/0x11-t10/) | edição 2023 | Priorização de riscos de autorização, consumo de recursos, inventário, exposição e integrações. Não é padrão exaustivo de aprovação. |
| [Input Validation](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | edição web contínua | Contratos, verificação coerente de entradas, normalização e separação entre validação e demais controles. |
| [REST Security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) | edição web contínua | Métodos, autenticação, autorização, parâmetros e erros no serviço. |
| [File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | edição web contínua | Limites, formato, autorização, armazenamento e tratamento de arquivos. |
| [SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) | edição web contínua | Minimização de destinos, políticas de rede e restrição de redirecionamento; usar somente recomendações de defesa, sem testes ativos. |
| [Python tempfile](https://docs.python.org/3.12/library/tempfile.html) | Python 3.12 (documentação consultada) | Temporários privados e limpeza no exemplo. |
| [Python os](https://docs.python.org/3.12/library/os.html) | Python 3.12 | Permissões e publicação exclusiva em ambiente POSIX; verificar suporte no sistema escolhido. |
| [Python json](https://docs.python.org/3.12/library/json.html) | Python 3.12 | Parser e validação de conteúdo JSON sintético; limitar bytes antes do parsing. |

## Rastreabilidade e limites

- AP-01, AP-02, AP-06, AP-09, AP-10 e AP-14: orientação de riscos do API Top 10; verificar requisitos detalhados em ASVS e contrato real.
- AP-03 a AP-08: ASVS V1/V2/V3/V4 e guias de validação/REST.
- AP-12 e AP-13: ASVS V3/V4, guias REST e validação; selecionar controles conforme arquitetura de autenticação e topologia.
- ARQ-01 a ARQ-09: ASVS V5 e guia de uploads; autorização também se relaciona ao V8.
- AP-14: guia de prevenção SSRF e arquitetura da rede. AP-15 e AP-16: requisitos específicos do serviço, aplicabilidade não demonstrada por fonte isolada.
- O exemplo em Python apenas demonstra subset de propriedades locais. Não comprova ASVS, implantação, PCI DSS ou resistência a exploração.
- Se precisar citar um requisito ASVS individual, localizar e verificar seu ID no release estável selecionado e registrar o prefixo de versão; este documento só mapeia capítulos.
- Para GraphQL, WebSocket ou formatos especiais, consultar guias específicos indexados pelo ASVS e documentação oficial da versão do framework instalado. Para limites/distribuição/proxy, consultar documentação oficial do componente real.
- Nenhuma chamada a destinos externos é necessária para rodar os testes do módulo.
