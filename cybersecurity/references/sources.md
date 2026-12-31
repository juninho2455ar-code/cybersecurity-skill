# Fontes oficiais e aplicabilidade

Consulta inicial: 2026-12-24, UTC. Este pacote usa formulação original de controles defensivos. Não é uma reprodução ou atestado de conformidade. Verifique novamente versões aplicáveis ao projeto; registre versões reais dos frameworks, sistema, provedor e as seções exatas quando mapear requisitos.

| Fonte | Edição consultada | Aplicabilidade |
|---|---|---|
| [OWASP ASVS](https://asvs.owasp.org/downloads/) | 5.0.0 estável | base de requisitos técnicos web/API; selecionar nível por risco e confirmar identificador exato no texto oficial |
| [OWASP API Security](https://api-security.owasp.org/editions/2023/en/0x11-t10/) | 2023 | inventário, decisões por objeto, fluxos e limites; não substitui ASVS |
| [NIST SSDF](https://csrc.nist.gov/Pubs/sp/800/218/Final) | SP 800-218 v1.1 final | engenharia, cadeia de entrega, verificação; v1.2 em rascunho não é requisito final |
| [NIST Digital Identity](https://pages.nist.gov/800-63-4/) | SP 800-63 rev. 4 | risco e assurance de identidade; requisitos específicos variam por contexto |
| [PCI SSC PCI DSS](https://blog.pcisecuritystandards.org/just-published-pci-dss-v4-0-1) | v4.0.1 | se dados de cartão e sistemas que impactam sua segurança estiverem no escopo; validar com adquirente/assessor |
| [PCI SSC FAQ 1335](https://www.pcisecuritystandards.org/faqs/1335/) | FAQ consultada | dados bancários isolados não constituem dados de cartão; Pix isolado não implica todos os requisitos PCI |
| [Banco Central: segurança no Pix](https://www.bcb.gov.br/estabilidadefinanceira/pix-seguranca) | página atual | camadas, autenticação, controles e sinais de risco nas operações Pix; distinguir participante e integrador |
| [Resolução BCB 85](https://bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=85&tipo=Resolu%C3%A7%C3%A3o+BCB) | texto consolidado consultado | política cibernética e contratação de serviços para entidades no escopo definido pelo BCB; não aplicar automaticamente a qualquer SaaS |
| [Resolução CMN 4.893](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=4.893&tipo=Resolu%C3%A7%C3%A3o+CMN) | texto consolidado consultado | instituições autorizadas no escopo, com exclusões expressas; determinar aplicabilidade com jurídico/compliance |
| [ANPD comunicação de incidentes](https://www.gov.br/anpd/pt-br/anpd/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis) | Res. CD/ANPD 15/2024 | controlador avalia risco/dano relevante e prazo legal; envolver encarregado/jurídico e não presumir que todo evento exige comunicação |

## Uso
Aplique controles técnicos proporcionais ao risco mesmo sem obrigação regulatória, mas não afirme conformidade bancária, PCI ou LGPD. Registre fundamento, aplicabilidade, responsável, evidência e exceções. A validação regulatória exige análise do escopo e profissionais responsáveis. As fontes específicas por módulo estão nas políticas e em [API](api-sources.md), [pagamentos](payments-sources.md), [infraestrutura](infrastructure-sources.md), [incidentes](incident-sources.md).
