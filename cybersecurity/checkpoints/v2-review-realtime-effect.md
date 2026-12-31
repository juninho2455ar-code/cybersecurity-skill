# V2 — revisão independente de assinaturas e cobertura de efeitos

Escopo: código e dados próprios sintéticos; somente objetos locais em memória, JSON de exemplo e unittest, sem WebSocket, servidor, rede, dados reais, credenciais, projeto de terceiros ou comportamento ofensivo. Este revisor não editou os módulos examinados.

## Artefatos revisados (SHA-256)

- examples/realtime_scope.py: 17422d039f54fbeb3e77e69ffdc60a726cc5927c38d045f62febe82463557b86
- tests/test_realtime_scope.py: 810511b261ffbda5f68307304c406a35530c9326ade18e827f20a8dd51bf5ff9
- scripts/check_effect_map.py: 7183c223bb18e2eff722ec50c34a97977b3401e866cfa7c1133c7e4b166b1104
- tests/test_effect_map.py: 3aec01eb110f6c4e81186002aa11ebcfed396585621ca68746b816a1ea8d0950
- templates/effect-map-sample.json: 934a83233ba5407b90d062f24b34fb28c287dc8de70ae78adc39ce6d1c50777b
- references/realtime-lab.md: 95f055dfecfc02af6fd75b60297d5a417dfb82c037a1234e62e5143deb74e075
- references/effect-coverage.md: be6a3d2e3214d278793e0699eb77bbfbe012c60d14a0291580a45117096af892

## Resultados observados

- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_realtime_scope.py -v` → **15/15 aprovados**.
- `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_effect_map.py -v` → **10/10 aprovados**.

Revisão de realtime: identidade e adesão são condições fornecidas por adaptador confiável, polling confere tenant, sujeito, papel e tópico atual, alteração de vínculo descarta fila antiga, publisher exige sinal confiável da fixture, projeção não inclui anotação interna, limite por vínculo e global limitam canais ativos, fila limitada fecha somente canal afetado. Teste independente adicional confirmou capacidade exata da fila, fechamento no primeiro evento acima da capacidade e ausência de efeito em canal de outro tenant, bem como rejeição de tópicos malformados. Não prova isolamento distribuído, ordem/durabilidade, identidade de transporte ou controle efetivo de revogação de bytes já entregues. Cadastro interno de memberships não é limitado pelo modelo, não um endpoint de cliente.

Revisão do verificador: detecta interfaces sem efeito, referência ausente/duplicada, divergência de políticas dentro de um grupo, ausência de identidade, fronteira/evidência/dono, autorização server-side e requisitos de efeito crítico. Casos adicionais em cópias do JSON, alterando os campos critical, decision_policy, interfaces e effect_contract com tipos ausentes/malformados, permaneceram incomplete. O resultado se refere ao conjunto declarado e não autentica evidência, não infere rotas, não mede cobertura real nem valida equivalência semântica dos efeitos.

## Achados locais demonstrados

| ID | Gravidade/confiança | Evidência independente | Impacto e correção |
|---|---|---|---|
| RT-REV-01 | baixa/alta | Em fixture, substituí apenas o gerador de token por valor constante. Assinatura antiga foi removida por revogação e vínculo reemitido; nova assinatura recebeu exatamente o mesmo identificador. Poll com referência antiga entregou evento novo ao mesmo sujeito atualmente autorizado. | Quebra a invalidação de handle antigo em caso de reutilização do identificador, apesar de não demonstrar exposição entre tenants ou quebra de aleatoriedade. Vincular identificador à geração/contador local não reutilizável, sem manter tombstones ilimitados; preservar tratamento de colisão entre canais ativos e acrescentar regressão de revogação com colisão deliberada. |
| EFF-REV-01 | média/alta | Cópia do mapa de exemplo dividiu as interfaces HTTP/worker em dois efeitos de IDs distintos, mas a mesma descrição textual effect_contract. A segunda interface e grupo passaram a declarar política de decisão diferente; resultado declaration_complete. | O agrupamento indevidamente dividido evita a detecção de inconsistência do mesmo contrato declarado. Rejeitar contratos canônicos duplicados/normalizados ou exigir identidade explícita e justificativa da distinção; não alegar detectar equivalência semântica. |
| EFF-REV-02 | baixa/alta | IDs de interface com e sem espaço periférico, ' http-change ' e 'http-change', foram aceitos como diferentes; ambos referenciados no grupo, declaration_complete. | Alias textual trivial duplica a identidade declarada do caminho. Exigir IDs canônicos sem whitespace periférico/controle, ou padrão de identificador explícito e unicidade normalizada. Testar formato e duplicidade. |

**Parecer:** testes existentes aprovados e boas propriedades defensivas observadas; os três achados referem-se a consistência dos modelos locais e foram encaminhados ao arquiteto. Não são defeitos demonstrados em aplicação real. A revalidação deve ocorrer após correção; evitar suposição de segurança de produção.

## Reavaliação após correções

**SHA-256 observado:**
- examples/realtime_scope.py: 7f3656d03573fef0c7407fa4e30c1256c2930df0b19a7b90458c4fce110109b5
- tests/test_realtime_scope.py: 763bcf23857d390af798cbe22a6e7f5198930fc7df5c87e389d881ee8f1ce4c6
- scripts/check_effect_map.py: 83b805372f7d50ce422c0f71e9284d719f5107327311ecafcbe4ea1fb5b32d00
- tests/test_effect_map.py: 2e721bc38c2a56d7cf12cbd5ff08356fd011c811931cc994ef494ede34faf36a

Reexecução das mesmas suítes: **16/16 realtime e 12/12 effect map**, todos aprovados. Três condições anteriores reexecutadas independentemente:

- RT-REV-01: gerador de token fixo após revogação/reemissão não produz o mesmo handle, pois geração local mudou; polling antigo recebe Denied, novo recebe evento esperado. **Verificado** dentro da instância/processo. Não comprova identidade nem unicidade persistente após reinício em arquitetura real.
- EFF-REV-01: contratos idênticos divididos com diferenças só de espaços e caixa, políticas divergentes e interfaces separadas retornam incomplete. **Verificado.** Não é equivalência semântica geral.
- EFF-REV-02: alias com espaço periférico retorna incomplete, porque identificador canônico exige formato explícito. **Verificado.**

Nenhum bloqueio restante confirmado no escopo local desses contratos. Não foram usados dados, rede ou serviços reais.
