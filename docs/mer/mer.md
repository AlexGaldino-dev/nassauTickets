# Modelo entidade-relacionamento

```mermaid
erDiagram
    usuarios ||--o{ senhas : atende
    guiches ||--o{ senhas : "usado em"
    senhas ||--o{ chamadas : possui
    senhas ||--o{ historico_status : registra
    usuarios ||--o{ chamadas : realiza
    usuarios ||--o{ log_acesso : gera
    usuarios { int id PK  string login UK  string senha_hash  string perfil  bool ativo }
    guiches { int numero PK  bool ativo }
    senhas { int id PK  date data_ref  string tipo  int sequencia  string numero UK  string status  datetime emitida_em  int atendente_id FK  int guiche_numero FK  datetime primeira_chamada_em  datetime segunda_chamada_em  datetime inicio_atendimento_em  datetime fim_atendimento_em  datetime descartada_em }
    chamadas { int id PK  int senha_id FK  int atendente_id FK  int guiche_numero FK  int ordem  datetime chamada_em }
    historico_status { int id PK  int senha_id FK  string de  string para  datetime em }
    estado_fila { date data_ref PK  string proximo_slot }
    log_acesso { int id PK  int usuario_id FK  string rota  int status_http  string ip_mascarado  datetime em }
```
