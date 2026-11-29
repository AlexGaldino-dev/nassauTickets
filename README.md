# nassauTickets

Sistema de Controle de Atendimento para um Laboratório de Análises Clínicas.
Projeto desenvolvido em grupo na UNINASSAU (semestre 2026.2), nas disciplinas de Back End Frameworks e Front End.

## Descrição

O nassauTickets controla a emissão, a fila, a chamada e o atendimento de senhas de um laboratório de análises clínicas.
Três agentes interagem com o sistema:

- **AS (Agente Sistema):** emite as senhas, aplica as regras da fila, atualiza o painel e registra a auditoria.
- **AA (Agente Atendente):** chama o próximo cliente, inicia e encerra o atendimento no guichê.
- **AC (Agente Cliente):** retira a senha no totem, de forma anônima, e aguarda a chamada no painel.

Há três tipos de senha: **SP** (prioritária), **SG** (geral) e **SE** (retirada de exames).
A numeração segue o padrão `YYMMDD-PPSQ` (por exemplo `261123-SP001`), com sequência por tipo e reinício diário.

## Objetivo

Aplicar, em um projeto completo, os conceitos de desenvolvimento Web: back end com API REST, front end em React,
banco de dados, regras de negócio, segurança, LGPD, acessibilidade, documentação e versionamento com Git/GitHub.

## Tecnologias utilizadas

| Camada | Tecnologia |
|---|---|
| Front end | React 19, Vite, React Router |
| Back end | Python 3.12+, Flask, SQLAlchemy, Flask-Migrate (Alembic) |
| Banco de dados | MySQL 8 (ou SQLite para desenvolvimento) |
| Autenticação | JWT (PyJWT), hash de senha scrypt |
| Documentação da API | OpenAPI / Swagger UI |
| Testes | Pytest (back end) e Vitest (front end) |
| Infraestrutura | Docker e Docker Compose (opcional) |

### Por que Flask no back end

A infraestrutura do laboratório permite Node.js com Express, Java com Spring Boot ou Python com Flask/FastAPI.
O grupo escolheu **Python com Flask** pelos motivos técnicos abaixo:

- é um microframework leve, o que deixa a arquitetura em camadas (rotas, serviços e modelos) explícita e fácil de explicar;
- SQLAlchemy e Alembic oferecem modelagem relacional, migrations e controle transacional, necessários para a regra de **concorrência** da fila (`SELECT ... FOR UPDATE SKIP LOCKED`);
- Python permite escrever testes automatizados de concorrência e de simulação com pouco código;
- o ecossistema traz autenticação (JWT), validação e documentação OpenAPI sem grande complexidade.

## Visão geral da arquitetura

```
Cliente (totem)   Painel         Atendente        Gestor
      \              |              |               /
       +-------- Front end React (frontend/) -------+
                         | HTTP / JSON (REST /api/v1)
                         v
        Back end Flask (backend/): rotas -> serviços (regras) -> modelos
                         |
                         v
                  MySQL 8 / SQLite
```

- **Rotas** (`backend/app/api`): validam entrada e devolvem JSON.
- **Serviços** (`backend/app/services`): concentram as regras de negócio (alternância, estados, expediente, relatórios).
- **Modelos** (`backend/app/models.py`): persistência, constraints e índices.
- **Front end** (`frontend/src`): páginas, componentes reutilizáveis, serviço de API e hooks.

Regras principais: alternância `[SP] → [SE|SG] → [SP]`, prioridade SP > SE > SG, expediente das 07h às 17h,
duas chamadas sem comparecimento, máquina de estados de 7 estados, painel com as 5 últimas senhas e áudio
com "Última chamada" na segunda chamada. Detalhes e diagramas em [`docs/`](docs/).

## Pré-requisitos

- Python 3.12 ou superior
- Node.js 22 LTS (com npm)
- MySQL 8 (opcional; sem ele o projeto usa SQLite)

## Instalação e execução

Use dois terminais: um para o back end e outro para o front end.

### Back end

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
flask --app wsgi db upgrade -d database/migrations
flask --app wsgi seed
flask --app wsgi run
```

A API fica em http://127.0.0.1:5000 e a documentação Swagger em http://127.0.0.1:5000/api/docs.

### Front end

```bash
cd frontend
npm install
npm run dev
```

O front end abre em http://localhost:5173 e encaminha as chamadas `/api` para a porta 5000.

### Nas próximas execuções

Back end: `cd backend && source .venv/bin/activate && flask --app wsgi run`.
Front end: `cd frontend && npm run dev`.

## Configuração

A configuração fica no arquivo `backend/.env` (copie de `backend/.env.example`). **O `.env` nunca é versionado.**

| Variável | Para que serve |
|---|---|
| `DATABASE_URL` | Banco de dados. SQLite por padrão; para MySQL use `mysql+pymysql://usuario:senha@127.0.0.1:3306/lab_atendimento?charset=utf8mb4` |
| `JWT_SECRET_KEY` | Segredo dos tokens (obrigatório em produção) |
| `IGNORAR_EXPEDIENTE` | `true` permite emitir e chamar senhas fora das 07h às 17h (apenas para demonstração) |
| `CORS_ORIGINS` | Origens autorizadas a consumir a API |
| `SEED_PASSWORD` | Senha dos usuários de teste criados pelo `seed` |

### Usando MySQL

```sql
CREATE DATABASE lab_atendimento CHARACTER SET utf8mb4;
CREATE USER 'lab_user'@'127.0.0.1' IDENTIFIED BY 'troque_esta_senha';
GRANT ALL PRIVILEGES ON lab_atendimento.* TO 'lab_user'@'127.0.0.1';
```

Depois ajuste o `DATABASE_URL` no `.env` e rode novamente `db upgrade` e `seed`.

### Usando Docker Compose

```bash
cd backend
cp .env.example .env               
docker compose up --build
```

## Usuários de teste

Criados pelo comando `flask --app wsgi seed`. Senha de todos: `Lab@2026!`.

| Perfil | Usuário |
|---|---|
| Gestor | `gestor1` |
| Atendentes | `atendente1` a `atendente5` |

## Como usar

- `/totem`: o cliente retira a senha (SP, SG ou SE), sem login.
- `/painel`: exibe as 5 últimas senhas chamadas, com áudio (clique em "Ativar áudio").
- `/atendente`: o atendente escolhe o guichê, chama, inicia e encerra o atendimento.
- `/gestor`: relatórios diários e mensais, auditoria, indicadores de desempenho e cadastros.

## Testes

```bash
cd backend && source .venv/bin/activate && python -m pytest
cd frontend && npm test
```

## Documentação

A pasta [`docs/`](docs/) reúne os artefatos do projeto: requisitos (`requirements/`), modelo entidade-relacionamento (`mer/`),
diagramas UML (`models/uml/`), mockups (`mockups/`) e identidade visual (`branding/`).
Há ainda documentos sobre LGPD, recuperação de desastres, concorrência e acessibilidade.

## Membros

| Nome              | Matrícula | Papel         |
|-------------------|-----------|---------------|
| Alex Galdino      | 01813252  | Scrum Master  |
| Davi Mutran       | 01809878  | Desenvolvedor |
| Willams Matheus   | 01817019  | Testador      |
| Alan Vinicius     | 01866110  | Documentador  |
| João Lucas        | 01808112  | Testador      |
| Guilherme Barbosa | 01828660  | Desenvolvedor |

## Branches

| Branch | Uso |
|---|---|
| `main` | Versão estável. Recebe o código por merge da `dev`. |
| `dev` | Desenvolvimento. Todos os commits entram primeiro aqui. |

Fluxo: o código é enviado para `dev` e, depois de validado, integrado à `main` por merge.
Os commits seguem o padrão `feat:`, `fix:`, `docs:` e `chore:`, em mensagens pequenas e objetivas.

## Uso de IA generativa

O projeto foi desenvolvido com apoio do Claude (Anthropic) como ferramenta de auxílio. O grupo revisou o código
e deve ser capaz de explicá-lo.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
