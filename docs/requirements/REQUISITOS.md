# Rastreabilidade: requisitos do edital → implementação
Fonte das regras: documento "Sistema para controle de atendimento" (v06, 18/08/2026, Prof. João Ferreira) — ver `Atividade_-_Sistema_para_controle_de_atendimento.pdf` nesta pasta.
Agentes: **AS** (sistema), **AA** (atendente) e **AC** (cliente, anônimo). Decisões onde o documento deixa a critério do sistema: ver `docs/models/ARQUITETURA.md` (ADR-002 a ADR-004).

## Requisitos funcionais
| ID | Requisito |
|---|---|
| RF01 | O AC emite senha SP, SG ou SE no tótem, sem login. |
| RF02 | O AS numera a senha `YYMMDD-PPSQ` (SQ com 3 dígitos, por tipo, reinício diário). |
| RF03 | O AA faz login (atendentes e um único gestor) e escolhe o guichê; qualquer guichê atende qualquer tipo. |
| RF04 | O AA aciona *Chamar próximo*; o AS aplica a alternância `[SP] → [SE\|SG] → [SP]…` com prioridade SP > SE > SG. |
| RF05 | O AA pode *Chamar novamente* (2ª chamada); após 2 chamadas sem comparecimento a senha é abandonada e o AS passa à próxima. |
| RF06 | O AA *inicia* e *encerra* o atendimento; atendimentos em curso podem ser concluídos após as 17h. |
| RF07 | O painel exibe as 5 últimas senhas chamadas (nunca a próxima) e toca áudio com prioridade, sequencial e guichê; na 2ª chamada, precedido por "Última chamada". |
| RF08 | O AS descarta ~5% das senhas (abandono) e as senhas restantes no fim do expediente. |
| RF09 | O gestor cadastra atendentes e guichês e consulta relatórios diários e mensais: quantitativos (geral e por tipo), detalhado por senha, TM e auditoria. |
| RF10 | O sistema apresenta indicadores de desempenho (espera, atendimento, taxas, produtividade). |
| RF11 | A senha percorre os 7 estados com transições validadas e histórico. |

## Requisitos não funcionais
| ID | Requisito |
|---|---|
| RNF01 Segurança | Hash de senha, JWT com expiração, perfis, bloqueio por tentativas, cabeçalhos de segurança, segredos fora do código. |
| RNF02 LGPD | Cliente anônimo, minimização, log de acesso com IP mascarado (`docs/LGPD.md`). |
| RNF03 Concorrência | Nenhuma senha é entregue a dois guichês (ADR-001). |
| RNF04 Disponibilidade | Health check, erros 503 padronizados, retentativas, backup, modo degradado no front (`docs/RECUPERACAO_DESASTRES.md`). |
| RNF05 Auditoria | Cada chamada/início/fim registrados com AA, guichê e horário; histórico de estados. |
| RNF06 Desempenho | Índices na busca da fila; painel consultado a cada 2 s. |
| RNF07 Acessibilidade | Front com semântica HTML, rótulos, foco visível, teclado, alto contraste, fonte ajustável, `aria-live`, alvos ≥ 44 px (WCAG 2.1 AA como meta). |
| RNF08 Portabilidade | Python/Flask + MySQL 8.0 (ou SQLite); React 19; Docker Compose. |

## Regras de negócio
RN01 expediente 07h–17h · RN02 TM simulado (SP 15±5, SG 5±3, SE 1 min/95% e 5 min/5%) · RN03 alternância e prioridades ·
RN04 duas chamadas ⇒ não comparecimento · RN05 ~5% de descarte · RN06 gestor único · RN07 painel nunca exibe a próxima senha.

| Item do edital | Onde |
|---|---|
| 5.1 Emissão SP/SG/SE sem login; numeração YYMMDD-PPSQ (SQ com 3 dígitos) | `ticket_service.emitir`, `POST /senhas` |
| 5.1 Alternância e prioridades; filas vazias | `queue_service._escolher` (ADR-002) |
| 5.1 Qualquer guichê atende qualquer tipo | `chamar-proximo` recebe `guiche` livre |
| 5.1 Expediente 07h–17h; descarte | `ticket_service.expediente_aberto/descartar_restantes` |
| 5.1 Duas chamadas → não comparecimento | `queue_service` (ADR-004) |
| 5.1 TM simulado e ~5% de descarte | `domain.tm_simulado_seg`, `TAXA_DESCARTE`, `simulation_service` |
| 5.1 Painel (5 últimas, nunca a próxima) | `GET /painel` |
| 5.1 Máquina de estados | `domain.TRANSICOES`, `registrar_status`, `historico_status` |
| 5.2 Concorrência | ADR-001, `tests/test_concorrencia.py` |
| 5.3 Segurança/LGPD | `security.py`, `docs/LGPD.md` |
| 5.4 Relatórios diário/mensal e auditoria | `report_service`, `/relatorios/*` |
| 5.5 Disponibilidade/DR | `docs/RECUPERACAO_DESASTRES.md`, `/saude*` |
| 5.6 Indicadores | `GET /relatorios/desempenho` |
| 5.7 Swagger/OpenAPI | `/api/docs`, `/api/v1/openapi.json` |
