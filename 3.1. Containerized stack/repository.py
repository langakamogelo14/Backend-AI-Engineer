import os
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()


# Connect to PostgreSQL using the environment variable
def connect_db():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


# Create the database table and insert default tasks if empty
def init_db():
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id SERIAL PRIMARY KEY,
                    title TEXT,
                    done BOOLEAN
                )
            """)

            cursor.execute("SELECT COUNT(*) AS count FROM tasks")
            count = cursor.fetchone()["count"]

            if count == 0:
                cursor.execute("INSERT INTO tasks (title, done) VALUES (%s, %s)", ("Task 1", False))
                cursor.execute("INSERT INTO tasks (title, done) VALUES (%s, %s)", ("Task 2", False))
                cursor.execute("INSERT INTO tasks (title, done) VALUES (%s, %s)", ("Task 3", True))


# Fetch all tasks
def get_tasks():
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, title, done FROM tasks ORDER BY id")
            return cursor.fetchall()


# Fetch a specific task
def read_task(id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, title, done FROM tasks WHERE id = %s", (id,))
            return cursor.fetchone()


# Create a task and return the newly inserted row
def create_task(title, done):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO tasks (title, done) VALUES (%s, %s) RETURNING id, title, done",
                (title, done)
            )
            return cursor.fetchone()


# Update a task and return the updated row
def update_task(id, title, done):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE tasks SET title = %s, done = %s WHERE id = %s RETURNING id, title, done",
                (title, done, id)
            )
            return cursor.fetchone()


# Delete a task and check if a row was deleted
def delete_task(id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM tasks WHERE id = %s", (id,))
            return cursor.rowcount > 0
