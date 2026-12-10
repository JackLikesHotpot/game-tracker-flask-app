import psycopg
import os
from psycopg.rows import dict_row
from flask import abort, session, has_request_context

def generate_db_conn(user_id=None, is_admin=None):
    """
    Helper function to create a connection to the database and returns rows as a dictionary.
    Gets the user_id and is_admin parameters from the current Flask session, and sets them into Postgres' memory.
    """
    conn = psycopg.connect(os.environ.get('DATABASE_URL'), row_factory=dict_row)

    if user_id is None and is_admin is None and has_request_context():
        user_id = session.get("id")
        is_admin = session.get("is_admin")

    conn.execute(
        "SELECT set_config('app.current_user_id', %s, false), "
        "set_config('app.is_admin', %s, false)",
        ("" if user_id is None else str(user_id), "true" if is_admin else "false"),
    )
    conn.commit() 
    return conn

def validate_year(value):
    """
    Helper function to check if the 'release_year' field in a request is valid, and returns errors if not.
    """
    try:
        year = int(value)
    except Exception:
        abort(400, description=f"Field 'release_year' must be a whole number.")

    return year