# Front end — Controle de Atendimento (React 19 + Vite)

## Executar
```bash
cd frontend
npm install
npm run dev          # http://localhost:5173  (o Vite encaminha /api e /saude para http://127.0.0.1:5000)
```
Suba antes a API (README da raiz). Fora do horário 07h–17h use `IGNORAR_EXPEDIENTE=true` no `.env` da API.
Outra URL para a API: `VITE_PROXY_TARGET` (proxy de dev) ou `VITE_API_ORIGIN` (produção; inclua a origem em `CORS_ORIGINS`).

## Telas
| Rota | Perfil | Função |
|---|---|---|
| `/totem` | público (AC) | 3 botões grandes (SP, SG, SE); exibe a senha e volta sozinho; avisa expediente encerrado e indisponibilidade. |
| `/painel` | público | 5 últimas senhas, destaque da atual com guichê, selo "ÚLTIMA CHAMADA" na 2ª chamada, **áudio** (botão "Ativar áudio": navegadores exigem um clique). |
| `/login` | — | Login de atendente/gestor. |
| `/atendente` | AA | Escolher guichê; *Chamar próximo*, *Chamar novamente*, *Iniciar*, *Encerrar*, *Não compareceu*; fila por tipo (sem revelar a próxima); modo demonstração. |
| `/gestor` | gestor | Relatórios diário/mensal, TM, indicadores, detalhado e auditoria (paginados, exportação CSV); cadastro de usuários e guichês; simulação de um dia. |

## Recuperação de desastres (comportamento do front)
* Banner global quando `/saude/pronto` falha (servidor fora do ar ou banco indisponível), com reconexão automática (backoff).
* Painel: mantém a última leitura (também em `localStorage`), avisa a instabilidade e **não repete áudio** de chamadas antigas ao reconectar.
* Tótem: mensagem "Procure a recepção"; não reenvia sozinho (evita senhas duplicadas).
* Atendente/gestor: erros 503 viram mensagem padronizada; 401 encerra a sessão.

## Acessibilidade
Idioma `pt-BR`, link "ir para o conteúdo", rótulos e `aria-live`/`role="alert"`, foco visível, navegação por teclado (abas com setas), tabelas com legenda, alto contraste, A−/A/A+, alvos ≥ 44 px, `prefers-reduced-motion`. A cor nunca é a única pista (sempre há texto/sigla).

## Testes
```bash
npm test                  # unitários (áudio, formatação, CSV)
npm run test:integracao   # integração REAL: telas React + API Flask no ar (:5000) e `npm run dev` (:5173)
npm run build             # build de produção em dist/
```
Docker: `docker compose up --build` (na raiz) serve o front em http://localhost:8080 via nginx.
