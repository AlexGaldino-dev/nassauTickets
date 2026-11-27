# Disponibilidade e recuperação de desastres
## Banco ou back end indisponível
| Mecanismo | Implementação |
|---|---|
| Erros padronizados | Falha de conexão/banco ⇒ `503 BANCO_INDISPONIVEL` com `Retry-After: 5` e `detalhes.orientacao_front`. Erros inesperados ⇒ `500 ERRO_INTERNO` sem vazar detalhes. |
| Retentativas | Pool com `pool_pre_ping` (reconecta); chamadas da fila repetem até 4× em deadlock/lock-wait; emissão repete em corrida de sequência. |
| Health check | `GET /saude` (liveness) e `GET /saude/pronto` (readiness: testa o banco; 503 se degradado). Usado no `docker-compose`. |
| Backup | `python scripts/backup.py` (SQLite: backup consistente; MySQL: `mysqldump --single-transaction`). Agendar via cron/Task Scheduler (ex.: horário e ao fechar o expediente). |
| Restauração | SQLite: copiar o `.db` de `backups/`. MySQL: `mysql lab_atendimento < backups/lab_AAAAMMDD.sql`; depois `flask db upgrade`. RPO ≈ intervalo do backup; RTO ≈ minutos. |
| Observabilidade | Logs JSON com `request_id`; `/metricas` (formato Prometheus). |

## O que o front end e o painel devem exibir
* **Totem**: ao receber 503 → "Sistema temporariamente indisponível. Procure a recepção." e repetir com backoff (5s, 10s, 20s). Não exibir senha sem resposta 201.
* **Atendente**: banner "Sem conexão com o servidor"; bloquear botões de chamada; reenviar a ação apenas quando `/saude/pronto` voltar a 200 (as ações são validadas por estado, então reenvio não duplica chamada).
* **Painel**: manter em tela as últimas 5 senhas já recebidas (cache local) e mostrar aviso discreto de instabilidade; consultar `/api/v1/painel` a cada 2–3 s e, em falha, usar backoff.
