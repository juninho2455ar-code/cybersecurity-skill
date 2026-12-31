# Roteiro de coleta: API, entradas, arquivos e falhas

Preencher para a revisão autorizada. Este documento orienta coleta de evidência; não é um relatório preenchido. Use os IDs de [política](../policies/application.md) e preserve `pendente` quando não houver prova.

## 1. Identificação

- Commit/revisão: ___
- Environment permitido e controles de isolamento: ___
- Framework/proxy/storage e versões: ___
- Contas de teste artificiais, teto de carga e interrupção: ___
- Responsáveis e data: ___

## 2. Inventário de interfaces

Anotar uma linha por operação e por alternativa relevante, incluindo interfaces internas.

| Interface/método | Versão | Papéis | Recurso/tenant | Schema e campos de saída | Efeitos | Dependências | Controle/arquivo | Estado |
|---|---|---|---|---|---|---|---|---|
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ | pendente |

- [ ] Comparar rotas registradas e contrato declarado; listar rotas antigas e sem dono.
- [ ] Associar operações a papéis, escopo de objeto e estados permitidos.
- [ ] Identificar caminho direto, em lote, via fila e em outras interfaces.
- [ ] Confirmar forma de tratamento da autenticação entre serviços.
- [ ] Identificar dados que cruzam fronteira: query, body, headers, arquivos, mensagens e resultados de terceiros.
- [ ] Localizar validação de tipo, limite, campos e normalização na aplicação, não só no navegador.
- [ ] Registrar onde são feitas consultas parametrizadas e projeção de campos.
- [ ] Registrar controle de conteúdo/codificação e contrato de erros; logs mínimos.

## 3. Orçamento de recursos e falhas

| Operação | Unidade e custo | Limite | Janela/escopo | Ponto de enforcement | Falha do controle | Dono | Evidência |
|---|---|---|---|---|---|---|---|
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ |

- [ ] Limites de body, resposta, páginas, lotes, expiração, filas e conexões quando aplicável.
- [ ] Limites por identidade e agregado; tratamento de rede compartilhada.
- [ ] Timeouts e retries com máximo, orçamento total e cancelamento.
- [ ] Operação com resultado desconhecido não vira sucesso fictício; efeitos auditados.
- [ ] Cenários de falha de banco/cache/worker por stubs ou transação local.
- [ ] Estratégia de alerta e ruído com observabilidade.

## 4. Arquivos

| Tipo e finalidade | Conteúdo permitido | Limites | Processador | Armazenamento | Quem cria/lê/exclui | Retenção | Owner |
|---|---|---|---|---|---|---|---|
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ |

- [ ] Caminho externo para nome interno: entrada não escolhe destino.
- [ ] Conteúdo verificado além de extensão/media type; parser e versão revisados.
- [ ] Permissões, não execução, origem distinta quando necessário, quotas e segregação.
- [ ] Compactados: se não necessários, desabilitar; se necessários, documentar limites completos pós-expansão, contagem, tipos e descarte.
- [ ] Verificação assíncrona não libera antes de aprovar; fluxo após falha/timeout.
- [ ] Autorização no download, URL temporária restrita e expiração conforme risco.
- [ ] Limpeza de temporários, publicação exclusiva, política de reconciliação e recuperação após interrupção.
- [ ] Verificação de retenção, eliminação e descarte de cópias.

## 5. Saída de rede e browser

- [ ] Cada destino externo tem finalidade, identidade, dono, protocolo/porta e política de rede.
- [ ] Integrações não recebem credenciais ou dados que não precisam.
- [ ] Requisições externas e renderização têm timeouts, limites, política de redirecionamento e rede restrita.
- [ ] Resolução e conexão são analisadas conforme arquitetura; não fazer chamadas de diagnóstico a outros hosts.
- [ ] TLS valida o par; dependência indisponível tem fallback limitado ou negação explícita.
- [ ] CORS, CSRF, cabeçalhos de segurança e confiança de proxy são verificados conforme tipo de sessão e frontend.
- [ ] GraphQL/WebSocket ausente ou evidências específicas de identidade, autorização, custo e revogação.

## 6. Matriz de regressão de propriedades

Execute apenas com dados artificiais e infraestrutura autorizada. Para cada caso, registre comando/arquivo, estado antes/depois, resultado esperado/observado, e se passou.

| Caso | Controle | Resultado esperado |
|---|---|---|
| Operação válida com papel correto | AP-02 | efeito autorizado único; resposta mínima |
| Operação de outro tenant | AP-02, ARQ-01 | acesso negado; sem leitura ou mutação |
| Mudança de papel durante sessão/job | AP-02 | regra atual respeitada quando necessária |
| Campo desconhecido de atualização comum | AP-03 | rejeição ou descarte explícito seguro; privilégio permanece |
| Body válido no teto de bytes configurado | AP-07, ARQ-03 | aceita apenas se todos os demais critérios forem válidos |
| Uma unidade acima do teto | AP-07, ARQ-03 | rejeita cedo; ausência de efeito |
| Media type incompatível ou schema ausente | ARQ-02 | rejeita registro; sem publicação |
| Interrupção simulada do processador | ARQ-06, ARQ-09 | estado recusado/pendente; temporários tratados |
| Identificador de armazenamento já em uso | ARQ-04, ARQ-06 | arquivo prévio íntegro; sem substituição não autorizada |
| Dependência obrigatória indisponível | AP-08, AP-15 | erro controlado; nenhum efeito falso |
| Resposta de integração fora do contrato | AP-09 | entrada recusada; sem vazamento |
| Timeout com retirada/processamento desconhecido | AP-11, AP-15 | estado reconciliável; não repetir efeito |
| Registro de erro | AP-16 | correlação presente; dado sensível ausente |
| Destino não cadastrado, stub local | AP-14 | decisão local de negar; sem chamada externa |

## 7. Revisão e transição

- [ ] Relacionar controle a código/configuração/teste; listar faltas e estado de verificação.
- [ ] Registrar versão das fontes consultadas e limites de aplicabilidade.
- [ ] Separar hipóteses de achados confirmados; respeitar confidencialidade dos artefatos.
- [ ] Distinguir unidade, integração local, staging e configuração efetivamente verificada.
- [ ] Revisão de autorização em conjunto com especialista de identidade/isolamento e rede com plataforma.
- [ ] Encaminhar correções priorizadas com teste de aceite; revisor independente valida mudanças.
