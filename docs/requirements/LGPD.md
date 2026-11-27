# Tratamento de dados — LGPD
| Princípio | Aplicação |
|---|---|
| Minimização | O cliente é **anônimo**: a senha não guarda nome, CPF, telefone ou IP. Atendentes: apenas nome e login. |
| Finalidade | Dados de atendentes servem só a autenticação, controle de acesso e auditoria operacional. |
| Segurança | Senhas com hash scrypt + salt; JWT com expiração; perfis; segredos só em variáveis de ambiente; bloqueio após 5 falhas de login; mensagem de login genérica; cabeçalhos de segurança; validação de entrada (injeção SQL evitada via ORM parametrizado). |
| Registro de acesso | Tabela `log_acesso` (usuário, método, rota, status, hora). **IP mascarado** (último octeto zerado; IPv6 truncado). |
| Transparência / retenção | Recomenda-se reter `log_acesso` por 6 meses (Marco Civil, art. 15) e anonimizar/excluir usuários desativados. |
| Exposição | O painel público só mostra senha, guichê e horário — nunca dados de atendentes. Relatórios e auditoria: somente GESTOR. |
