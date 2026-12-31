# Laboratório de orçamento e falha de dependência

**Finalidade:** demonstrar AP-10 e AP-15 da [política de aplicação](../policies/application.md), com uma função local de admissão que contabiliza custo, restringe execução simultânea e decide explicitamente o que ocorre quando seu armazenamento falha. É um laboratório de engenharia, não scanner, ataque de carga, prova de capacidade ou serviço web.

## Componentes

- [Código Python](../examples/operation_budget.py) — Python 3.11+, biblioteca padrão.
- [Testes de regressão](../tests/test_operation_budget.py) — dados fictícios, relógio injetado, até dois trabalhadores locais, falhas simuladas, sem sockets nem contas reais.

Na pasta da skill:

```sh
python examples/operation_budget.py
python -m unittest discover -s tests -p test_operation_budget.py -v
```

## Configuração demonstrativa

Valores são exemplos, não recomendações universais para sistemas de produção.

| Operação local | Custo ilustrativo |
|---|---:|
| Leitura | 1 unidade |
| Exportação | 3 unidades |
| Alteração de configurações | 2 unidades |

| Dimensão | Limite do exemplo |
|---|---:|
| Por tenant, por janela | 6 unidades |
| Agregado, por janela | 10 unidades |
| Duração da janela fixa | 60 segundos monotônicos |
| Número máximo de tenants contabilizados por janela | 8 |
| Concorrência global | 2 operações |
| Concorrência por tenant | 1 operação |

O serviço fornece uma identidade que já foi autenticada e autorizada, com o tenant derivado do contexto verificado no servidor. O gate não autentica, não atribui papel ou permissão e não deve receber contexto cuja identidade venha de uma string/header do cliente. Nenhum IP é tratado como identidade. A operação é um enum mapeado para custo fixo do servidor; valores de custo não podem vir da requisição.

## Fluxo

1. Validar tipo de contexto atual e operação cadastrada. A autorização de negócio precede a admissão.
2. Reservar slot de execução com trava curta. Se não houver vaga, recusar imediatamente sem fila e sem debitar orçamento.
3. Sob uma única trava do armazenamento, obter janela do relógio monotônico, expirar a contabilidade anterior quando for devido, conferir capacidade de tenants e limites individual/agregado. Debitar ambos atomicamente apenas quando houver admissão.
4. Executar a operação protegida somente se o controle confirmar a reserva.
5. Liberar slot no `finally`, inclusive após exceção da operação ou indisponibilidade de armazenamento. Não estornar o orçamento consumido ao falhar; tentativas admitidas também podem consumir recursos.

A janela fixa permite novos custos na fronteira entre janelas; **a concorrência não é reiniciada** por essa transição. A contabilidade de tenants permanece limitada; quando a capacidade é preenchida, negar nova entrada em vez de descartar um tenant ativo e perder o histórico de consumo. A contabilização de admitidos não é contabilização de volume de tráfego ou filas: controles de borda e recursos também são necessários.

## Falhas e interface HTTP (orientação, não implementada)

| Condição | Decisão local | Contrato HTTP a adaptar |
|---|---|---|
| Identidade/ação inválida | não iniciar | autenticação e autorização conforme framework e contrato, não expor detalhes internos |
| Limite/concorrência esgotados | não iniciar | 429 quando é limitação, com informação de retry somente se conhecido e adequado |
| Monitor de orçamento indisponível | não iniciar nenhuma operação no exemplo | 503 ou erro adequado, sem simular sucesso |
| Operação admitida falha | liberar slot; custo permanece | erro explícito e resposta conforme o domínio; resultado desconhecido deve ter reconciliação |
| Relógio inválido/regredido | negar nova admissão | erro de dependência; não reiniciar orçamento para contornar falha |

Operações sensíveis não devem ganhar permissão por indisponibilidade da dependência obrigatória. Uma leitura pública de baixo risco pode ter estratégia de contingência documentada, mas o exemplo intencionalmente **não** implementa modo degradado. O contrato de erro nunca inclui a identidade de outros tenants ou o estado de suas quotas. A decisão deve gerar eventos de observabilidade redigidos, sem credenciais nem corpo da requisição.

## Evidências esperadas

- Aceitar operações legítimas e contabilizar custos diferentes.
- Negar acima do teto por tenant e do teto agregado, sem descontar recusas.
- Limitar o mapa de tenants e expirar contabilidade na janela correta.
- Negar relógio inválido ou regressão de tempo.
- Negar operação sensível quando o orçamento não está disponível e demonstrar recuperação após retorno do controle.
- Confirmar ausência de efeito protegido em caso de falha da admissão.
- Liberar slots após exceção e manter débito já consumido.
- Usar duas tarefas simultâneas para verificar teto global; impedir uma segunda operação do mesmo tenant.
- Verificar que mudança de janela não abre slot em uso e que duas reservas simultâneas não excedem teto agregado.
- Validar configuração e rejeitar tipo de identidade/operação inesperado.

## Integração real: decisões que permanecem abertas

- **Processo único:** contabilidade e concorrência são compartilhadas somente com instância compartilhada no mesmo processo. Reiniciar perde estado; réplicas independentes multiplicam limites. Para serviço distribuído, usar mecanismo transacional suportado e medir seu comportamento com stubs locais, depois staging autorizado. Evitar solução própria de consenso. Revisar atomicidade de contador e tempo de expiração, relógio consistente, concorrência, isolamento e disponibilidade. Quotas financeiras não dependem apenas de limitador de API.
- **Janela fixa:** consumo perto da fronteira de janela pode concentrar trabalho. Se risco e perfil de tráfego exigirem suavização, escolher mecanismo de orçamento suportado com semântica documentada e testes de propriedades; combinar com concorrência e limites externos.
- **Sem timeout ou cancelamento no código:** slot permanece até o retorno/erro; uma operação bloqueada esgota vagas. Introduzir deadline do servidor, cancelamento cooperativo, limites de trabalho e timeout de armazenamento. Não depender de liberação prematura enquanto efeito anterior ainda está em execução. Em caso de resultado financeiro desconhecido, conciliar.
- **Pesos fixos:** estimativas devem usar tamanho de resposta, consultas, CPU, I/O, filas e dependências. Atribuir custo no servidor, antes do trabalho custoso; estimar e limitar variáveis de custo no contrato.
- **Sem acesso de rede/HTTP:** não testa proxy, limites de conexão, consumo anterior à admissão, múltiplos protocolos, sessão real, cache, CORS, decisões no navegador, performance ou comportamento de provedores. Também não implementa bloqueio de IP.
- **Justiça e disponibilidade:** tenants legítimos podem disputar teto agregado. Definir limites por risco/serviço/plano, reservar capacidade apropriada e alertar sobre escassez sem relaxar autorização. Um teto de mapa atingido pode negar tenants legítimos: dimensionar e monitorar.
- **Observabilidade:** o snapshot do exemplo expõe somente estado agregado local. Adicionar eventos de admissão/recusa, latência, consumo por categoria e disponibilidade de armazenamento conforme política; não publicar identificadores privados sem necessidade.
- **Não é prova de segurança:** testes verificam código local, não implantação e nem tráfego real.

Referências de aplicabilidade e URLs verificadas em [api-sources.md](api-sources.md): OWASP API Top 10 edição 2023 (consumo e automação de operações), ASVS 5.0.0, guias REST e validação. Os limites e algoritmo local são projeto original do exemplo, não prescrições OWASP.
