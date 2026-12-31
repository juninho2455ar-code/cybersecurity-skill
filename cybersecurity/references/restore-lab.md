# Laboratório defensivo: backup, restauração e retenção

## Finalidade e execução

Demonstra INF-09 (recuperação exercitada), INF-14 (falha segura) e SEC-06 (retenção e minimização) das políticas [servidor](../policies/server.md) e [segredos](../policies/secrets.md). Não recebe um banco real, caminhos fornecidos pelo usuário, segredos ou dados pessoais. Usa Python 3.10+ e biblioteca padrão, SQLite embutido e espaço temporário privado. Sem chamada de rede e sem instalação. O laboratório não é um gerenciador de backup de produção.

Da raiz do pacote:
```sh
python3 -B examples/restore_lab.py
python3 -B -m unittest discover -s tests -p 'test_restore_lab.py' -v
```

O primeiro comando cria uma fonte fictícia, backup, manifesto e destino em pasta temporária, imprime apenas indicadores e remove seus arquivos ao encerrar normalmente. O segundo executa regressões com diretórios isolados próprios e não altera nenhum projeto. O exercício não recebe argumentos externos.

## Cenário controlado

1. Criar duas contas fictícias e quatro registros:
   - registro 1 vencido e sem hold (remover);
   - registro 2 vencido e com hold anterior (preservar);
   - registro 3 vigente, recebe hold atual posterior ao backup (preservar e aplicar);
   - registro 4 vigente, ordem de exclusão posterior ao backup (remover).
2. Usar a API `sqlite3.Connection.backup()` para produzir snapshot consistente. Não copiar bytes de banco ativo como método de backup. A simulação não possui escritores concorrentes durante o backup. A cópia usa progresso com limite temporal no laboratório.
3. Verificar integridade SQLite, restrições de relacionamento, versão e fingerprint do schema, tipos e invariantes do modelo. Criar manifesto delimitado com tamanho, SHA-256, horário UTC de captura, digest lógico, quantidade de registros e marcador de inserções.
4. Simular uma nova inserção após o backup. A fonte permanece independente. O marcador passa de 4 para 5.
5. No incidente simulado, verificar o manifesto e integridade física da cópia, sem depender da fonte. Restaurar exclusivamente para arquivo novo de staging. Confirmar a igualdade dos dados e schema com os campos esperados do manifesto antes de qualquer transformação.
6. Aplicar decisão atual de retenção proveniente de estado lógico independente do backup. No modelo, dia atual fictício 20, ordem de exclusão do registro 4 e hold do registro 3. Se estado for inválido, hold atual depender de registro ausente ou houver conflito com hold anterior, abortar; nunca presumir autorização para excluir nem liberar conteúdo indevido. O modelo só adiciona holds, não permite liberação.
7. Conferir as invariantes finais e estabilidade das contas e checkpoint. RESTORE não escreve na fonte e não a lê: testes incluem fonte indisponível. O CLI compara hash da fonte antes/depois somente porque a fonte sintética existe para corroborar o exercício.
8. Aceitar o estágio **somente como resultado sintético**. Não promover dados, executar transferências, substituir um banco ou reiniciar serviços.

### Indicadores esperados

| Campo da saída | Significado |
|---|---|
| `snapshot_records`: 4 | registros no momento do snapshot |
| `restored_records_after_retention`: 2 | estágio filtrado |
| `removed_by_retention`: 2 | exclusão/expiração sintéticas aplicadas à cópia |
| `holds_preserved_or_applied`: 2 | hold já existente preservado + hold atual aplicado |
| `synthetic_insertions_after_snapshot`: 1 | diferença do marcador entre snapshot e incidente; inserções sintéticas não recuperadas por esta cópia |
| `backup_hash_and_size_match`: true | identidade binária corresponde ao manifesto local, não prova autenticidade |
| `snapshot_schema_and_integrity_match`: true | schema/integridade física, referencial e lógica validados no modelo |
| `source_file_unchanged_by_restore`: true | fonte sintética medida antes/depois do restore |
| `production_objectives_verified`: false | não testou produção nem SLA |

O código rejeita ausência/alteração de backup, manifesto inválido, snapshot lógico divergente, schema inesperado, inconsistência de relações, tipos inesperados, marcadores inválidos e destino já ocupado. Uma falha remove apenas o estágio exclusivo criado pelo exercício; a repetição usa cópia válida, sem sobrescrever a fonte. A cópia de backup não é apagada em recuperação bem-sucedida; todos os arquivos são temporários e descartados no fim do lab.

## RPO e RTO: resultado não é objetivo

- **RPO:** tolerância de perda de dados em relação a um ponto de recuperação. Definido previamente pelo proprietário segundo criticidade e obrigações. No laboratório, `observed_snapshot_age_seconds` é o intervalo observado entre fim da cópia e incidente simulado; `synthetic_insertions_after_snapshot` é a diferença do contador de inserções e não representa a quantidade universal de alterações perdidas. Não há replay de logs, writers durante a cópia nem confirmação de tempo de snapshot exato de operação concorrente.
- **RTO:** tolerância de tempo para concluir a recuperação útil da operação. O campo `observed_stage_restore_seconds` cronometra apenas leitura/validação dos artefatos, restauração local e aplicação/checagem de retenção. Não inclui detecção, aprovação, download, provisioning, dependências, configuração de rede, reconciliação, treinamento, retorno ao serviço ou concorrência.
- Registrar metas aprovadas, tempos efetivos de cada fase, quantidade de dados e condições de execução. Não converter milissegundos de laboratório em uma promessa de recuperação de um sistema real.

## Limitações críticas e aplicação futura

- SHA-256 identifica conteúdo e detecta alteração acidental quando o manifesto é confiável. Não autentica a origem ou garante que um agente capaz de alterar ambos o backup e o manifesto não possa substituí-los. Produção exige metadados protegidos e independentes, verificação de origem/assinatura quando aplicável e controle de acesso/imutabilidade apropriado ao risco.
- Este exemplo **não cifra** arquivos; as informações são fictícias. Não demonstra confidencialidade, proteção de disco, gestão de chaves, armazenamento offline segregado ou retenção física segura. O lab não testa falha de energia/crash entre escritas, persistência durável/fsync ou catástrofe de host; um manifesto truncado reprova a restauração.
- A retenção aqui é lógica e sintética, aplicada a registros de uma cópia. Não prova descarte físico, prazo legal nem conformidade com regime de proteção de dados. Um backup antigo pode manter bytes de dados excluídos; planejar expiração de cópias, política de retenção aprovada, isolamento e procedimento de restauração que não reexponha dados. Atualizar ordens de exclusão/hold de fonte independente e confiável antes da promoção.
- Em produção, consistência entre banco, armazenamento de objetos, filas, ledger financeiro e sistemas externos exige um desenho específico. Restaurar banco não autoriza reprocessar transações reais. Conciliar, preservar eventos idempotentes e isolar integrações durante o teste autorizado.
- A autorização para testar este exemplo não autoriza restore de sistema real. Para um projeto, obter escopo e plano de recuperação específico conforme políticas. Usar staging, dados sintéticos e credenciais/infraestrutura separadas. Nunca executar recuperação destrutiva ou alteração de rede sem autorização.
- Manter referência ao código/versão, origem, data/hora e resultado de exercício; se algo não foi medido, marcar pendência. Revisão independente deve verificar os objetivos e artefatos do projeto efetivo.

## Fontes primárias

Consultadas em 2026-12-24 UTC, documentação pública; parâmetros do ambiente real devem ser reavaliados.

| Fonte | Versão/estado | Aplicação |
|---|---|---|
| [Python — sqlite3](https://docs.python.org/3.12/library/sqlite3.html) | Python 3.12.16 docs consultadas; laboratório usa API presente em Python 3.10+ | Uso da API de backup SQLite por conexão, gestão de conexões. |
| [SQLite — PRAGMA statements](https://www.sqlite.org/pragma.html) | Documentação contínua, versão instalada deve ser registrada no projeto real | `integrity_check` e `foreign_key_check` são verificações distintas; revisão de schema e restrições lógicas adicionais. |
| [CISA — StopRansomware Guide](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf) | PDF oficial disponibilizado no caminho de março de 2025 | Segregação/proteção de backups críticos e exercícios de restauração; recomendação contextual não implementada no lab. |
| [NIST — RPO](https://csrc.nist.gov/glossary/term/recovery_point_objective); [NIST — RTO](https://csrc.nist.gov/glossary/term/Recovery_Time_Objective) | Glossário contínuo, remete aos documentos SP aplicáveis, inclusive NIST SP 800-34 Rev. 1 | Separar objetivos de negócio de observações de duração e idade da cópia. |
