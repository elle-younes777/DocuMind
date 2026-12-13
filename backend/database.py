
import sqlite3
import json
from pathlib import Path
from contextlib import closing

DB_PATH = Path(__file__).resolve().parent / "documind.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    total_pages INTEGER NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS pages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    page_number INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    FOREIGN KEY (document_id)
                        REFERENCES documents(id)
                        ON DELETE CASCADE,
                    UNIQUE(document_id, page_number)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources TEXT DEFAULT '[]',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (document_id)
                        REFERENCES documents(id)
                        ON DELETE CASCADE
                )
            """)


def save_document(filename, pages):
    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO documents (filename, total_pages)
                VALUES (?, ?)
                """,
                (filename, len(pages))
            )

            document_id = cursor.lastrowid

            connection.executemany(
                """
                INSERT INTO pages
                (document_id, page_number, text)
                VALUES (?, ?, ?)
                """,
                [
                    (document_id, page["page"], page["text"])
                    for page in pages
                ]
            )

    return document_id


def get_documents():
    with closing(get_connection()) as connection:
        rows = connection.execute("""
            SELECT * FROM documents
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_document_pages(document_id):
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT page_number AS page, text
            FROM pages
            WHERE document_id = ?
            ORDER BY page_number
            """,
            (document_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def delete_document(document_id):
    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE id = ?",
                (document_id,)
            )

            return cursor.rowcount > 0


def save_conversation(document_id, question, answer, sources):
    with closing(get_connection()) as connection:
        with connection:
            connection.executemany(
                """
                INSERT INTO messages
                (document_id, role, content, sources)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (document_id, "user", question, "[]"),
                    (
                        document_id,
                        "assistant",
                        answer,
                        json.dumps(sources)
                    )
                ]
            )


def get_messages(document_id):
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT * FROM messages
            WHERE document_id = ?
            ORDER BY id ASC
            """,
            (document_id,)
        ).fetchall()

        messages = []

        for row in rows:
            message = dict(row)
            message["sources"] = json.loads(message["sources"])
            messages.append(message)

        return messages


def clear_messages(document_id):
    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                "DELETE FROM messages WHERE document_id = ?",
                (document_id,)
            )


if __name__ == "__main__":
    init_database()
    print("DocuMind database initialized successfully!")
