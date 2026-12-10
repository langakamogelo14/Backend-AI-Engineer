FastAPI Task Manager API (Phase 3)

A RESTful CRUD API built with FastAPI and PostgreSQL, containerized using Docker and Docker Compose.

Technology Stack

Python

FastAPI

PostgreSQL

Psycopg

Docker

Docker Compose

Project Overview

This phase replaces the SQLite database from Phase 2 with PostgreSQL. Both the API and database run in separate Docker containers.

Docker volumes are used to ensure that database records persist after container restarts.

Getting Started

1. Configure environment variables

Create a .env file using .env.example as a template.

2. Build and start the containers

docker compose up --build

3. Access the API

API: http://localhost:8000

Swagger UI: http://localhost:8000/docs

API Endpoints

Method

Endpoint

Description

GET

/

Server status

GET

/tasks

Retrieve all tasks

GET

/tasks/{id}

Retrieve a specific task

POST

/tasks

Create a task

PUT

/tasks/{id}

Update a task

DELETE

/tasks/{id}

Delete a task

Database Persistence

To test database persistence, create a task and restart the stack:

docker compose down
docker compose up

Verify that the previously created task still exists.

Stop the Application

docker compose down

Security

Database credentials are stored in a .env file, which is excluded from Git using .gitignore.