# School Management API

A modular FastAPI backend for managing students and fee payments, with a searchable knowledge base and an LLM-powered chat assistant.

## Features

- **Authentication and roles:** OAuth2 bearer tokens with admin-only routes
- **Students:** create, update, delete and filter by name, class level and monthly fee status
- **Fee payments:** record and track payments by student and month
- **Knowledge base:** manage and ingest content, with search including a hybrid mode
- **Chat assistant:** conversational endpoint backed by an LLM

## Tech Stack

- Python and FastAPI
- Pydantic for request and response validation
- Async database access through a repository layer
- Pluggable LLM integration

<!-- TODO: add your Python version, database, ORM and LLM provider -->

## Architecture

Each feature lives in its own module. Requests pass from the router to a service or repository, then to the database.

```text
app/
├── core/            # shared code, including exceptions
├── db/              # database session
├── integrations/
│   └── llm/         # LLM client
└── modules/
    ├── users/       # authentication and roles
    ├── students/
    ├── payments/
    ├── knowledge/
    └── chats/
```

## Getting Started

```bash
git clone <your-repo-url>
cd <your-repo-folder>

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Create a `.env` file before starting the server:

```env
# TODO: replace with the variable names your settings class reads
DATABASE_URL=
SECRET_KEY=
LLM_API_KEY=
```

Interactive API docs are served at `http://127.0.0.1:8000/docs`.

## Authentication

Log in at `POST /api/v1/auth/login`, then send the token with each protected request:

```http
Authorization: Bearer <access_token>
```

In Swagger UI, use the **Authorize** button.

## API Overview

Paths are relative to `/api/v1`.

| Method | Path | Access |
|---|---|---|
| POST | `/auth/login` | Public |
| GET | `/students`, `/students/{id}` | Logged in |
| POST, PATCH, DELETE | `/students`, `/students/{id}` | Admin |
| All | `/payments`, `/payments/{id}` | Admin |
| GET | `/knowledge/search` | Logged in |
| GET, POST, PUT, DELETE | `/knowledge`, `/knowledge/{id}` | Admin |
| POST | `/knowledge/ingest` | Admin |
| POST | `/chat` | Logged in |
| GET | `/chat/basic` | Admin |
| POST | `/chat/user`, `/chat/system`, `/chat/turns` | Admin |

## Roadmap

- [ ] Link student records to user accounts
- [ ] Online fee payment with server-side verification
- [ ] Rate limiting on the chat endpoint
- [ ] Automated tests