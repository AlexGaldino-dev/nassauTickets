# Máquina de estados

```mermaid
stateDiagram-v2
    [*] --> EMITIDA
    EMITIDA --> AGUARDANDO
    AGUARDANDO --> CHAMADA : chamar próximo
    CHAMADA --> CHAMADA_NOVAMENTE : chamar novamente
    CHAMADA --> EM_ATENDIMENTO : iniciar
    CHAMADA_NOVAMENTE --> EM_ATENDIMENTO : iniciar
    CHAMADA_NOVAMENTE --> NAO_COMPARECEU : 2 chamadas sem comparecer
    EM_ATENDIMENTO --> ATENDIDA : encerrar
    ATENDIDA --> [*]
    NAO_COMPARECEU --> [*]
```
