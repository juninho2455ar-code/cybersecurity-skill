# Política de aplicação, APIs e arquivos

Política cybersecurity; os IDs AP/ARQ são locais, não identificadores oficiais. Aplicar conforme inventário e risco; controle não aplicável exige justificativa. Base de referência: [fontes verificadas](../references/api-sources.md). O escopo de testes é sempre local/sintético ou staging explicitamente autorizado.

## A. Invariantes de aplicação e APIs

| ID | Obrigação e aplicação | Evidência e regressão | Responsável sugerido |
|---|---|---|---|
| AP-01 | Inventariar rotas, verbos, versões públicas/internas, eventos, resolvers e consumidores. Declarar proprietário e desligar versões sem suporte de forma planejada. | Comparar manifesto/contrato com registradores e configuração implantada quando disponível. Rotas sem correspondência são pendência, não aprovação. | Líder backend/API |
| AP-02 | Toda ação protegida, inclusive consulta, exportação, download e tarefa, verifica identidade e permissão no servidor para operação, objeto e organização. Negação padrão. Validar novamente se contexto mudar. | Matriz papel × ação × recurso; testes positivos e de negação com contas sintéticas e efeitos persistidos. | Backend + identidade |
| AP-03 | Contrato de entrada explícito: tipo, campos, enumerações, limites, regras semânticas e tratamento de duplicatas. Não aceitar campos privilegiados em atualizações genéricas. Normalizar apenas conforme contrato, com decisões de identidade consistentes. | Schema versionado no ponto de entrada; testar entradas corretas, ausentes, campos inesperados e limites inclusivos/exclusivos. Falha não altera o estado. | Dono do endpoint |
| AP-04 | Dados usados para consultas são parâmetros, não estrutura de expressão ou identificadores livres. Operadores, ordenação e campos de seleção seguem enumerações. Para NoSQL manter construção controlada pelo servidor; evitar passar objetos do cliente como filtros. | Revisar construção das queries e escolhas fixas; teste de filtro desconhecido, escopo de tenant e parâmetros válidos. | Backend + dados |
| AP-05 | Valores não confiáveis não se transformam em código, templates arbitrários ou comandos. Se operação de sistema for indispensável, ação e argumentos devem ser definidos por contrato, sem interpretação de shell, com identidade de processo restrita. | Revisão estática da fronteira para execução e renderização; teste de valores comuns, campos não autorizados e ausência de efeitos laterais. | Backend + plataforma |
| AP-06 | A saída é construída por schema com projeção explícita por público/papel; codificação e sanitização adequadas ao contexto de HTML, URL, atributos e outras renderizações. Não depender de filtragem na entrada para proteger apresentação. | Contrato de resposta e snapshot de dados artificiais; verificar campos proibidos ausentes, conteúdo apresentado como texto quando necessário e download isolado. | Backend + frontend |
| AP-07 | Validar versão, media type, tamanho e estrutura de mensagem antes de processamento custoso. Formatos complexos só se necessários, com parsers mantidos e sem recursos externos indevidos; desabilitar extensões e desserialização de objetos ativos quando desnecessárias. | Configuração de parser/framework, teste de formato incorreto, estrutura desconhecida e limites. | Backend |
| AP-08 | Endpoints retornam códigos coerentes e erros genéricos para o cliente com correlação interna. Exceções não concedem acesso nem simulam sucesso; entradas, tokens e stack traces não vazam. | Teste de falha simulada da dependência; conferir resposta, efeito e evento interno redigido. | Backend + observabilidade |
| AP-09 | Autorização interna e autenticação entre serviços usam identidades específicas e permissões mínimas. Evento de terceiro é entrada não confiável; integração valida contrato, contexto e procedência. | Configuração de identidade de serviço e contrato; teste local com stub de origem inválida ou contexto ausente e ausência de efeito. | Backend + plataforma |
| AP-10 | Limitar consumo por operação, com teto por conta/organização e orçamento agregado conforme risco; também tamanhos, lotes, páginas, queries custosas, jobs, conexões, resposta e armazenamento. | Limites no ponto efetivo; teste determinístico no limite, acima dele e em dependência indisponível, sem inundação. | Backend + plataforma |
| AP-11 | Operações econômicas/irreversíveis mantêm estado e transições no servidor, com idempotência persistente e tratamento explícito de repetição, concorrência e resultado desconhecido. | Testes sintéticos de estado e efeitos; verificar transação e restrições persistentes com o agente de pagamentos. | Backend + pagamentos |
| AP-12 | Definir política do browser: CORS mínimo por origem confiável, credenciais apenas se necessárias, proteção CSRF conforme autenticação, cabeçalhos de segurança coerentes com o conteúdo e sem depender deles para autorizar. | Teste de configuração do framework/proxy e cliente autorizado, não autorizado; ausência de alteração de estado sem contexto da sessão. | Backend + frontend |
| AP-13 | Cabeçalhos de identidade de rede/host só são confiáveis de proxies explicitamente autorizados; remover valores externos na borda e usar origem canônica configurada para URLs sensíveis. IP é sinal, não identidade única. | Topologia, allowlist de proxy e teste de confiança com entradas artificiais no adaptador local. | Plataforma |
| AP-14 | Destinos de saída restritos por funcionalidade, protocolo, porta e identidade; impor política também na rede, sem permitir acesso a segredos/serviços internos por serviços que tratam dados externos. | Inventário de egress e configuração efetiva, revisão de política e stubs sem rede para decisões de destino. | Plataforma + backend |
| AP-15 | Timeouts totais e por etapa, cancelamento, fila limitada e retry finito com atraso e contrato de idempotência. Serviço crítico não concede o efeito se verificações falharem. | Stubs de timeout, cancelamento e resultado desconhecido; verificar contagem de tentativas e estado persistido. | Líder backend |
| AP-16 | Logs de violação de contrato, negação e consumo anormal com correlação, código de motivo e contexto mínimo; limites e alertas sem registrar conteúdo ou credenciais. | Testes locais inspecionam campos gerados e política de retenção; alerta tem responsável e ação. | Observabilidade |

## B. Redes, origens e APIs alternativas

### HTTP e agregação

- Definir shape esperado de cabeçalhos, query e body; o proxy e o origin devem interpretar a requisição de forma consistente e rejeitar ambiguidades. Bloquear verbos não utilizados no roteador. Um serviço de borda não substitui as verificações da aplicação.
- Definir versão e paginação finita, inclusive exportações e relatórios. Lotes devem autorizar cada item e definir se a operação é atômica ou parcial; documentar retorno por item sem vazar dados.
- Limites de custo devem levar em conta CPU, I/O, volume de resultado e chamadas dependentes. Limites em IP são apenas uma camada: redes compartilhadas, proxies e clientes legítimos precisam de regras adequadas. Definir política de 429 e evitar retries em cascata.
- Se rate limiter central falhar, escolher comportamento pelo risco. Operação sensível financeiramente ou de autenticação não ganha permissão pela indisponibilidade de um controle obrigatório; uma leitura pública de baixo custo pode usar fallback limitado, documentado.

### GraphQL e WebSocket (quando presentes)

- GraphQL: autorização por ação/resolver/objeto/campo, filtragem de seleção e dados na origem; custo e quantidade de operações limitados antes de processamento, com métricas por operação. Resolvers precisam de contexto autenticado. Verificar o mesmo controle em consultas e mutações equivalentes.
- WebSocket: validar origem se cliente browser, autenticar a conexão e autorizar cada mensagem/subscrição; encerrar ou cancelar ações/subscrições após revogação; limites de mensagens, banda, conexões e fila. Contexto ausente, expirado ou inconsistente deve resultar em ausência de dado/efeito.
- Cache: identidade/organização e política de visibilidade participam da escolha de chave e invalidação; não incluir segredo cru na chave. Expiração não substitui revogação se a operação requer privilégio atual.
- Jobs: verificar organização e permissão no momento de realizar ações quando relevante, limitar mensagens/repetições e proteger dados no payload. Não confiar em identidade somente porque veio de fila interna.

### Saída de rede e renderização

Evitar aceitar URLs livres quando o caso de uso pode aceitar identificador de integração. Destino provém de registro administrado, com protocolo e porta conhecidos; host e endpoint são validados de acordo com a política. Se URLs fornecidas fazem parte essencial do produto, use cliente/proxy revisado que aplica política à conexão real, inclusive resolução DNS, IPv4 e IPv6, e sem redirecionamento automático; reavalie destino de qualquer redirecionamento permitido. Não implementar um analisador improvisado de URL nem confiar em verificação isolada de string.

Isolar recuperadores e renderizadores em serviço sem segredos desnecessários, com acesso de rede mínimo por padrão, sem acesso a metadata interna ou redes de administração; se integração interna for requerida, criar autorização e identidade próprias e específicas. Aplicar TLS com validação do par. Limitar tempo e resposta, tratar conteúdo recebido como não confiável. Usar stubs locais: não conectar a redes ou hosts para verificar hipóteses.

Renderizadores de imagens/documentos, conversores e parsers podem executar trabalho complexo e acessar recursos do ambiente. Usar processos isolados, identidades de baixo privilégio, formatos permitidos, limites de CPU/memória/tempo/saída, arquivos temporários privados e nenhuma saída de rede se não exigida. Descartar ou quarentenar resultados quando o processador falhar. Escaneamento ou transcodificação ajudam conforme risco, mas não presumir que conteúdo é seguro só porque passou.

## C. Invariantes de arquivos

| ID | Obrigação e aplicação | Evidência e regressão | Responsável sugerido |
|---|---|---|---|
| ARQ-01 | Autorizar criação, leitura, substituição, exportação e exclusão no servidor; separar público/privado e tenant. Identificador opaco não equivale a autorização. | Teste com duas contas artificiais, mesmo ID ou operação em lote e negação sem vazamento. | Backend + dados |
| ARQ-02 | Permitir só formatos necessários; verificar declaração e conteúdo real por parser apropriado, além de dimensões, estrutura e quantidade conforme tipo; MIME informado e extensão não bastam. | Teste de arquivo sintético correto, tipo fora do contrato, conteúdo incompatível e estrutura inválida. | Backend |
| ARQ-03 | Limite de bytes transmitidos e processados, contagem por lote, quota por usuário/organização, espaço e concorrência. Rejeitar excesso antes de alocação relevante; não confiar em Content-Length. | Teste exato no limite e uma unidade acima; contagem de bytes no fluxo e confirmação de efeito nulo. | Backend + plataforma |
| ARQ-04 | Caminhos gerados pelo servidor; nomes recebidos apenas metadados tratados como dados; armazenamento privado não executável nem servido pelo origin principal; permissões mínimas. | Configuração de volume/storage e código; regressão do nome/sufixo permitido, permissão, tipo de objeto e separação de conteúdo. | Plataforma + backend |
| ARQ-05 | ZIP/compactados: somente se necessários. Validar membros, tipo e destino, rejeitar links/objetos especiais e caminhos ambíguos, limitar tamanho expandido real, arquivos, profundidade, tempo e espaço. Não extrair parcialmente para o destino final. | Fixtures pequenas e artificiais por tipo/formato, limite de contagem e tamanho; falha não deixa arquivos publicados. | Backend + plataforma |
| ARQ-06 | Ciclo de processamento: admissão → temporário/quarentena → validação/scan/processamento quando aplicável → publicação atômica ou estado que habilita acesso → limpeza. Estado intermediário é inacessível. | Mock de falha de leitura, disco, parser, publicação e cancelamento; verificar diretório e metadados após falha; não sobrescrever outro objeto. | Backend |
| ARQ-07 | Download exige autorização atual ou URL temporária emitida após autorização, escopo de objeto/ação, validade mínima necessária e política de revogação. Conteúdo inseguro não deve ser renderizado como página da aplicação. | Teste de contrato de expiração/ação, cabeçalhos e negação entre tenants; não registrar URL assinada. | Backend + plataforma |
| ARQ-08 | Retenção documentada, descarte de temporários e dados por política, metadados mínimos, backups coerentes com a classificação e restauração auditada. | Teste local de expiração/limpeza em objetos falsos, confirmação de ausência de objetos órfãos; documentar descarte de backups conforme ciclo. | Dados + operações |
| ARQ-09 | Se scan, conversor ou verificador obrigatório não estiver disponível, conteúdo fica pendente/quarentenado; não publicado silenciosamente. | Falhas simuladas e transições de estado; garantir que efeito não concede acesso antecipado. | Backend + operações |

### Modelo mínimo de estado de upload

`recebido` → `em_validacao` → `aprovado` → `publicado`. Qualquer falha relevante antes da publicação leva a `recusado` ou `quarentena`. Transições e reinício após interrupção devem ser idempotentes. Se storage e metadados estiverem em serviços distintos, usar estado persistente reconciliável: só conceder acesso a estado final e prever limpeza de objetos órfãos e metadados incompletos. Não assumir atomicidade entre serviços.

## D. Gate de liberação

Bloquear recomendação de liberação enquanto existir falha crítica confirmada de autorização, integridade de estado, publicação de arquivo executável/inadequado, credencial exposta, conexão externa indevida de alto impacto ou recurso sensível sem controle cuja presença seja indispensável ao fluxo. Também bloquear se um controle crítico obrigatório for desconhecido e não houver evidência alternativa suficiente. O arquiteto registra exceções temporárias, justificativa, responsável, prazo, medidas compensatórias e risco residual. Nenhuma exceção equivale a declarar o produto seguro.

Exemplos e testes locais: [upload JSON](../examples/safe_upload.py) e [regressões](../tests/test_safe_upload.py). Eles demonstram um subconjunto dos controles e não implementam serviço web, autenticação, quotas globais, scan, processamento de ZIP nem política de rede.


### Executar e entender o exemplo

Na raiz da skill, com Python 3.11+ em POSIX (biblioteca padrão):

```sh
python examples/safe_upload.py
python -m unittest discover -s tests -p test_safe_upload.py -v
```

O módulo aceita somente registros JSON UTF-8 artificiais de até 8 KiB, com dois campos de texto conhecidos, sem tipos ativos. Ele gera IDs de objetos e caminhos, grava em arquivo temporário privado, publica por link exclusivo no mesmo volume e limita leitura. A gravação usa dados reais validados, não apenas extensão ou tipo declarado. A API da demonstração pressupõe identidade previamente autenticada e autorizada pelo serviço chamador; não deve receber identificador de organização de um formulário sem autorização.

Em produção, faltam limites agregados e temporais (incluindo bloqueio de um stream lento), quota por proprietário, controle de ACL e auditoria de ação, tratamento de colisões por política, reconciliação persistente e limpeza após queda de processo/energia, fsync de diretório para durabilidade, monitoramento e controles do armazenamento. O exemplo depende de uma raiz POSIX local configurada por operador confiável, seus ancestrais não manipulados por terceiros e nenhum escritor não confiável com o mesmo UID. Não afirma resistência a um processo hostil no mesmo UID. Não suporta Windows, formato arbitrário, ZIP, scanner ou serviço HTTP. Os bytes devolvidos por `read` são dados, não conteúdo pronto para HTML. Não usar `media_type` como prova de segurança.

**Limitação confirmada na revisão independente:** limpeza após falha depende de o sistema permitir a remoção. Se disco, permissões ou filesystem impedirem a limpeza, uma integração real precisa sinalizar incidente de armazenamento, bloquear publicação e reconciliar temporários/objetos órfãos com política de retenção. A amostra não oferece garantia de limpeza nessas condições nem após queda abrupta.

**Precisão de classificação (V2):** limites de entrada de API e de arquivos compartilham princípios, mas o relatório deve distinguir AP-07 (mensagem/contrato) de ARQ-03 (arquivo, lote, armazenamento ou descompressão). Quando o fato só descreve um tamanho de entrada sem especificar arquivo, a referência de API pode ser adequada; registre a informação ainda necessária. Quando upload é explícito, vincule os controles ARQ relevantes além das regras gerais. Não force um ID se o cenário não demonstra aquela fronteira.
