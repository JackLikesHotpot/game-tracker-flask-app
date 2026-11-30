import psycopg
import os
from psycopg.rows import dict_row
from flask import session, has_request_context

def generate_db_conn(admin=None):
    """
    Helper function to create a connection to the database and returns rows as a dictionary.
    Function usable by other files.
    """
    conn = psycopg.connect(os.environ.get('DATABASE_URL'), row_factory=dict_row)
    if has_request_context():
        user_id = session.get('id')
        if admin is None:
            admin = session.get('is_admin', False)

    conn.execute(
        """
        SELECT set_config('app.current_user_id', %s, false),
        set_config('app.is_admin', %s, false)
        """,
        (str(user_id) if user_id else '', 
        'true' if admin else 'false'),
    )

    conn.commit()
    return conn