from flask import g, session, has_request_context
from sqlalchemy import event, text
from sqlalchemy.orm import Session

def load_identity():
    user_id = session.get('id')
    if user_id is not None:
        g.user_id = str(user_id)
        g.is_admin = 'true' if session.get('is_admin') else 'false'

def send_identity(conn):
    if g.get("user_id") is None:
        return
    conn.execute(
        text("SELECT set_config('app.current_user_id', :uid, true), "
                    "set_config('app.is_admin', :adm, true)"),
             {"uid": g.user_id, "adm": g.is_admin},
    )

@event.listens_for(Session, 'after_begin')
def on_transaction_start(session_, transaction, connection):
    if has_request_context():
        send_identity(connection)

def init_rls(app):
    app.before_request(load_identity)