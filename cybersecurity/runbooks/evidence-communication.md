# IR-08 — Evidências e comunicação de incidentes

## Evidência e custódia
- Defina fonte, autoridade de acesso, escopo, janela, identificador, coletor, hora UTC, versão e razão da coleta. Registre também diferenças de relógio conhecidas e lacunas.
- Preserve originais em armazenamento autorizado, com leitura e escrita limitadas. Trabalhe em cópias redigidas quando possível. Calcule SHA-256 de arquivos preservados com ferramentas existentes quando essa verificação for apropriada; registre o digest, origem e verificação posterior. Hash não prova autenticidade nem cadeia de custódia sozinho.
- Registre cada transferência de custódia: ID, quem entregou/recebeu, objetivo, horário, local autorizado e resultado da verificação. Guarde restrições de acesso. Não copie dados reais além do necessário, não reproduza segredos e não envie evidência bruta por chat.
- Registros deletados ou indisponíveis devem constar como lacunas. Não reconstruir evidência faltante por suposição.

### Modelo de inventário
| ID da evidência | Origem e janela UTC | Autorização | Coletor | Método e versão | Digest se aplicável | Local protegido (referência) | Restrições | Verificação/remessa |
|---|---|---|---|---|---|---|---|---|
| preencher | preencher | preencher | preencher | preencher | não aplicável/preencher | referência sem segredo | preencher | preencher |

## Comunicação
- Coordenador mantém situação atual, fatos confirmados, hipóteses, impacto conhecido, contenções executadas/aprovadas, lacunas, próxima ação e responsáveis.
- Em incidente com possível comprometimento de canais internos, escolha canal alternativo seguro aprovado. Verifique destinatários.
- O responsável por privacidade/conformidade avalia deveres legais, contratos, jurisdição e prazo aplicável; não presuma que a legislação ou prazo de outro país se aplica. Não dispare notificação a terceiros sem autorização.
- Comunicados devem separar impacto confirmado de possibilidade; nunca prometer segurança, prazo de retorno sem base ou inexistência de vazamento pela simples ausência de registro.
- Não publicar credenciais, identificadores pessoais desnecessários, configurações sensíveis ou detalhes técnicos que aumentem risco.

### Modelo de atualização interna
- Incidente e classificação:
- Janela UTC e situação:
- Fatos confirmados com IDs de evidência:
- Hipóteses e limitações:
- Impacto conhecido:
- Ações executadas (autorizações, resultados):
- Próxima ação, dono e horário/condição para próxima atualização:
- Decisão pendente:
- Destinatários autorizados:

### Critério de conclusão
Evidências preservadas, comunicações necessárias encaminhadas por responsável autorizado, histórico de decisões disponível, riscos residuais e ações pendentes explicitados no encerramento. Fontes: [IR-S01, IR-S03 e IR-S04](../references/incident-sources.md).
