# V2: restrição de rota empresarial em ASGI local

Laboratório opcional com FastAPI/TestClient in-process, sem escutar portas. Uma rota fictícia de manutenção altera apenas contador em memória depois da decisão de acesso. Uma rota de leitura legítima e o outro tenant permanecem disponíveis durante hold selecionado. O adaptador de risco e de identidade é injetado por testes, não recebe autoridade do corpo/cabeçalho do cliente e não é um serviço de autenticação. Nenhuma conta real, segredo, login, detecção de invasão ou manutenção de servidor é realizada.

```sh
python -B -m unittest discover -s optional_tests -p test_fastapi_risk_boundary.py -v
```
Dependências conforme [laboratório FastAPI V1](fastapi-lab.md). A trava é exclusivamente local, com objetos de fixture. Não integra a persistência de [estado de risco](risk-state-store-lab.md), não implementa sessões, controle CSRF, autenticação, autorização de produção, logs duráveis, distribuição, cancelamento, ações remotas, recuperação real ou proxy. O corpo não usado da requisição não constitui implementação de validação de entradas; o exemplo é deliberadamente restrito à decisão de risco. Em produto real usar proteção adequada ao framework, validações no ponto de efeito e revisão. Uma rota 423/403 não é prova de invasão, é resposta de política contextual. 

Revisão V2: sinal de credencial na requisição confiável retorna hold para aquela decisão; não resolve sozinho estado persistente de todas as requisições. Só um evento explicitamente validado pela autoridade de risco e aplicado pelo setup interno altera a restrição local. O guard reavalia a identidade no ponto local antes da mutação; a revogação entre resolução inicial e efeito nega o contador. Em aplicação real, uma fonte indisponível não equivale a permissões válidas. 
