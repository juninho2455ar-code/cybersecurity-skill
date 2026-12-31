# Blueprint empresarial: barreiras por fronteira

Use para um projeto SaaS ou financeiro com painel interno. Não é topologia obrigatória nem configuração pronta. Escolha conforme superfície, impacto e capacidade operacional, com base na arquitetura real. A defesa deve continuar eficaz quando uma camada isolada falhar.

## Fronteiras e critérios de aceitação
| Fronteira | Separação recomendada | Propriedade a verificar | Controles |
|---|---|---|---|
| Internet → borda | origem TLS, políticas de custo por operação, entrada pública limitada | tráfego legítimo passa; excesso sintético recebe resposta definida; origem não confia em cabeçalhos arbitrários | AP-01, AP-10, AP-13, INF-02 |
| Borda → aplicação | identidade delegada verificável, origem pretendida, request size/time bounds | chamadas diretas autorizadas e alternativas aplicam mesma regra | AP-02, INF-14 |
| Aplicação → dados | autorização por empresa/objeto e projeção de campos antes de consultar | objeto com mesmo identificador em duas empresas permanece separado em lista, item, exportação e cache | AUTHZ-01 a AUTHZ-10 |
| Painel administrativo → domínio | canal/identidades distintos quando possível, privilégio mínimo e reautenticação | papel revogado perde acesso, mudanças de privilégio registradas; botão oculto não é controle | IAM-03, IAM-07, OBS-01 |
| Worker → domínio | identidade de serviço e tarefa com escopo limitado, revalidação atual | mudança de papel/estado altera decisão; falha não produz efeito adicional | AUTHZ-01 a AUTHZ-10, RES-04 |
| Domínio financeiro → PSP | operação e destino canonizados, intenção durável, confirmação contextual | estado desconhecido não libera reserva; efeito não duplica | FIN-01 a FIN-15 |
| Serviço → segredo | alias de credencial por operação/ambiente, revogação e acesso restrito | credencial de leitura não move fundos; build e logs não expõem valores | SEC-01 a SEC-08 |
| Domínio → auditoria | produtor e armazenamento separados quando viável; transação/outbox | efeito crítico sem registro não declara sucesso; evidência não expõe segredos | OBS-01 a OBS-08 |
| Dados → backup/restore | autoridade de backup separada, cópia protegida e teste de recuperação | restauração isolada preserva invariantes e não reprocessa operações | INF-09, IR-07 |

Os IDs são internos da skill. Confirme o conteúdo exato no [catálogo](control-catalog.csv) e nas políticas, pois o mapeamento de fronteira usa temas e não equivalência regulatória.

## 1. Administração privilegiada
Privilegiar conta individual, MFA resistente a phishing quando disponível, acesso administrativo de curta duração, autorização em cada ação e trilha. Identidade administrativa não deve ser automaticamente superusuário de banco, credencial de PSP ou identidade de deploy. Serviço de suporte deve receber ações específicas, com necessidade, escopo, motivo e registro; evitar mecanismos genéricos de “entrar como cliente” que não imponham as mesmas regras. Para ações de alto impacto, requerer reautenticação recente e, se risco justificar, aprovador distinto. Definir acesso de emergência com monitoramento, expiração, controle independente e plano de restauração seguro.

**Aceitação:** uma pessoa com papel de suporte visualiza apenas campos necessários; alteração de papel é efetiva em sessão e worker; operador não se autopromove; recuperação preserva garantia; trilha informa ator, ação, efeito, horário e referência sem segredo.

## 2. Multiempresa
Tenant é resolvido por identidade do servidor e membership vigente, não por escolha livre do cliente. Persistir organização no recurso ou vínculo de acesso verificável, usar consultas contextuais, manter cache/chaves de fila segregados, assinar links temporários após decisão atual, controlar expiração e revogação. Para consultas em lote, aplicar a regra por objeto. A resposta informa somente campos permitidos. A política no banco é defesa em profundidade, nunca substituto da camada do domínio.

**Aceitação:** duas organizações com IDs iguais em fixtures; lista, detalhe, exportação, arquivo e trabalho assíncrono isolados; revogar acesso durante operação resulta em negação na fronteira sensível. Invalidar caches compatíveis com a política de revogação.

## 3. Estado financeiro
O valor e o destinatário derivam de dados autorizados no servidor. Vincular aprovação ao snapshot/versão da intenção; alteração exige nova avaliação. Usar idempotência durável de efeito, unicidade no armazenamento, transações locais e estratégia documentada para fronteiras externas. Distinguir saldo disponível, reservado e pendente. Se não houver resposta do provedor, manter estado explícito de dúvida e reconciliar. Separar solicitação, aprovação, prontidão, envio e confirmação; "pronto" não é "pago". Uma camada de registro não transforma efeito inválido em legítimo.

**Aceitação:** concorrência não excede saldo, duplicação não cria efeito extra, falha de auditoria crítica impede sucesso local, timeout não vira sucesso, mudança de destino não herda aprovação, revisões detectam diferenças de origem e diário.

## 4. Operação e recuperação
Segregar ambientes, identidades de CI, credenciais de leitura e movimentação. Documentar reversão antes de mudanças de acesso. A restauração não libera fila financeira automaticamente; comparar checkpoint, ledger, fonte externa e intervalo perdido antes de retomar. Ensaio de backup deve testar integridade e acessibilidade do arquivo; criptografia em repouso não garante recuperação. Definir proprietário e prazo para cada desvio.

**Aceitação:** runbook percorre falha local, isolamento, reversão e verificação; backpressure e retries limitados; um componente indisponível não concede acesso; RPO/RTO medidos em teste sem extrapolar prazo para produção.

## 5. Quando não existe camada suficiente
Registrar risco e hipótese, exigir evidência de comportamento, corrigir arquitetura, testar com fixtures, revisão independente e decisão técnica. Se a integração depende de serviço de terceiro, confirme responsabilidade contratual e apenas teste sandbox autorizado. Não inferir que domínio interno ou um ambiente “privado” elimina risco. 
