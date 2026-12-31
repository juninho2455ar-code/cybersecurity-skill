# Laboratório V2: persistência de contenção e liberação

O [modelo](../examples/risk_state_store.py) representa um armazenamento de restrições locais em SQLite, isolado por organização e tipo de operação. A geração de um hold é persistente; repetição de alerta não clona estado. Duas identidades vigentes distintas, com papel de recuperação e garantia recente representados por fixtures, precisam aprovar a mesma geração. A mudança crítica e evento de auditoria são gravados na mesma transação. Testes cobrem reabertura do banco, concorrência de duas threads, falha de auditoria e invalidação de aprovação antiga.

```sh
python -B -m unittest discover -s tests -p test_risk_state_store.py -v
```

Nunca exponha funções diretamente a requisições. O sinal confiável e os operadores são objetos de teste, não verificações reais. O laboratório não integra o [guard local](../examples/risk_controls.py), gateway, IdP, relógio, detector de anomalias, alertas ou fontes distribuídas; não prova que a decisão permanece válida até o efeito externo. A leitura indisponível pode gerar exceção em vez de booleano: um serviço que usa a consulta deve tratar falha como pendência/negação de operação sensível, jamais como ausência de hold. Não há migração, proteção contra restauração antiga, eliminação de auditoria, autenticação de logs, RTO/RPO real, retenção ou cotas. A inicialização usa arquivo exclusivo conhecido no laboratório; não aponte a bases de dados reais. Antes de usar em produto real, revisar autenticação/autorizações atuais, durabilidade, proteção de logs, limites, impacto de falso positivo e recuperação autorizada conforme [política RISK](../policies/risk-response.md).

Fonte técnica: [Python sqlite3](https://docs.python.org/3/library/sqlite3.html), [SQLite transações](https://sqlite.org/lang_transaction.html), consulta 2026-12-24. Controle local de geração e alçada é decisão de desenho, não imposição da fonte.

Revisão V2: snapshots contraditórios ou duplicados do mesmo sujeito são recusados, mesmo se uma entrada afirma aprovação atual. A trilha local vincula referências sintéticas de aprovadores à geração. Em produção tais referências precisam ser minimizadas e protegidas, não segredos ou PII desnecessária. 
