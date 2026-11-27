# Casos de uso

```mermaid
flowchart LR
    AC([Cliente AC]) --> U1(Emitir senha SP/SG/SE no tótem)
    AC --> U2(Ver painel)
    AA([Atendente AA]) --> U3(Login)
    AA --> U4(Chamar próximo / chamar novamente)
    AA --> U5(Iniciar e encerrar atendimento)
    AA --> U6(Registrar não comparecimento)
    GE([Gestor]) --> U7(Cadastrar atendentes e guichês)
    GE --> U8(Relatórios, auditoria e indicadores)
    AS([Sistema AS]) --> U9(Alternância, expediente, descarte, TM simulado)
```
