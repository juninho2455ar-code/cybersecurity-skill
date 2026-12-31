# Laboratório: validação integral de lote ZIP para upload

Uma interface empresarial pode aceitar anexos compactados para conciliação ou importação. Antes de publicar um único item, o serviço deve decidir se o lote inteiro é admissível; extensão, tamanho declarados no navegador e resultado de uma validação parcial não bastam.

- [Código do serviço local](../examples/safe_archive.py)
- [Testes de propriedades](../tests/test_safe_archive.py)
- Execução na raiz da skill: `python -B -m unittest discover -s tests -p test_safe_archive.py -v`.

O laboratório é Python 3 + biblioteca padrão, sem rede, sem armazenamento externo, sem descompactação em diretórios do host e sem execução do conteúdo. Não contém um conversor genérico para todos os formatos.

## Contrato explícito

| Propriedade | Política didática | Como conferir |
| --- | --- | --- |
| Envelope | Bytes (não caminho, stream remoto ou URL), até 64 KiB, um lote não vazio | Limites antes de abrir o parser |
| Variedade | ZIP com método STORE/DEFLATE; sem proteção por senha; sem comentários, campos opcionais de metadados ou tipos especiais | Metadados do diretório central (ZipInfo) checados antes de ler corpos dos membros; cabeçalhos locais são interpretados pelo parser ao abrir cada membro |
| Forma de nome | Relativo, ASCII minúsculo; cada segmento começa com letra/dígito; hífen e sublinhado admitidos depois; até 32 caracteres por segmento (antes da extensão); máximo 4 segmentos | Uma única gramática em vez de tentar corrigir nomes ambíguos; nenhuma normalização silenciosa |
| Árvore | Diretórios implícitos; recusa nomes absolutos, caminhos ambíguos, nomes reservados, duplicatas, diretórios explícitos, links, FIFO e outros atributos especiais | Validar nome original exposto pelo parser junto ao nome efetivo; não usar atributos de permissões de entrada |
| Quantidade e expansão | 1 a 12 arquivos, 16 KiB expandidos por item, 48 KiB por lote | Orçamento de metadados e de bytes efetivamente lidos; leitura em partes de até 4096 bytes, sem extrair |
| Conteúdo | Somente .txt UTF-8 ou .json UTF-8 aceito pelo parser; recusa controles literais fora de TAB/CR/LF, chaves JSON repetidas e constantes NaN/Infinity | Decodificar antes de aceitar; JSON sem esquemas neste laboratório |
| Integridade | Ler até EOF, validar comprimento e aceitar somente se o parser concluir sem erro de CRC | Corromper conteúdo fictício no segundo item e verificar rejeição do lote |
| Visibilidade | Somente uma tupla imutável de nomes e bytes após validar todos os membros | Falha no último item não devolve o primeiro; próximo lote é independente |
| Tratamento de erro | Motivo enumerável, sem interpolar nome, dados ou mensagem original de parser | Exceções controladas para entradas recusadas; não registrar o blob nem tracebacks de entrada |

Todos esses números são limites conservadores para testes rápidos, **não** valores recomendados para qualquer produção. A lista temporária é própria de uma única chamada. Não há estado global de staging. Testes simultâneos com três threads sobre seis lotes sintéticos confirmam separação de resultados, não capacidade ou justiça de fila de uma API real.

## Aplicação em um serviço empresarial

1. O adaptador autenticado autoriza a operação de upload e identifica o tenant, com quota antes de receber bytes. Limite o corpo no proxy e no servidor, incluindo envio sem tamanho conhecido; aplique timeout e limite de simultaneidade por custo.
2. Escreva em área de quarentena privada, com nomes opacos atribuídos pelo servidor. Valide estrutura, formato, tamanho e conteúdo. Processamentos complexos devem ter isolamento próprio e limites de memória/CPU/tempo; mecanismos de inspeção antimalware e sandbox são complementares e não substituem a validação.
3. Antes de marcar o lote como pronto, reavalie autorização e estado atual, registre o evento minimizado e publique o manifesto íntegro de forma transacional (ou processo de compensação verificável). Nenhum membro fica disponível durante o processamento parcial.
4. Controle a leitura por objeto e tenant. Não reutilize o nome original como caminho de gravação; não use nomes recebidos em cabeçalhos HTTP, comandos ou templates sem a proteção apropriada. Uma extensão permitida não transforma texto em HTML confiável.
5. Na falha: não publique manifesto/binário, encerre processamento, apague staging e preserve apenas metadados de diagnóstico necessários. Se a remoção falhar, mantenha a quarentena inacessível, retente com limites e sinalize ao operador. Audite a idade máxima e a quantidade de itens não removidos. Acompanhe também a revisão de dados e retenção de backups.

## Limites para não superestimar a evidência

- O envelope já está em memória quando a função é chamada. Controles do recebimento HTTP, drenagem do corpo, armazenamento, antivírus, quarentena real, autorização multi-tenant, monitoramento e expurgo persistente **não estão implementados neste exemplo**. Não exponha a função diretamente como endpoint.
- O limite de bytes lidos protege o conjunto de dados devolvido; não constitui prova de limite absoluto de memória alocada internamente por parsers, CPU de descompressão ou ausência de ambiguidades no ZIP binário. O perfil confia na versão instalada da biblioteca padrão para interpretar cabeçalhos/CRC. Não promete detectar bytes extras, todas as variantes ZIP ou toda entrada malformada; erros inesperados continuam falhas (nenhum resultado aceito). Não execute ou abra conteúdo resultante diretamente em um navegador. CRC não prova autenticidade.
- O texto validado pode conter informações confidenciais, comandos ou marcação escritos como texto. JSON válido pode ter campos inesperados ou dados fora do domínio permitido. O parser retorna os bytes originais; não há transcodificação para uma sintaxe supostamente segura. Controle de esquema, política de negócios, proteção contextual de renderização e limites de complexidade são necessários conforme uso.
- O staging é apenas uma lista temporária em memória e handles são encerrados pelo contexto. `finally` limpa a lista, mas não apaga fisicamente os bytes da memória nem garante ausência em cópias, swap ou traceback. Não existe fallback para disco. **Não serialize exceções completas**: mesmo exceções encadeadas de parser suprimidas para exibição podem conter dados. Limites de exceção são responsabilidade do adaptador.
- Os testes não incluem arquivos perigosos, exploração nem dados pessoais. Nenhum resultado equivale a validação de um armazenamento real, revisão de configuração de seu servidor ou certificação de segurança.

Leia também as políticas locais de [aplicação](../policies/application.md), [autorização](../policies/authorization.md), [resiliência](../policies/resilience.md) e as [fontes do projeto](sources.md).
