# FastAPI Task Manager API (Assignment 4)

A RESTful task management API built with FastAPI, PostgreSQL and Docker. Assignment 4 introduces JWT authentication using Supabase Auth.

## Tech Stack

Python, FastAPI, PostgreSQL, Psycopg, Supabase Auth and Docker Compose.

## Getting Started

Create a `.env` file using `.env.example`. Set your database credentials, `SUPABASE_URL` and `SUPABASE_KEY` (publishable or anon key). Ensure the API service in `compose.yaml` passes all three variables (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`) in a single `environment` section.

### With Docker

```bash
docker compose up --build
```

### Without Docker (Windows)

Start local PostgreSQL, create the `tasks` database and set `DATABASE_URL` in `.env` to use `localhost` and your local credentials.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger UI: http://localhost:8000/docs

## API Endpoints

| Method | Endpoint | Authentication |
|---|---|---|
| GET | `/` | No |
| GET, POST | `/tasks` | No |
| GET, PUT, DELETE | `/tasks/{id}` | No |
| GET | `/public/info` | No |
| GET | `/protected/profile` | Yes |
| GET | `/protected/dashboard` | Yes |

## Authentication

`auth.py` verifies bearer tokens using Supabase. Protected routes return `401` for missing or invalid tokens and `200` for valid tokens. Test in Swagger UI using **Authorize** and a valid Supabase user access token.

Signup, login and logout endpoints are still to be implemented.

## Stop the Application

Run `docker compose down` or press `Ctrl+C` for local execution. Docker volumes preserve task data between restarts.

## Security

Never commit `.env` or user tokens. Task endpoints are currently public; user-specific authorization is not yet implemented.
