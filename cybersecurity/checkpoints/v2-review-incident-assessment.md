# Revisão independente: avaliação IRX e gate de plano

Escopo: fixtures locais, leitura de arquivos, testes unittest; sem rede, operações de incidente real, credenciais, dados reais ou ações externas. Revisão e correção autorizadas apenas no módulo de exercício.

## Defeitos reproduzíveis e tratamento
- Registro com nome de estado arbitrário/schema inválido, horários livres ou invertidos, revisão anterior à execução e pareceres de participantes contraditórios podiam aprovar 4/4. Agora o esquema exige versão 1 inteira, estado conhecido, horários ISO UTC em ordem, revisor de participantes e revisor de objetivos coincidentes com o parecer. Revisor independente deve continuar distinto do coordenador.
- Prazo de objetivo numericamente igual em float passava como inteiro; agora exige inteiro exato.
- Estado declarado "falhou" ou resumo de 0 pontos podia coexistir com "passou" recalculado. Agora divergências quando declaradas tornam aprovação inconclusiva, sem confiar no resumo.
- Referência e template atualizados com estados e limites, mantendo status "não realizado" e nenhuma execução real. A avaliação é de metadados sintéticos: não autentica pessoas, não resolve IDs de evidências de transcrição, não mede RTO/RPO ou segurança real. Revisão humana/agente independente da transcrição permanece obrigatória.

## Testes
- test_incident_exercise.py: 17/17, inclusive sete novas regressões.
- test_verify_review_plan.py: 7/7; CLI com templates demonstra approved_in_scope somente nos metadados declarados.
- test_review_gate.py: 31/31. Plano verifica versão, escopo, inventário e aplicabilidade, não autentica aprovação nem valida completude do inventário; sem defeito novo material demonstrado no contrato documentado.
- Nenhum teste de aplicação real foi realizado.

## Hashes no momento desta revisão
8960ebcf669425c0c357408a9659f442f15d0253daa17b8da03f5566d1e50908  scripts/assess_incident_exercise.py
b1658ff1f6227ae692f9095d35220cbdab88db7f749c95426e022e57d810c378  tests/test_incident_exercise.py
45d7e316a530697ba46e5f7d8a4d85622064f11f6f1cd07f8291ff66c7934b2c  templates/incident-exercise-record.json
6b8ace55b131bc759743b62e8c37ce4238f19c7371cae82851170870f71752c5  references/incident-exercises.md
a218b8829683a1b34918a31175553b9aa230b63302cc9da225bd64ef011b66b6  scripts/verify_review_plan.py
da8fe2619ec0ace004e5f8cff2dd29abb99fdd03e7c1535f3b8d27d643642e90  scripts/review_gate.py
