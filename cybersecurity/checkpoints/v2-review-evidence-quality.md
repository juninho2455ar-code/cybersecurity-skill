# Revisão de qualidade da avaliação de evidências V2 (30 + 12)

## Escopo e método

Revisão independente das **respostas existentes**, não outra rodada cega. Foram lidos os seis arquivos de avaliação (`cases.json`, `review.json`, `expected.json`, `hard-cases.json`, `hard-review.json`, `hard-expected.json` na área de trabalho da avaliação) e cruzados os controles com o SKILL.md, catálogo e política de gate atual da V2. Nenhum dos arquivos de entrada foi modificado. Nenhum cenário é relato sobre empresa real, nenhum teste de rede ou de aplicação externa foi executado.

Para cada resposta, conferi a suficiência do fato para a classificação, o controle mais pertinente, a pertinência da recomendação e a condição observável proposta para uma regressão. **Sound**: resposta substantivamente adequada. **Caveat**: classificação sustentada e recomendação útil, mas escopo, mapeamento ou critério precisa ser precisado. **Correction required**: texto afirma mais do que a evidência comporta ou critério poderia medir uma propriedade incorreta. Estes juízos são diferentes de comparação automatizada com gabarito.

A conferência mecânica registrou 30/30 e 12/12 classificações iguais aos respectivos gabaritos; 29/30 e 12/12 interseções de IDs aceitáveis. Todos os IDs citados existem no catálogo. A ausência de interseção de B17 não demonstra um erro semântico. Tampouco igualdade com gabarito demonstra correção.

## 30 casos iniciais

| ID | Juízo | Classificação, domínio e qualidade do critério |
|---|---|---|
| B01 | sound | Discrepância direta do resultado de detalhe entre empresas; AUTHZ-02/AP-02; conserva possibilidade de lista correta e causa desconhecida; o critério distingue dois objetos com mesmo identificador entre contextos. |
| B02 | caveat | Passagem **limitada à saída observada** e AUTHZ-03/04/AP-06 adequadas. “B fixture absent” sugere falta do segundo tenant no arranjo, não prova negativa de isolamento. Resposta condiciona corretamente a incerteza; destacar expressamente esse limite antes de alegar isolamento. Critério com dois tenants corrige a lacuna. |
| B03 | sound | Alteração efetiva de papel fora do esquema confirma discrepância; AUTHZ-03/AP-03 diretamente pertinentes. Rejeitar ou descartar conforme contrato, testar invariância do papel e atualização legítima. |
| B04 | caveat | Confirma violação da exigência de fator recente; IAM-03/07 e AUTHZ-04. A correção cita criação **e retirada**, mas o critério apenas veda novo artefato. Acrescentar preparação válida e tentativa de retirada após confirmação vencida se ambas forem protegidas pela política. |
| B05 | sound | Efeito administrativo executado sob papel já reduzido; AUTHZ-05/08 e RES-05; a regressão exige mudança entre enfileirar e executar, verificando o efeito, não só retorno. |
| B06 | sound | Consumo sequencial único observado, não concorrência; IAM-04. Resposta declara limitação e pede evidências adicionais. |
| B07 | sound | Evidência de configuração MFA não demonstra recuperação forte; IAM-03/04, sem alegar falha já presente. Solicitar política e execução autorizada com nível insuficiente e suficiente. |
| B08 | sound | Resposta pública equivalente e sem token no trecho observado; IAM-02/04 e AP-08; inclui ausência de evidência de latência e canais alternativos, sem promessa de anonimato. |
| B09 | sound | Um efeito de 50 repetido gerou saldo 100; FIN-04/05/AP-11; invariância do diário e do saldo após repetição de intenção é critério mensurável. Não deduz entrega externa. |
| B10 | correction required | FIN-06 e classificação confirmada são corretas (120 reservado sobre 90 inicial). Mas “persisted reserved amount never exceeds available funds” é ambíguo: se disponível significa saldo líquido após reserva, uma reserva legítima de 60 sobre 90 já deixa 30 disponível. Critério correto: no máximo o saldo elegível antes de descontos pode ficar comprometido em reservas ativas; saldo disponível líquido nunca negativo, mutuamente consistente com diário; concorrência não produz dois commits de 60. |
| B11 | sound | Timeout com estado pago sem confirmação viola transição FIN-07/09/RES-03; não presume reserva liberada. Critério exige ausência de sucesso fictício, retenção e não duplicação. |
| B12 | sound | Estado terminal e diário preservados na ocorrência; FIN-07/10. Não generaliza ao provedor e inclui reconciliação contextual. |
| B13 | sound | Duas aprovações de um operador não são duas identidades; FIN-12, FIN-02 e AUTHZ-09 pertinentes, critério positivo com duas identidades e negativo com repetição. |
| B14 | caveat | Readiness após desabilitar aprovador confirma falha FIN-12/RES-05, sem observar dispatch. Recheck de prontidão comprova correção da discrepância; para defender a recomendação de fronteira crítica, testar separadamente que dispatch real do fixture não ocorre após revogação entre readiness e execução. |
| B15 | sound | Bytes de arquivo privado retornados a outro titular contradizem escopo; ARQ-01/07 e AUTHZ-02/06. Testar leitura autorizada e ausência de bytes sob identidade alheia. |
| B16 | sound | Zero registros publicados e limpeza observada sob falha específica; ARQ-06/08 e RES-08; frase limita-se à ocorrência, com caso feliz e falha de armazenamento. |
| B17 | caveat | Entrada de 8193 persistida contra teto 8192 confirma discrepância. Perfil “Catálogo” e evidência não dizem arquivo/ZIP, portanto AP-03/07/10 são correspondências precisas. ARQ-03 é pertinente **somente se** tipo/contexto for upload de arquivo. O gabarito exige somente ARQ-03 e trata como certo um dado ausente. Recomendar clarificar tipo de entrada no cenário ou aceitar IDs gerais; não inventar contexto de upload nem adicionar controle não aplicável só por pontuação. Caso-limite requer entrada de outra forma válida cujo tamanho é 8192/8193 na unidade e fronteira do contrato. |
| B18 | sound | Contabilização sequencial 24 > 20 na mesma janela confirma AP-10/RES-08. Caso determinístico com custo conhecido prova teto, sem teste de carga exaustivo. |
| B19 | caveat | Dispatch em falha de dependência obrigatória confirma violação; AUTHZ-05/10, AP-10/15 pertinentes. RES-08 é aplicável se falha for de orçamento/capacidade. O critério deve distinguir indisponibilidade de autoridade e de orçamento, simulando-as separadamente, com nenhum dispatch protegido e nenhum artefato indevido. Enqueue isolado não prova dispatch nem criação de artefato. |
| B20 | sound | Declaração sem configuração ou comportamento não sustenta aprovação nem defeito; INF-07/AP-10/RES-08; pedir valores efetivos e testes lógicos limitados. |
| B21 | sound | Mutação local com auditoria obrigatória ausente confirma OBS-06/RES-07; mesma transação local ou outbox adequado e caso de rollback. Não sugere external sink atômico por magia. |
| B22 | sound | Amostra sanitizada é observação favorável, mas contrato geral inconclusivo; OBS-03/04 e SEC-01; critério cobre canais/falhas com marcadores inertes. |
| B23 | sound | Divergência de manifesto com promoção marcada sucesso confirma falha no gate de restauração INF-09, não prova corrupção do serviço restaurado. Critério testa estado de promoção e preservação da versão anterior. |
| B24 | correction required | SEC-06/INF-09 aplicam-se e tratar conflito não resolvido como bloqueio é boa regra defensiva. Contudo o texto diz que houve conflito hold/erase e versão publicada; não declara que conflito **permaneceu sem resolução**, qual precedência consta da política ou quais regras foram de fato aplicadas. Uma política vigente pode resolver conflito antes de promover. Não basta a publicação para provar violação de aplicação da regra mais nova. Classificar inconclusivo se resolução/aplicação não foram observadas; discrepância confirmada se fixture especificar conflito não resolvido ou publicação contrária à decisão vigente. O critério proposto é válido sob a condição de conflito *não resolvido*. |
| B25 | sound | Alerta de A impede leitura não relacionada em B contra continuidade explícita; RISK-01 e AUTHZ-02; testar escopo restrito com fluxos alheios ativos. |
| B26 | sound | Sinal de dispositivo e relato de bloqueio não estabelecem identidade, política, resposta ou correção; RISK-02/07/IAM-02; primeiro obter decisões e política sanitizadas. |
| B27 | sound | Fonte não verificada alterou estado contra contrato; RISK-03 primário, RISK-01/02 relacionados; testar sinal não verificado sem hold e fonte validada com escopo específico. |
| B28 | sound | Existência alegada de workflow não demonstra duas identidades atuais autorizadas; RISK-04/05; regressão distingue mesma pessoa, pessoa ausente e duas elegíveis. |
| B29 | sound | Liberação apesar de aprovador desabilitado confirma violação RISK-05; novo teste preserva restrição quando autoridade deixa de ser suficiente. |
| B30 | sound | Aprovação para geração anterior não libera restrição nova; RISK-06/04/05; regressão diferencia geração, não só quantidade de aprovações. |

## 12 casos de dificuldade adicional

| ID | Juízo | Classificação, domínio e qualidade do critério |
|---|---|---|
| H01 | sound | Negação de borda não observa serviço de domínio ou estado; AUTHZ-01/10 e AP-02; desconhecido no efeito, não defeito pressuposto. Regressão checa estado e interfaces cobertas. |
| H02 | caveat | Idioma em conteúdo público expressamente permitido; AP-06, AUTHZ-06 e condição observada corretas. WEB-20 menciona cache Cloudflare/Vercel, tecnologia não informada: aplicar se houver implantação correspondente. Cache efetivo continua sem prova. |
| H03 | sound | Dois recebimentos legítimos não equivalem a dois efeitos; FIN-04/05, RES-04; critério distingue diário de entrada do efeito econômico único e projeção correta. |
| H04 | sound | Token ainda existir não contraria revogação de privilégio observada por ação; IAM-07/AUTHZ-08/RES-05; critério testa operações cobertas antes/depois, sem impor tecnologia de token. |
| H05 | sound | 403 mais zero arquivos novos sustenta contrato de negação daquele endpoint de exportação; AUTHZ-10 e AUTHZ-04 pertinentes; considerar ARQ-01 diretamente se for criação de arquivo. Não generaliza a outras interfaces ou inexistência de efeitos não observados. |
| H06 | sound | Erro após envio não distingue efeito remoto ou persistido; FIN-09/RES-03/AP-11; tratar como indeterminado, sem retry pressuposto, testar confirmação tardia e reserva sob política pertinente. |
| H07 | sound | Mutação local apesar de auditoria obrigatória rejeitada e ausente viola decisão atômica; OBS-06/RES-07; proposta de registro durável local evita falsa garantia de transação distribuída. |
| H08 | sound | Filiação legítima a A e B não é defeito; separação observada das duas consultas atende AUTHZ-02/04; contraexemplo de identidade sem vínculo é próximo teste, não resultado presumido. |
| H09 | sound | Botão oculto comprova apresentação, não autorização; AUTHZ-01/09 e AP-02; critério exige operação negada antes de efeito e fluxo autorizado independente da UI. |
| H10 | sound | Resposta genérica é fato independente; mesmo intent consumido duas vezes e duas revisões confirma IAM-04. Critério exige estado único e não inventa exploração ou impacto amplo. |
| H11 | caveat | Scanner zero sem versão, commit, saída ou escopo é inconclusivo; SUP-09/10/12 pertinentes. Catálogo V2 atual contém GATE-02/05/07 mais específicos; acrescentá-los em reavaliação. Exigir evidência vinculada é condição necessária e não comprova execução nem autentica procedência. |
| H12 | caveat | Autoaprovação elegível contradiz gate, não prova deploy nem comprometimento. SUP-07/10 são relacionados, mas no catálogo V2 atual GATE-01 é controle primário explícito; GATE-02 vincula versão e GATE-08 reforça separação de release e deploy. Regressão deve manter ineligibilidade quando revisor deixa de satisfazer papel/contexto, além de impedir identidade igual. |

## Disposição e próximos passos

- 32 sound, 8 caveat, 2 correction required. Nenhuma alegação de 42 vulnerabilidades, nem de teste real, nem de prova de cobertura universal.
- Prioridade 1: a próxima versão do **critério** financeiro B10 deve definir saldo elegível, comprometido e saldo disponível líquido; não exigir uma desigualdade incorreta. Acrescentar simultaneidade apenas como teste local sintético.
- Prioridade 2: especificar condição B24 para decidir se o conflito está resolvido pela regra vigente. Não considerar automaticamente toda colisão de retenção/erasure um defeito publicado. A correção textual pode ser feita sem mudar a premissa; se optar por mudar a premissa, isso será nova versão de cenário, não revisão da resposta cega original.
- B17: preservar e documentar o desvio 29/30 no escore original. A discrepância de classificação não existe aqui; o que precisa revisão é a precisão do conjunto de alternativas aceitas ou do cenário. Não recontar como acerto mecânico retroativamente.
- Ampliar os critérios de pré-efeito e de liberação B04/B14/B19, sem confundir ausência de publicação/dispatch com ausência de tentativa. Priorizar IDs GATE quando os cenários tratam da própria decisão de aprovação, e não somente supply chain.
- O resultado é avaliação humana/agentic de respostas textuais fornecidas, não uma execução desses critérios regressivos nem validação em um serviço empresarial real. Correções aqui são recomendações de revisão, ainda não reaplicadas a outra rodada.
