# Sequência — chamar próximo

```mermaid
sequenceDiagram
    participant A as Atendente
    participant API as API Flask
    participant S as queue_service
    participant DB as MySQL
    A->>API: POST /atendimentos/chamar-proximo {guiche}
    API->>S: chamar_proximo(usuario, guiche)
    S->>S: exige expediente · Lock do processo
    S->>DB: BEGIN · FOR UPDATE estado_fila
    S->>DB: SELECT próxima senha ... FOR UPDATE SKIP LOCKED
    S->>DB: UPDATE senhas SET status=CHAMADA WHERE id=? AND status=AGUARDANDO
    S->>DB: INSERT chamadas, historico_status · COMMIT
    API-->>A: 200 {senha}
```
