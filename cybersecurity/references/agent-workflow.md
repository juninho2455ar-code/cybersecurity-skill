# Coordenação de agentes

Os 10 papéis são instruções portáveis, não serviços de IA instalados nem processos em segundo plano. Se o executor tem ferramenta de delegação e autorização, abra grupos de acordo com suas vagas. Se não, execute papéis sequencialmente e deixe a independência externa pendente. Nenhum papel substitui permissão real.

## Protocolo
- Principal prepara escopo, snapshots, inventário e IDs de controles. Define um responsável por arquivo, ou revisão somente leitura.
- Grupo 1: identidade, autorização, APIs, finanças (se aplicável). Grupo 2: servidor, cadeia de fornecimento, incidentes. Cada especialista retorna achados, testes e dependências de outro domínio.
- Engenheiro recebe somente correções priorizadas e contexto suficiente. Não compartilhe segredos. Divergências sobre a mesma função viram tarefa única com dono.
- Revisor independente recebe versão congelada, evidência e escopo. Em modo de construção, executa cenários sintéticos isolados. Não dê resposta esperada antes de revisar. A versão revisada precisa ser identificável.
- Principal aplica gate, documenta divergências, controles não testados, riscos residuais e próximos passos. Um especialista não aprova sozinho seu próprio patch. Somente reexecute conjuntos afetados por mudanças ou falhas.

## Contrato de saída por agente
Registro: agente, versão do escopo, arquivos revisados, controles aplicáveis, achados no formato de finding.json, evidências (sem valores sensíveis), testes executados e não executados, mudanças realizadas, bloqueios e dependências. Se nenhum achado foi confirmado, diga onde e como revisou; não diga “seguro”.

## Checkpoint
Salvar data/hora, versão/commit, arquivos criados e alterados, resultados observados, dados e ambientes utilizados, bloqueios, próxima ação e revisor. Se interrompido, retomar do último checkpoint e conferir o estado antes de editar.
