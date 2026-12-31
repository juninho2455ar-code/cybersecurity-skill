# V2 — revisão independente do laboratório de validação ZIP

Escopo: leitura do código e testes de pequenos objetos artificiais em Python/BytesIO, sem extração no filesystem, arquivo de terceiro, rede, endpoint, execução de conteúdo, payload perigoso ou dados reais. O revisor não editou os módulos.

## Artefatos (SHA-256)

- examples/safe_archive.py: 55e69398b12a89245a499d8b7552b9e8cca2290e2d67c8bf78a4467462b88c65
- tests/test_safe_archive.py: 8a717fb58703c2ad99501f75316902544ae9829db9b5e2e7d5efc3821a1ff180
- references/safe-archive-lab.md: 0a84746dcec89847c12db8103c786f9fd22f257d56bc76aa89f4e26d40b63aa5

## Verificações

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_safe_archive.py -v` → **16/16 aprovados**.

Revisão do perfil: valida envelope identificado por bytes limitados, quantidade de membros e orçamento total, nomes ASCII relativos e canônicos, duplicidade, tipos/atributos especiais, métodos de compressão declarados, perfil de metadados, tamanho individual e agregado. Abre membros em fluxo de bytes dentro da memória, controla tamanho dos dados devolvidos, verifica resultado de CRC do parser, exige texto UTF-8 sem controles literais não previstos, parser JSON com detecção de chaves repetidas e constantes não permitidas, e não retorna resultado parcial quando o lote falha. A tupla de resultados preserva os próprios bytes originais dos membros. Testes abrangem limite exato, acima do limite, nomes e tipos recusados, perda de integridade sob corrupção benigna de fixture e isolamento de staging entre chamadas.

**Propriedades adicionais independentes:** uma fixture de metadados ZipInfo com flag de criptografia definida, sem criar conteúdo criptografado, foi recusada com formato; um ZIP benigno gerado exclusivamente em BytesIO contendo o membro fictício nota.txt e um campo opcional de metadados vazio, foi recusado com metadados. Nenhuma extração nem processamento externo. Recomenda-se converter essas duas verificações em testes estáveis da suíte (cobertura adicional, não falhas observadas).

## Limites e precisão das afirmações

A documentação delimita corretamente a ausência de recebimento HTTP/stream, autenticação, autorização por tenant, quota global, CPU/memória de parser, tempo de descompressão, esquema JSON, antivírus, quarentena persistente, armazenamento, histórico e recuperação de dados. O limite de bytes devolvidos não é limite absoluto de alocação interna do Python/zipfile ou proteção de servidor. O CRC só verifica integridade no contrato do parser, não autenticidade da origem. Conteúdo textual permanece dados não confiáveis no contexto de renderização; não há garantia de sanitização HTML, ausência de segredos, proteção de swap ou limpeza física de RAM. A validação aceita somente o perfil que o parser expõe, sem afirmar canonicalização de todo o formato ZIP binário.

**ARCH-DOC-01 (baixa, documentação):** na tabela, a expressão "checagem de todos os cabeçalhos antes de ler qualquer membro" pode sugerir inspeção dos cabeçalhos locais binários antes de qualquer abertura. A verificação preliminar observa os ZipInfo provenientes do diretório central; os cabeçalhos locais são tratados pelo parser durante abertura/leitura. A documentação já ressalva ausência de garantia sobre todas variantes/bytes extras/ambiguidades. Recomenda-se precisão textual: "metadados ZipInfo do diretório central conferidos antes da leitura dos corpos; abertura e CRC dependem do parser". Não encontrei defeito reproduzido no contrato restrito nos testes benignos executados.

**Parecer:** nenhum achado alto/crítico confirmado no escopo didático revisado. Nenhuma autorização, prova de segurança de arquivos reais, benchmark de resistência absoluta a parsers ou produto pronto. Encaminhei ressalva documental e sugestões de cobertura ao arquiteto.
