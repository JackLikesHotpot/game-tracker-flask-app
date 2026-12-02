from flask import g, session, has_request_context
from sqlalchemy import event, text
from sqlalchemy.orm import Session

"""
Python functions require to make RLS compatability with the PostgreSQL database work.
"""

def load_identity():
    """
    Function to load the user's ID and is_admin status from 
    the Flask session into memory for use in database transactions.
    """
    user_id = session.get('id')
    if user_id is not None:
        g.user_id = str(user_id)
        g.is_admin = 'true' if session.get('is_admin') else 'false'

def send_identity(conn):
    """
    Function that sends the user's ID and is_admin status 
    to Postgres at the start of every transaction.
    Skipped for anonymous requests (like for unit tests).
    """
    if conn.dialect.name != 'postgresql' or g.get("user_id") is None:
        return
    conn.execute(
        text("SELECT set_config('app.current_user_id', :uid, true), "
                    "set_config('app.is_admin', :adm, true)"),
             {"uid": g.user_id, "adm": g.is_admin},
    )

@event.listens_for(Session, 'after_begin')
def on_transaction_start(session_, transaction, connection):
    """
    Event listener that runs on every transaction start to send the user's identity to the database.
    Checks if the transaction is part of a Flask request, and if so, calls the send function.
    """
    if has_request_context():
        send_identity(connection)

def init_rls(app):
    """
    Initialisation function for the transaction listener for the Flask application.
    """
    app.before_request(load_identity)