# Mentora Agent: Backend API

A FastAPI backend for a small SSC/HSC coaching center in Bangladesh. It manages students and monthly fee payments, searches the center's policy handbook, and runs a Gemini-powered assistant that answers questions by calling tools against the live database. The same tools are also available to MCP clients.

- **Students and fees:** student records, monthly payments, paid and due status for any month.
- **Self-service:** students enrol themselves, view their payment history and record practice payments.
- **Knowledge base:** the policy handbook is split into sections, embedded with pgvector, and searched by keyword, by meaning, or both (hybrid).
- **Assistant:** tool-calling chat in English, Bangla or Banglish. Admins can query any student. Students can only see their own fees and the public policies.
- **Auth:** JWT bearer tokens with `admin` and `student` roles.

A React frontend lives in [`frontend/`](frontend/); see [Frontend](#frontend).

## Contents

- [Tech stack](#tech-stack)
- [Project layout](#project-layout)
- [Quick start with Docker](#quick-start-with-docker)
- [Running without Docker](#running-without-docker)
- [Configuration](#configuration)
- [Database and migrations](#database-and-migrations)
- [Scripts](#scripts)
- [Authentication and roles](#authentication-and-roles)
- [API reference](#api-reference)
- [The assistant](#the-assistant)
- [Knowledge base](#knowledge-base)
- [MCP server](#mcp-server)
- [Frontend](#frontend)
- [Known limitations](#known-limitations)

## Tech stack

| Area | Choice |
|---|---|
| Language | Python 3.12+ |
| Web framework | FastAPI, Uvicorn |
| Database | PostgreSQL 17 with the `pgvector` extension |
| ORM and migrations | SQLAlchemy 2 (async, `asyncpg`), Alembic |
| LLM | Google Gemini via `google-genai` (default model `gemini-3.5-flash-lite`) |
| Embeddings | Gemini `gemini-embedding-001`, 768 dimensions |
| Auth | PyJWT (HS256), `pwdlib` with Argon2 password hashing |
| Agent protocol | MCP Python SDK 2.x |
| Package manager | [uv](https://docs.astral.sh/uv/) |

## Project layout

Each feature is a module with the same layers: `controllers` (routes), `services` (business rules), `repository` (SQL), `models` (tables), `schemas` (request and response shapes) and `dependencies` (FastAPI wiring).

```text
app/
├── main.py                  # app, CORS, /health, MCP lifespan
├── api/v1/router.py         # mounts every module under /api/v1
├── core/
│   ├── config.py            # Settings, read from .env
│   ├── security.py          # password hashing, JWT create/decode
│   └── exceptions/          # AppError types -> HTTP status codes
├── db/                      # engine, session, Base, model registry
├── integrations/
│   ├── llm/                 # LLMProvider protocol + Gemini tool-calling loop
│   └── embeddings/          # Gemini embedding client
└── modules/
    ├── users/               # register, login, current user, roles
    ├── students/            # student records + the student's own /me routes
    ├── payments/            # fee payments (admin)
    ├── knowledge/           # handbook chunks, ingest, search
    ├── chats/               # assistant: prompts, tools, chat service
    └── mcp/                 # MCP server (HTTP and stdio)
alembic/                     # migrations
scripts/
├── data/policies.md         # the center's policy handbook (knowledge source)
├── data/seed.py             # demo students and payments
├── ingest.py                # embed the handbook into knowledge_chunks
├── make_admin.py            # promote a user to admin
├── mcp_check.py             # smoke-test the MCP server
└── init-db.sql              # enables the vector extension on first boot
frontend/                    # React web app
```

## Quick start with Docker

You need Docker Desktop and a Gemini API key.

1. **Create `.env`** from the example and fill it in:

   ```bash
   cp .env.example .env
   ```

   Minimum values:

   ```env
   DB_USER=postgres
   DB_PASSWORD=change-me
   DB_NAME=mentora_agent
   DB_SCHEMA=mentora_agent
   GEMINI_API_KEY=your-gemini-key
   JWT_SECRET=at-least-32-random-characters-go-here
   ```

   Generate a JWT secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

2. **Start the stack:**

   ```bash
   docker compose up -d --build
   ```

   | Service | Container | Host port |
   |---|---|---|
   | API (reloads on code changes) | `mentora-agent-api` | 8000 |
   | PostgreSQL + pgvector | `mentora-agent-db` | 5433 |
   | Text-embeddings server (not used yet) | `mentora-agent-embedder` | 8090 |

3. **Create the tables, then load demo data and the handbook:**

   ```bash
   docker compose exec mentora-agent alembic upgrade head
   docker compose exec mentora-agent python -m scripts.data.seed
   docker compose exec mentora-agent python -m scripts.ingest
   ```

4. **Create an admin.** Register through the API (or the frontend), then promote the account:

   ```bash
   curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email": "admin@example.com", "password": "a-strong-password"}'

   docker compose exec mentora-agent python -m scripts.make_admin admin@example.com
   ```

5. **Open** http://127.0.0.1:8000/docs and use **Authorize** to sign in. Check health at http://127.0.0.1:8000/health and http://127.0.0.1:8000/health/db.

## Running without Docker

Run PostgreSQL with pgvector yourself, or start only the database container with `docker compose up -d db`. Then:

```bash
uv sync                                   # create .venv and install dependencies
```

Point `.env` at the database. The compose database is published on port 5433:

```env
DB_HOST=127.0.0.1
DB_PORT=5433
```

```bash
uv run alembic upgrade head
uv run python -m scripts.data.seed        # optional demo data
uv run python -m scripts.ingest           # embed the handbook
uv run uvicorn app.main:app --reload
```

## Configuration

Settings are read from environment variables or `.env`, through [`app/core/config.py`](app/core/config.py).

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `Mentora Agent` | Shown in the API docs and `/health` |
| `DEBUG` | `false` | Logs every SQL statement when `true` |
| `DB_HOST` | `db` | Database host (`db` inside Compose) |
| `DB_PORT` | `5433` | Database port (Compose sets `5432` for the API container) |
| `DB_USER` | `postgres` | Database user. Compose also uses it to create the database |
| `DB_PASSWORD` | `secret` | Database password |
| `DB_NAME` | `mentora_agent` | Database name |
| `DB_SCHEMA` | `mentora_agent` | Schema searched first; see [Database and migrations](#database-and-migrations) |
| `GEMINI_API_KEY` | *(empty)* | **Required** for chat and embeddings |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Chat model |
| `JWT_SECRET` | *(none)* | **Required**, at least 32 characters. The app won't start without it |
| `JWT_ALGORITHM` | `HS256` | Token signing algorithm |
| `ACCESS_TOKEN_MINUTES` | `30` | Token lifetime |
| `EMBEDDINGS_URL` | `http://127.0.0.1:8090` | Reserved for the local embeddings server; not read by the code yet |

CORS allows the frontend dev origins `localhost:5173` and `localhost:3000`. Edit the `origins` list in [`app/main.py`](app/main.py) for other origins.

## Database and migrations

Tables:

| Table | Purpose |
|---|---|
| `users` | Accounts: email, Argon2 password hash, role, `is_active` |
| `students` | Roll (unique), name, class (`SSC`/`HSC`), guardian phone, monthly fee, optional `user_id` link to a login |
| `fee_payments` | One row per payment: `student_id`, `month` (`YYYY-MM`), `amount`. Deleting a student deletes their payments |
| `knowledge_chunks` | Handbook sections with a 768-dimension embedding |

Amounts are `NUMERIC(10,2)` and are returned as strings in JSON. A month's **due** is `monthly_fee` minus the sum of that month's payments.

The connection's `search_path` is `DB_SCHEMA, public`. Nothing in the project creates that schema, so tables go to `public` unless you create the schema before the first migration:

```sql
CREATE SCHEMA IF NOT EXISTS mentora_agent;
```

Common Alembic commands:

```bash
uv run alembic upgrade head                            # apply all migrations
uv run alembic revision --autogenerate -m "message"    # after changing a model
uv run alembic downgrade -1                            # undo the last migration
```

Register new models in [`app/db/all_models.py`](app/db/all_models.py) so autogenerate can see them.

## Scripts

Run them from the project root as modules, with `uv run python -m ...` locally or `docker compose exec mentora-agent python -m ...` in Docker.

| Command | What it does |
|---|---|
| `scripts.data.seed` | Adds 15 demo students (rolls 101–115) with payments for the current month. Skips if any student exists |
| `scripts.ingest` | Splits `scripts/data/policies.md` on `##` headings, embeds each section and **replaces** all knowledge chunks |
| `scripts.make_admin <email>` | Promotes a registered user to admin |
| `scripts.mcp_check [url]` | Connects to the MCP server, lists tools and calls `list_due_students`. Defaults to `http://127.0.0.1:8000/mcp` |

## Authentication and roles

1. `POST /api/v1/auth/register` with `{"email", "password"}`. The password needs at least 8 characters. New accounts are students.
2. `POST /api/v1/auth/login` as form data (`username` = email, `password`). Returns `{"access_token", "token_type": "bearer"}`.
3. Send `Authorization: Bearer <access_token>` on every protected request.

The user is loaded fresh on each request, so a disabled or deleted account stops working at once. Errors come back as `{"detail": "..."}`:

| Status | Meaning |
|---|---|
| 401 | Missing, invalid or expired token, or wrong email or password |
| 403 | Logged in, but the route is admin-only |
| 404 | Resource not found |
| 409 | Conflict, such as a duplicate email or roll, or a payment above the amount due |
| 422 | Request validation failed |
| 503 | Gemini is unavailable |

A student account is linked to a student record in one of two ways: the student enrols themselves (`POST /students/me`), or an admin links an existing record (`PUT /students/{id}/account`).

## API reference

All paths below are under `/api/v1`. The full interactive reference is at `/docs`.

### Auth

| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Create a student account |
| POST | `/auth/login` | Public | Get an access token (form data) |
| GET | `/auth/me` | Logged in | The current user |

### Students: the logged-in student

| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/students/me` | Student | Enrol: `{name, class_level, guardian_phone}`. The roll is assigned automatically; the fee is SSC 1500 or HSC 2000 |
| GET | `/students/me` | Logged in | My student record |
| GET | `/students/me/payments` | Logged in | My payment history, newest first (`limit`, `offset`) |
| POST | `/students/me/payments` | Logged in | Pay my fee: `{month, amount}`. Rejected if more than the amount due. Practice only: no money moves |

### Students: admin

| Method | Path | Description |
|---|---|---|
| POST | `/students` | Create a student |
| GET | `/students` | List students. Filters: `name`, `class_level`, `fee_status` (`paid`/`due`), `month` (default: current), `limit`, `offset` |
| GET | `/students/{id}` | Get one student |
| PATCH | `/students/{id}` | Update any field; the roll must stay unique |
| DELETE | `/students/{id}` | Delete a student and their payments |
| PUT | `/students/{id}/account?email=` | Link a registered account to this student |

### Payments: admin

| Method | Path | Description |
|---|---|---|
| POST | `/payments` | Record a payment: `{student_id, month, amount}` |
| GET | `/payments` | List payments. Filters: `student_id`, `month`, `limit`, `offset` |
| GET | `/payments/{id}` | Get one payment |
| PATCH | `/payments/{id}` | Change month or amount |
| DELETE | `/payments/{id}` | Delete a payment |

### Knowledge base

| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/knowledge/search?q=` | Logged in | Search the handbook. `mode`: `keyword`, `semantic` or `hybrid` (default); `limit` 1–10 |
| POST | `/knowledge/ingest` | Admin | Re-embed the whole handbook (same as `scripts.ingest`) |
| GET | `/knowledge` | Admin | List chunks, paginated |
| POST | `/knowledge` | Admin | Add a chunk (it is embedded on save) |
| GET, PUT, DELETE | `/knowledge/{id}` | Admin | Read, update (re-embeds) or delete a chunk |

### Chat

| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/chat` | Logged in | The assistant. Body: `{content, history}`. Returns `{reply, tool_calls}` |
| GET | `/chat/basic` | Admin | Demo: a plain LLM call |
| POST | `/chat/user`, `/chat/system`, `/chat/turns` | Admin | Demos: no system prompt, with a system prompt, with history |

### Health (no `/api/v1` prefix)

| Method | Path | Description |
|---|---|---|
| GET | `/health` | App is up |
| GET | `/health/db` | Database version and whether `pgvector` is installed |

## The assistant

`POST /api/v1/chat` sends the conversation to Gemini along with a set of tools. When Gemini asks for a tool, the server runs it against the database and sends the result back. This repeats for up to 5 rounds until Gemini answers in text. The response lists every tool call it made, for example `get_my_fee_status(month='2026-12')`.

```json
// request
{ "content": "Is my fee paid this month?", "history": [] }

// response
{
  "reply": "Your December 2026 fee is BDT 2,000. You have paid BDT 1,000, so BDT 1,000 is due.",
  "tool_calls": ["get_my_fee_status(month='2026-12')"]
}
```

`history` holds earlier turns as `{role: "user" | "assistant", content}`, at most 20 of them. `content` can be up to 2000 characters.

Which tools the model gets depends on who is asking:

| Tool | Admin | Student | What it does |
|---|:-:|:-:|---|
| `find_student` | ✓ | | Search students by name and return their rolls |
| `get_fee_status` | ✓ | | Fee, paid and due for any roll and month |
| `list_due_students` | ✓ | | Everyone with a due for a month |
| `get_my_fee_status` | | ✓ | Fee, paid and due for the caller's own record. It takes only a month |
| `search_center_info` | ✓ | ✓ | Hybrid search over the policy handbook |

`get_my_fee_status` has no roll argument. The server resolves the student from the login token, so the model cannot be talked into showing another student's data. A tool call outside the caller's allowed set is refused by the server even if the model requests it.

Prompts are in [`app/modules/chats/prompts.py`](app/modules/chats/prompts.py) and tools in [`app/modules/chats/tools.py`](app/modules/chats/tools.py). The LLM sits behind the `LLMProvider` protocol in [`app/integrations/llm/base.py`](app/integrations/llm/base.py), so another provider can be swapped in.

## Knowledge base

- **Source:** [`scripts/data/policies.md`](scripts/data/policies.md). Every `##` heading becomes one chunk.
- **Ingest:** run `scripts.ingest` or `POST /knowledge/ingest`. Both replace every chunk, so they're safe to re-run after editing the handbook.
- **Search modes:**
  - `keyword`: PostgreSQL full-text search (`websearch_to_tsquery`, English).
  - `semantic`: cosine distance between the question's embedding and each chunk's.
  - `hybrid`: runs both and merges the rankings with Reciprocal Rank Fusion (k = 60). This is what the assistant uses.

Search logs its top results for each mode at INFO level, which helps when tuning.

## MCP server

[`app/modules/mcp/server.py`](app/modules/mcp/server.py) exposes the center's data to MCP clients such as Claude Desktop:

- **Tools:** the four admin tools above.
- **Resources:** `center://students/{roll}`, one student as JSON.
- **Prompt:** `fee_reminder_sms`, which drafts a Bangla fee-reminder SMS for a guardian from a roll and a month.

Run it over stdio from the project root:

```bash
uv run python -m app.modules.mcp.stdio
```

An HTTP transport (`/mcp`) is also built. Its route is commented out in [`app/main.py`](app/main.py) because the MCP server has **no authentication** and returns every student's data. Add auth before mounting it.

## Frontend

The React + TypeScript app in [`frontend/`](frontend/) has the homepage, sign-in, the student and admin dashboards and the chat. With the API running:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to port 8000
```

## Known limitations

- **No automated tests yet.**
- **Payments are practice records.** No payment gateway is connected.
- **Self-enrolment fees are hard-coded:** SSC 1500 and HSC 2000, in `FEES` in [`app/modules/students/controllers.py`](app/modules/students/controllers.py).
- **Roll numbers on self-enrolment** are `max(roll) + 1`. Two enrolments at the same instant can collide; the unique constraint rejects the second.
- **The production image leaves out `scripts/`,** so `/knowledge/ingest` needs `scripts/data/policies.md` to be mounted, as Compose does, or copied into the image.
- **The `embedder` container is not used yet.** Embeddings come from the Gemini API.
- **`scripts.mcp_check stdio`** launches `app.mcp.stdio`, which should be `app.modules.mcp.stdio`. The HTTP mode is unaffected.
- **Migration `81fde9eef770`** replaces the `hashed_password` column with `password`. Running it on a database with existing users fails or loses their passwords, and its `downgrade` does not work because its constraint names are `None`.
