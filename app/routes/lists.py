from flask import Blueprint, request, jsonify, url_for, session
from ..helpers.utils import generate_db_conn

listsBp = Blueprint('lists', __name__, url_prefix='/lists')

@listsBp.route('/<int:profile_id>', methods = ['GET'])
def get_user_list(profile_id):
    
    """
    Returns the user's saved games
    """
    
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



@listsBp.route('/<int:profile_id>', methods = ['POST'])
def add_game_to_list(profile_id):
    
    """
    Adds a game to the user's list
    """

    data = request.get_json(silent=True)
    if data is None or 'game_id' not in data:
        return jsonify({"error": "Request requires game_id"}), 400

    user_id = session.get('id')
    if not session.get('loggedin') or user_id is None:
        return jsonify({"error": 'Please Log in to add a game'}), 401

    game_id = data['game_id']
    if type(game_id) is not int:
        return jsonify({'error': 'game_id must be a number'}), 400

    
    conn = generate_db_conn()



    profile = conn.execute("SELECT user_id FROM user_profiles WHERE profile_id = %s", (profile_id,)).fetchone()
    if profile is None:
        conn.close()
        return jsonify({"error": f"Profile: {profile_id} not found"}), 404

    if profile['user_id'] != user_id:
        conn.close()
        return jsonify({"error": "You can only edit your own list"}), 403



    game = conn.execute("SELECT game_id FROM games WHERE game_id = %s", (game_id,)).fetchone()
    if game is None:
        conn.close()
        return jsonify({"error": f"Game: {game_id} not found"}), 404
    
    
    
    duplicate = conn.execute("SELECT id FROM user_games WHERE user_id = %s AND game_id = %s", (user_id, game_id)).fetchone()
    if duplicate:
        conn.close()
        return jsonify ({'error': 'This game is already on your list'}), 409


    
    conn.execute("INSERT INTO user_games (user_id, game_id) VALUES (%s, %s)", (user_id, game_id))
    conn.commit()
    conn.close()
    return jsonify({"success" : f"Game: {game_id} has been added to your list!",
                    "list": {"href": url_for("lists.get_user_list", profile_id = profile_id), "method": "GET"}}), 201



@listsBp.route('/<int:profile_id>/<int:game_id>', methods = ['PUT'])
def update_game_in_list(profile_id, game_id):
    """
    Update game on user's list
    """

    data = request.get_json(silent=True)
    if data is None or ('rating' not in data and 'review' not in data):
        return jsonify({"error": "Rating/Review is required"}), 400

    if 'rating' in data:
        rating = data['rating']
        if type(rating) is not int:
            return jsonify({"error": "Rating must be a number between 1 and 10"}), 400
        if rating < 1 or rating > 10:
            return jsonify({"error": "Rating must be a number between 1 and 10"}), 400

    if 'review' in data:
        review = data['review']
        if type(review) is not str:
            return jsonify({"error": "Review must be written in text"}), 400

    user_id = session.get('id')
    if not session.get('loggedin') or user_id is None:
        return jsonify({"error": 'Please Log in to add a game'}), 401

    conn = generate_db_conn()



    profile = conn.execute("SELECT user_id FROM user_profiles WHERE profile_id = %s", (profile_id,)).fetchone()
    if profile is None:
        conn.close()
        return jsonify({"error": f"Profile: {profile_id} not found"}), 404

    if profile['user_id'] != user_id:
        conn.close()
        return jsonify({"error": "You can only edit your own list"}), 403



    input = conn.execute(
        """
        SELECT rating, review
        FROM user_games
        WHERE user_id = %s AND game_id = %s
        """, 
        (user_id, game_id)).fetchone()
    
    if input is None:
        conn.close()
        return jsonify({"error": f"Game: {game_id} not found"}), 404

    if 'rating' in data:
        input['rating'] = data['rating']

    if 'review' in data:
        input['review'] = data['review']




    conn.execute("UPDATE user_games SET rating = %s, review = %s WHERE user_id = %s AND game_id = %s", (input["rating"], input["review"], user_id, game_id))
    conn.commit()
    conn.close()
    return jsonify({"success": f"Game: {game_id} has been updated!",
                    "rating": input['rating'],
                    "review": input['review'],
                    "list": {"href": url_for("lists.get_user_list", profile_id = profile_id), "method": "GET"}}), 200



@listsBp.route('/<int:profile_id>/<int:game_id>', methods = ['DELETE'])
def delete_from_list(profile_id, game_id):
    """
    Delete game from user's list
    """

    user_id = session.get('id')
    if not session.get('loggedin') or user_id is None:
        return jsonify({"error": 'Please Log in to add a game'}), 401

    conn = generate_db_conn()



    profile = conn.execute("SELECT user_id FROM user_profiles WHERE profile_id = %s", (profile_id,)).fetchone()
    if profile is None:
        conn.close()
        return jsonify({"error": f"Profile: {profile_id} not found"}), 404

    if profile['user_id'] != user_id:
        conn.close()
        return jsonify({"error": "You can only edit your own list"}), 403

    delete = conn.execute("DELETE FROM user_games WHERE user_id = %s AND game_id = %s RETURNING game_id", (user_id, game_id)).fetchone()
    if delete is None:
        conn.close()
        return jsonify({"error": f"Game: {game_id} not found on your list"}), 404



    conn.commit()
    conn.close()
    return jsonify({"success": f"Game: {game_id} has been removed from your list!",
                    "list": {"href": url_for("lists.get_user_list", profile_id = profile_id), "method": "GET"}}), 200