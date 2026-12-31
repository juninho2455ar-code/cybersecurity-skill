# V2: cobertura de caminhos alternativos por efeito

Mapear endpoints, serviços, workers e integrações de cada efeito de negócio (não apenas URL). A mesma alteração relevante pode existir em uma rota de administração, worker e API interna. Políticas equivalentes devem ser aplicadas na fronteira efetiva, incluindo contexto do solicitante, tenant, estado, falha e trilha. Uma política de frontend não prova autorização. Uma identidade técnica do worker não elimina a necessidade de validar o contexto e a intenção original quando estes determinam a ação.

O [modelo de declaração](../templates/effect-map-sample.json) reúne operações e grupos de efeito. Preencha com referências sanitizadas reais obtidas no projeto autorizado; não inclua segredos, credenciais ou dados reais desnecessários. Atribua política de decisão/tenant/falha canônica por efeito e registre cada interface, sua fronteira, teste e dono. Para crítico, declare revalidação de contexto próximo ao efeito e trilha auditável.

```sh
python -B scripts/check_effect_map.py templates/effect-map-sample.json
```
A ferramenta apenas verifica consistência e cobertura de metadados declarados. Não descobre rotas escondidas, não inspeciona código, não autentica evidência, não comprova equivalência e não substitui testes do projeto real. Comparar lista de operações com inventário do framework, registros de proxy e workers, conforme escopo. Se um caminho legitimamente possui política distinta, explique, modele como efeito específico e reveja risco; não force igualdade textual para passar validação.

A revisão adicionou validações para IDs canônicos e contratos textualmente idênticos após normalização simples (maiúsculas/minúsculas/espaços). Não deduz equivalência semântica entre descrições diferentes; a revisão do inventário continua obrigatória.
