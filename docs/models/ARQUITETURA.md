# Arquitetura, decisões e diagramas

## Camadas
```
HTTP (Flask blueprints: app/api)      → validação de entrada, status HTTP, serialização
   ↓
Serviços (app/services)               → TODAS as regras de negócio (fila, estados, relatórios, simulação)
   ↓
Modelos / SQLAlchemy (app/models)     → persistência; constraints e índices no banco
Transversais: security.py (JWT, hash, perfis, log de acesso) · errors.py (erros padronizados) ·
              observability.py (logs JSON, request-id, /metricas) · clock.py (relógio injetável) · config.py (env)
```
Controllers não contêm regra de negócio. O relógio é injetável (`clock`), o que permite testar expediente e simular um dia inteiro.

## ADR-001 — Estratégia de concorrência
**Problema:** dois atendentes chamando ao mesmo tempo não podem receber a mesma senha, e a alternância SP→SE|SG é estado global.
**Decisão (defesa em profundidade):**
1. `threading.Lock` no processo (cobre SQLite/worker único);
2. `SELECT … FOR UPDATE` na linha `estado_fila` do dia (serializa a decisão de alternância entre processos no MySQL);
3. `SELECT … FOR UPDATE SKIP LOCKED` ao escolher a senha (nunca disputa linha já travada);
4. `UPDATE … WHERE id=? AND status='AGUARDANDO'` (compare-and-set); `rowcount=0` ⇒ perdeu a disputa, tenta a próxima;
5. `UNIQUE (data_ref, tipo, sequencia)` e `UNIQUE (numero)` garantem numeração sem duplicidade; em corrida, a emissão repete.
Deadlocks/lock-wait são tratados com até 4 retentativas com backoff.
**Por que não fila em memória?** Perderia estado em queda do processo e não funciona com múltiplos workers.
**Demonstração:** `pytest tests/test_concorrencia.py` e `python scripts/demo_concorrencia.py` (5 atendentes, barreira de threads).

## ADR-002 — Alternância com fila vazia
Padrão `[SP] → [SE|SG] → [SP] → …`. O "slot" da vez é persistido em `estado_fila`. Se o grupo da vez está vazio, o outro grupo é atendido **sem consumir a vez** (o slot só avança quando o grupo da vez é atendido). Em `SE|SG`, SE tem prioridade sobre SG (SP > SE > SG). FIFO dentro do tipo.

## ADR-003 — Descarte
* ~5% (`TAXA_DESCARTE`): a senha nasce marcada como abandono; ao ser alcançada pela fila é descartada (`descartada_em`, motivo `ABANDONO_SIMULADO`) e **pulada**, sem virar chamada.
* Fim de expediente: senhas `AGUARDANDO` são descartadas (`FIM_EXPEDIENTE`) de forma idempotente e preguiçosa (qualquer chamada/painel/relatório após 17h) e por `flask fechar-expediente` (cron).
O descarte é um atributo (não um 8º estado) para manter a máquina de 7 estados do edital.

## ADR-004 — Não comparecimento
Após a 2ª chamada (`CHAMADA_NOVAMENTE`) o atendente registra `nao-comparecimento` **ou** simplesmente chama a próxima: o sistema encerra a anterior como `NAO_COMPARECEU` e segue.

## Máquina de estados
Diagrama em [`uml/maquina-de-estados.md`](uml/maquina-de-estados.md) (fonte Mermaid: `maquina-de-estados.mmd`).
Toda mudança passa por `registrar_status()` (valida a tabela `TRANSICOES` e grava `historico_status`).

## Casos de uso
Diagrama em [`uml/casos-de-uso.md`](uml/casos-de-uso.md) (fonte Mermaid: `casos-de-uso.mmd`).

## Modelo entidade-relacionamento
Diagrama em [`../mer/mer.md`](../mer/mer.md) (fonte Mermaid: `mer.mmd`).
Índices: `ix_senhas_fila (data_ref,status,tipo,sequencia)` (busca da próxima senha), `uq_senha_dia_tipo_seq`, `ix_chamadas_em` (painel).

## Sequência — chamar próximo
Diagrama em [`uml/sequencia-chamar-proximo.md`](uml/sequencia-chamar-proximo.md) (fonte Mermaid: `sequencia-chamar-proximo.mmd`).

## Front end (React 19 + Vite)
`frontend/src`: `api.js` (cliente com erros normalizados e timeout) · `auth.jsx` (sessão e rotas por perfil) · `hooks.js` (`usePolling` com backoff) ·
`speech.js` (áudio via Web Speech API) · `pages/` (Tótem, Painel, Atendente, Gestor) · `components/` (layout, acessibilidade, banner de conexão).
O painel detecta novas chamadas por `chamada_id` (não repete áudio de chamadas já vistas ao recarregar) e, se a API cair, mantém a última leitura em cache com aviso de instabilidade.
