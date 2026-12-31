# Laboratório de recuperação: intenção única transacional

**Finalidade:** complementar os exemplos de identidade e autorização com uma etapa de recuperação durável em SQLite. Demonstra IAM-02, IAM-03, IAM-04 e IAM-07, parcialmente IAM-10. Não é serviço de recuperação de contas implantável. Sem credenciais/senhas reais, contatos pessoais, troca de e-mail, autenticação de fatores, envio de link, rede, provedores, endpoints HTTP ou alteração em produção.

**Arquivos:** [exemplo Python](../examples/recovery_workflow.py), [testes](../tests/test_recovery_workflow.py). Requer Python 3.10+ (stdlib com sqlite3), sem instalação de dependência. Da raiz da skill:

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_recovery_workflow.py' -v

O teste cria suas próprias bases SQL temporárias contendo contas sintéticas (acct-a, acct-b, acct-admin) e as remove após execução. O caminho da base informado à classe deve ser um arquivo local novo sob controle do ambiente de teste; nunca apontar para a base de uma aplicação real.

## Fronteira essencial de confiança

A função public_request representa **somente o contrato de uma resposta pública uniforme**, independentemente de o identificador ter conta. Não faz consulta, não cria intenção, não despacha notificação nem promete um procedimento de entrega real. A existência de conta não se conclui pelo teste desse contrato; implementação HTTP real ainda exige verificar código, temporização, quotas e canais laterais.

Os métodos internos que recebem RecoveryProof e SessionGeneration pressupõem que um adaptador de autenticação confiável já realizou verificações reais. Estes dataclasses são fixtures, não provas criptográficas e não podem ser produzidos com campos de uma solicitação do cliente. Prefixar método com sublinhado em Python não constitui uma barreira de segurança. A configuração de assurance “high” demonstra a condição de uma política; não prova MFA real nem AAL2/AAL3 ou resistência a phishing. Não expor os métodos de emissão/consumo por endpoints.

## Máquina de estado local

| Evento | Pré-condição | Efeito atômico | Falha |
|---|---|---|---|
| Emissão de intenção | Conta ativa; prova confiável vinculada a conta e finalidade, estágio issue, recente; alta garantia em admin | Gerar token com secrets.token_urlsafe(32); guardar apenas digest SHA-256; ligar à geração da conta e prazo; revogar intenção prévia do mesmo propósito; inserir metadado de notificação | Nenhuma intenção nova; a anterior permanece válida se a operação for revertida (observação temporal pode persistir) |
| Consumo | Conta e finalidade correspondem; prova confiável estágio consume, recente; token emitido, não usado/revogado, dentro da validade e geração vigente; alta garantia em admin | Marcar token consumido; incrementar revisão sintética do autenticador e geração da conta; revogar outras intenções pendentes da conta; inserir evento de conclusão | Nenhum estado de credencial/intenção/notificação alterado por negativa ou rollback; a marca temporal observada é preservada |
| Novo login (interação simulada) | Identidade autenticada fora deste módulo | Adaptador lê a geração corrente | Geração antiga não autoriza; sem emissão automática de sessão após reset |
| Alteração de papel ou desativação | Operação interna de fixture; sem interface administrativa | Nova geração, revogação das intenções anteriores | Conta desativada não obtém nova sessão através do modelo |

A validade usa instante de emissão inclusive e instante de expiração exclusivo, avaliada após adquirir o lock transacional. O relógio é injetável para testar limites sem sleeps. A tabela recovery_clock mantém a maior marca temporal inteira observada por uma operação temporizada. Uma leitura inferior ao maior instante registrado implica negação genérica até o relógio retornar a um instante válido. A marca persiste ao reabrir a base. Operações que emitem ou consomem intenções e que verificam a geração da sessão não autorizam durante a regressão observada; alteração de papel/desativação também falha de modo explícito nesse caso, requerendo recuperação do relógio e nova tentativa operacional, nunca alegando uma revogação não aplicada.

No exemplo, uma movimentação do relógio não observada pelo serviço não é detectável; resolução de um segundo também não detecta regressões subsegundo. Se a base antiga for restaurada, a marca temporal for perdida/corrompida ou a escrita da marca falhar, sua durabilidade não está garantida. Uma migração real que introduz esse controle deve invalidar intenções legadas ou inicializar a marca a partir de evidência temporal confiável. A função public_request não lê o relógio, nem atua como serviço de recuperação. Em produção, a política deve considerar fonte de tempo confiável, desvios, recuperação e risco; a validade padrão de cinco minutos é uma decisão arbitrária de laboratório, não prazo universal.

O hash SHA-256 aqui é exclusivamente um resumo de token aleatório de alta entropia, não um método de hash de senhas. O token bruto nunca entra nas instruções SQL ou metadados de notificação. O objeto de retorno interno esconde-o de repr, mas ainda contém o bearer bruto em memória; nunca serializar, fazer dump ou logar esse objeto. Em integração real, usar biblioteca aprovada de recuperação, canal autorizado, proteção de armazenamento, regras de geração/uso de segredo e auditoria de acesso.

## Atomicidade, concorrência e notificações

O modelo emprega uma conexão SQLite por operação, parâmetros SQL, chaves estrangeiras, condições de atualização, constraints e BEGIN IMMEDIATE para serializar alterações. A revogação e a atualização de conta fazem parte da mesma transação que o consumo. A observação temporal é gravada na transação externa; um savepoint delimita exclusivamente mudanças de negócio. Negativas normais e falhas de negócio recuperáveis fazem rollback do savepoint e commit da marca temporal. Assim, uma intenção observada expirada não volta a ser elegível após uma regressão do relógio, mesmo depois de reiniciar o processo. Em falhas graves de armazenamento/commit, não se garante que a marca possa ser registrada; o caller não recebe sucesso. A geração revoga snapshots de sessão que a consulta local consegue verificar. Em aplicação real, toda rota protegida que usa geração precisa consultá-la em autoridade atual e tratar falhas de dependências sem conceder acesso; geração não substitui validar a sessão. Workers e dados replicados exigem política própria.

O registro de notificação guarda somente ID interno sintético, tipo do evento, finalidade e horário. Nenhuma senha, token, telefone, e-mail, nome ou dado pessoal real é persistido. O evento apenas prova que metadados de notificação foram gravados no mesmo commit; não prova entrega, tentativas, reprocessamento ou integridade de auditoria. Em integração real, implementar outbox durável com política de entrega, retry limitado, deduplicação, controle de acesso, retenção e alertas de falha. Se contato mudou, planejar notificação por canal anterior confiável conforme risco e política.

## Evidências exercitadas pelos testes

| Propriedade | Evidência local |
|---|---|
| Uma intenção só produz um efeito | Reconsumo negado; duas conexões concorrentes disputam o mesmo token; só uma revisão e um evento final persistem |
| Duas intenções de finalidades distintas não consomem a mesma geração | Corrida controlada entre elas; uma consumida e a outra revogada |
| Contexto imutável | Troca da conta/finalidade rejeitada; recuperação de outra conta permanece independente |
| Expiração | Limite exato, um segundo antes, regressão de relógio antes da emissão; marca durável depois de negativa e de reinício impede ressuscitar intenção expirada |
| Alta garantia | Admin só emite e consome com proof high confiável (fixture), mesmo depois de promoção |
| Prova recente | Estágio incorreto, validade expirada ou prova futura não autorizam; prova não verificada rejeitada |
| Revogação | Geração anterior inválida, intenção substituída revogada; desativação e promoção impedem consumo antigo |
| Privacidade/registro | Resposta pública uniforme; token não aparece no arquivo SQL, no repr da intenção ou nos metadados |
| Falha parcial | Falha simulada ao inserir metadado provoca rollback, incluindo consumo, revogação e revisão; marca temporal continua persistida; nova tentativa em relógio válido pode concluir |
| Durabilidade funcional | Reabrir a base não revive sessão ou intenção consumida |

A falha simulada de inserção não é teste de fsync, corrupção, perda de energia ou confirmação de commit com resultado desconhecido. Os testes verificam duas conexões simultâneas num único SQLite local, não rede, réplicas, bancos distribuídos, performance ou disponibilidade. A recuperação da fonte de tempo e da persistência após falha grave ou restauração de backup exige controles externos.

## Lacunas e decisões antes de adaptação

- Login, transporte, prova de identidade, autenticador, garantia de recuperação equivalente, mudança efetiva de fatores, canal seguro e prevenção de enumeração em HTTP precisam de integração de teste aprovada. Não inventar uma senha/OTP nem converter a fixture em sistema real.
- A idade e o estágio de RecoveryProof são apenas verificações do modelo; a unicidade, vínculo a desafio e ausência de replay da prova real dependem do verificador externo.
- A proteção de sessões só funciona se os consumidores integrarem geração em cada decisão sensível, inclusive workers, APIs antigas e IdP. O modelo não protege por si só um token JWT emitido em outro sistema.
- O banco local não implementa criptografia de disco, quotas, retenção, coleta periódica de intenções vencidas, backup, trilha imutável ou acesso segregado. O identificador interno sintético usado nos eventos, numa aplicação real, seria classificado e protegido conforme política de dados.
- Um fluxo real não deve enviar segredo cru a canais de observabilidade; não emitir sessão automaticamente após reset. A recuperação de admin não pode utilizar uma via materialmente mais fraca do que o acesso normal.
- A auditoria de recuperação deve verificar tanto a negação e o estado persistido quanto fluxos legítimos e recuperação operacional, sem usar contas ou dados reais.

## Fontes oficiais consultadas — 24/12/2026

- [OWASP Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html), série contínua, sem versão fixa. Motiva uso único, prazo, vínculo à conta, resposta genérica e separação entre reset e autenticação.
- [OWASP Multifactor Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html), série contínua, sem versão fixa. Motiva manutenção de garantia na recuperação de contas de alto risco.
- [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html), revisão 4; autenticação, ciclo de autenticadores e recuperação.
- [OWASP ASVS 5.0.0](https://asvs.owasp.org/downloads/), versão 5.0.0, especialmente V6 e V7. Referência para critérios, sem alegação de conformidade ou cobertura integral.

O código é uma síntese original pedagógica; não constitui certificação ou auditoria de um projeto.
