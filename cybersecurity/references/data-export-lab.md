# Laboratório: o relatório já está pronto. Quem ainda pode retirá-lo?

**Invariante:** ter permissão durante a preparação não concede direito permanente de retirar o relatório. O corpo só sai do armazenamento temporário depois de confirmar, numa mesma transação, o titular, a empresa, a finalidade, a permissão **atual**, a geração da permissão e o prazo; a transação também consome a preparação e grava a auditoria. Um identificador de preparação não é uma credencial.

**Executar:** na raiz da skill, com Python 3 e a biblioteca padrão (SQLite incluído):

```sh
python -B -m unittest discover -s tests -p test_data_export.py -v
```

O [código](../examples/data_export.py) e os [testes](../tests/test_data_export.py) usam somente registros sintéticos. Não há servidor, URL, conta externa, subprocesso, credencial ou notificação. O exemplo abre uma conexão privada em memória e solicita também tabelas temporárias em memória.

## Decisões rastreáveis

| Decisão | Evidência a exigir em uma aplicação | Resultado no laboratório |
| --- | --- | --- |
| Finalidade limita os campos, além do papel | Contrato do relatório, lista explícita e validação no servidor | Leitura e financeiro podem obter referência e estado para resumo. Só financeiro pode obter centavos para conciliação. A nota interna não é selecionável nem mesmo por financeiro. |
| Empresa vem do contexto autenticado | Identidade atual do solicitante + decisão de escopo em cada interface | A consulta inicial é particionada por empresa; a retirada exige também o mesmo solicitante. Outra conta não consome o resultado da primeira. |
| Mudança de função invalida o trabalho existente | Evidência tanto da invalidação quanto da reavaliação no consumidor | A reemissão incrementa a geração e apaga preparações anteriores; a retirada verifica a geração e a política atual, mesmo se a preparação antiga continuar armazenada. |
| Não continuar com resultado parcial | Medida de custo, limite, política explícita diante de falha | Até 50 linhas e 4 preparações por vínculo. A linha 51 causa recusa integral, não truncamento silencioso. |
| Retirada e auditoria são indivisíveis | Transação e teste de falha antes do commit | O corpo só é devolvido após o commit. Se a auditoria falhar, a preparação não se perde e nenhum corpo é entregue. |
| Retirar por prazo limitado | Testar a fronteira exata do relógio e distinguir atraso no expurgo de disponibilidade | Com 120 s exatos a retirada é recusada. O relógio monotônico não pode reativar uma preparação vencida no mesmo processo. |
| Descartar o mínimo necessário, manter o mínimo necessário | Evidência de expurgo, política de finalidade e de retenção aprovada pelo dono dos dados | Revogar e retirar removem o corpo. `sweep()` remove preparações vencidas e metadados de auditoria antigos; não cria evento quando nada muda. |

## Ensaios que distinguem falha de sucesso

O teste de identidade cruzada dá permissão real tanto ao segundo titular quanto à mesma pessoa em outra empresa: negar não depende de ausência de cadastro. O teste de revogação restaura o mesmo papel e exige uma **nova** preparação. Duas fixtures alteram controladamente a associação em SQLite para provar que a retirada verifica papel e geração, independentemente da remoção preventiva. O teste de auditoria injeta falha sem ignorar a exceção e confirma o resultado persistido. Dois testes disputam preparação/retirada com quatro threads e oito operações finitas: só quatro preparações por vínculo e uma retirada por objeto são permitidas. O relógio é injetado; não há espera artificial. A ausência de valores nos eventos é confrontada com marcadores sintéticos conhecidos.

## Uso e limites para empresa

Responsáveis sugeridos: o **dono dos dados** aprova finalidades, campos e prazos; a **equipe de identidade** garante contexto autêntico; o **responsável pelo serviço de relatórios** aplica as decisões também no worker, no cache e na entrega; o **revisor independente** exige evidências dos limites que realmente se aplicam. Veja [autorização](../policies/authorization.md), [segredos e proteção de dados](../policies/secrets.md), [observabilidade](../policies/observability.md) e as [fontes oficiais do pacote](sources.md).

- `set_role` provisiona o laboratório; **não** é uma API administrativa autenticada. A identidade passada às funções é pressuposta confiável. Um cliente de produção nunca pode fornecê-la como autoridade.
- O instante de decisão é o commit da retirada. Uma revogação posterior não recupera bytes que já saíram. Uma queda após o commit, antes de o destinatário receber os bytes, também não pode ser inferida como sucesso de entrega. Não transforma “liberada localmente” em “download concluído”.
- Todas as mutações deste laboratório usam uma conexão serializada e curta. As garantias não foram demonstradas entre processos/regiões, diretório de identidade eventualmente consistente, banco primário e réplica, armazenamento de objetos, CDN ou links assinados. Um link ainda válido sem reavaliação pode invalidar o modelo. É preciso definir uma estratégia de autoridade única ou limite documentado de atraso e ensaiá-la.
- Para produção: limites por bytes, volume total/empresa e custo de consulta, controle de retenção de filas/caches/backups, criptografia/gestão de chaves quando aplicáveis e telemetria minimizada das recusas precisam de desenho próprio. O exemplo limita linhas/quantidade, não implanta essas camadas. A auditoria local registra liberações, preparações e mudanças de papel, não representa um arquivo de evidências imutável.
- Os prazos são didáticos. Não existe agendador instalado, exclusão física garantida, retenção legal modelada, comprovação de eliminação em cópias de segurança nem certificação. Execução periódica de expurgo precisa de dono, métrica de idade máxima e alerta para atraso. No laboratório os dados desaparecem quando a conexão é fechada; isso não simula persistência ou restauração reais.

Revisão V2 detectou relógio não finito como condição de falha; agora o laboratório recusa NaN, infinitos, valores negativos e tipos inválidos antes de expirar, liberar ou descartar qualquer dado. O teste conserva corpo e auditoria até restabelecer tempo válido. Não confundir essa verificação com sincronização e autoridade real de relógios distribuídos.
