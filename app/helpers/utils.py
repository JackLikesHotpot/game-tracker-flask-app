import psycopg
import os
from psycopg.rows import dict_row
from flask import abort

def generate_db_conn():
    """
    Helper function to create a connection to the database and returns rows as a dictionary.
    Function usable by other files.
    """
    return psycopg.connect(os.environ.get('DATABASE_URL'), row_factory=dict_row)

def validate_year(value):
    """
    Helper function to check if the 'release_year' field in a request is valid, and returns errors if not.
    """
    try:
        year = int(value)
    except Exception:
        abort(400, description=f"Field 'release_year' must be a whole number.")

    return year