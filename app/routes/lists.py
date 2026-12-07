from flask import Blueprint, request, jsonify, url_for
from ..helpers.utils import generate_db_conn

listsBp = Blueprint('lists', __name__, url_prefix='/lists')

@listsBp.route('/<int:profile_id>', methods=['GET'])
def get_user_list(profile_id):
    """Returns the user's saved games."""
    
    conn = generate_db_conn()
    
    profile = conn.execute("SELECT user_id FROM user_profiles WHERE profile_id = %s", (profile_id,)).fetchone()
    
    if profile is None:
        conn.close()
        return jsonify({"error": f"Profile: {profile_id} not found"}), 404

    else:
        games = conn.execute(
            """
            SELECT user_games.game_id, games.title, user_games.rating, user_games.review
            FROM user_games
            JOIN games ON games.game_id = user_games.game_id
            WHERE user_games.user_id = %s
            ORDER BY games.title, games.game_id
            """,
            (profile['user_id'],)).fetchall()
        conn.close()
        for game in games:
            game['link'] = {"href": url_for('games.get_game_by_id', game_id = game['game_id']), 'method': "GET",}
        return jsonify({"games": games}), 200

    

