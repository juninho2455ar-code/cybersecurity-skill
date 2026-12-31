# Política de resiliência e limites de impacto

Para cada efeito externo ou operação crítica, classificar a confirmação como **pendente**, **confirmada**, **rejeitada** ou **indeterminada**; a API não deve converter timeout em sucesso. A semântica de resposta e recuperação depende da operação e do contrato do provedor.

| ID | Falha / invariante | Comportamento esperado | Evidência de regressão | Dono |
|---|---|---|---|---|
| RES-01 | Banco indisponível ou transação interrompida | Negar/adear mutações que exigem autorização e persistência; rollback local, não simular sucesso; leitura pública em cache só se aceita | Simulação local de indisponibilidade e interrupção, estado final e mensagem ao cliente | Backend/dados |
| RES-02 | Cache perdido, desatualizado ou isolamento alterado | Revalidar dados de autorização na fonte confiável; chave de cache contextual, invalidação e vida limitada; indisponibilidade não promove papel | Duas organizações e mudança de papel em fixtures; verificar ausência de acesso após revogação | Identidade/backend |
| RES-03 | Timeout de serviço externo após envio | Preservar referência e estado indeterminado; consultar fonte autoritativa com intervalo limitado; não gerar novo efeito sem regra de idempotência | Stub com efeito aplicado e resposta perdida; verificar reconciliação sem duplicação | Integrações/financeiro |
| RES-04 | Mensagem repetida, parada de worker e mensagens fora de ordem | Processamento idempotente persistente, estados válidos, ACK após efeito durável; retries classificados e DLQ com responsáveis | Fixture de mensagem repetida e interrupção entre commit/ACK | Workers |
| RES-05 | Permissão muda durante ação sensível | Revalidar contexto no ponto de efetivação; se necessário, vincular decisão à transação/versão; interromper se contexto mudou | Alterar papel entre solicitação e efetivação em teste de integração local | Autorização |
| RES-06 | Implantação parcial ou falha de migração | Compatibilidade entre versões, plano de reversão e migração recuperável; não liberar regras parcialmente aplicadas | Exercício isolado de upgrade/reversão; testar compatibilidade e invariante | Plataforma |
| RES-07 | Gravação obrigatória de auditoria falha | Para efeito local, rollback atômico; para efeito externo, evitar início se falta trilha exigida; se efeito já pode ter ocorrido, estado indeterminado e conciliação | Testar indisponibilidade da tabela/audit sink; conferir estado local, retorno e recuperação | Backend/segurança |
| RES-08 | Capacidade da fila, disco, CPU, memória ou conexões esgotada | Limitar admissão e concorrência, backpressure, timeout, modo reduzido; reservar capacidade para recuperação; não suprimir controle | Stub de capacidade/limite em local sem carga deliberada; confirmar rejeição segura | Plataforma |

## Limites operacionais
- Identificar quais funções ficam disponíveis em modo degradado. Leituras sem risco (ex.: página de status sem dados pessoais) podem continuar; mutações de privilégios, transferências e exportações protegidas exigem pré-condições válidas.
- Definir timeout por dependência conforme SLO e impacto, orçamento de retries por solicitação/tarefa, atraso progressivo com jitter e limites de paralelismo; retornar estado útil se a janela se esgotar. Não repetir erros permanentes, falhas de autorização ou transações com efeito desconhecido sem confirmação.
- Delimitar domínios de falha: identidades técnicas distintas, escopo por fila/serviço, política de rede e permissões de banco, recursos separados por ambiente. Testar indisponibilidade de um componente, não uma carga destrutiva.
- Documentar dependências de restauração (identidade, segredos, chaves, relógio, DNS, banco, filas, backups, observação). Testar recuperação isolada antes de mudanças irreversíveis.
- Medir RTO (tempo-alvo de retorno) e RPO (perda de dados tolerada) por fluxo. São objetivos do proprietário, não números fixos prometidos pela skill. Verificar com relógio, janela do backup, consistência lógica e dados efetivamente recuperados.
- Um processo saudável não comprova autorização íntegra nem saldo correto. Para liberar retorno de ações sensíveis, exigir os testes dos controles específicos e decisão explícita de retorno.

## Evidências
Registrar versão, escopo, estado antes/depois, falha simulada, observação, retorno, registro de auditoria, efeito parcial, ação de recuperação, retries e limitações. Testar falhas em ambiente autorizado e isolado, nunca provocar indisponibilidade em produção. Fontes: [IR-S01, IR-S02, IR-S04 e IR-S06](../references/incident-sources.md).
