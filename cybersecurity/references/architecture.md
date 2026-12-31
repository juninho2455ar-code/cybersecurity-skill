# Arquitetura defensiva e inventário

## 1. Começar pelo efeito, não pelo endpoint
Inventariar aplicações e versões observadas, roteadores, endpoints/métodos, APIs alternativas, integrações, chamadas entre serviços, rotinas agendadas, webhooks, funções serverless, filas e consumidores, bancos/caches, arquivos, CDN/proxy, serviços expostos, interfaces administrativas, identidades humanas e workloads, credenciais por nome e dono (nunca valor), CI/CD e ambiente.

Para cada recurso sensível, escrever a operação que altera sua confidencialidade, integridade ou disponibilidade: exibir documento, exportar dados, alterar perfil, conceder papel, alterar destino de saque, reservar saldo, concluir pagamento, deletar recurso, executar código de manutenção. Listar todos os caminhos legítimos para a operação e responsável.

## 2. Fronteiras e camadas
```
Navegador / app (não confiável)
      | HTTPS, limitação por custo, validação no servidor
Borda e API pública
      | identidade e autorização por ação + organização + objeto
Serviço de negócio
      | política de privilégios mínimos, invariantes e transações
Banco / armazenamento / ledger
      | registro auditável, retenção e backup
Ambiente de observabilidade segregado
```
Workers, webhooks, fila e painel administrativo são fronteiras separadas. O navegador envia intenção, nunca prova de privilégios ou de pagamento. Cada segmento deve autenticar e autorizar sua identidade; comunicação interna não é permissão implícita. WAF, CDN, CAPTCHA, TTL de sessão e filtros de IP complementam, não substituem decisões. Evitar rede plana; serviço que lê relatórios não recebe credencial que altera saldo.

## 3. Matriz de risco
Para cada fluxo da tabela flows.csv, registre iniciador, identidade verificada, entrada controlada, decisão dependente, privilégio, recurso com tenant e estado, fronteira e falha esperada. Exemplo sintético:

| Operação | Identidade | Decisão | Falha segura |
|---|---|---|---|
| visualizar fatura | membro A | organização atual, propriedade da fatura, papel atual | negar se contexto não confirmado |
| reservar saque | operador A com reautenticação | saldo disponível no servidor, destino autorizado, versão do estado | sem reserva se identidade ou saldo indisponível |
| confirmar cobrança | serviço verificado do provedor | autenticidade e evento conciliado, valor e ID esperados | estado pendente até confirmação independente |
| exportar relatório | operador A | organização e campos permitidos antes de gerar e baixar | nenhuma exportação parcial exposta |

## 4. Modelagem
Para cada ativo, pergunte o que acontece com perda de identidade, autorização desatualizada, dados incorretos, operação repetida, concorrência, perda de logs, falha externa, configuração incorreta e vazamento de credencial. Defina a barreira em cada camada e um resultado esperado observável. A hipótese deve ser específica à arquitetura; não coletar informações reais desnecessárias. Registre ameaça, ativo, fluxo, barreira, evidência e responsável no [registro de ameaças](../templates/threat-register.csv); consulte o [exemplo empresarial fictício](threat-model-worked.md).

## 5. Compromisso e isolamento
Tornar o limite de impacto explícito: quantos tenants dependem do mesmo serviço, que privilégios seu processo detém, quais dados ficam expostos se uma conta for comprometida, qual chave pode ser revogada sem interromper tudo. Aplicar segregação de funções e aprovações adicionais a mudanças de privilégio e operações financeiras conforme risco. Definir RTO/RPO com dono; evidenciar restauração, não apenas existência de backup.

## 6. Mudança e aceitação
Antes de implementar: versão base, teste que reproduz condição de modo legítimo/sintético, plano de rollback, dono. Depois: diff, teste positivo, teste de negação, erro/falha de dependência e efeito parcialmente concluído se aplicável. Mudança de alto risco exige revisão independente. Verificar todas as alternativas mapeadas, não só caminho feliz.
