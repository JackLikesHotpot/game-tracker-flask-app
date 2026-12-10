from flask import Blueprint, jsonify, url_for
from ..helpers.utils import generate_db_conn

reviewsBp = Blueprint('reviews', __name__)


@reviewsBp.get('/games/catalogue/<int:gameId>/reviews')
def getGameReviews(gameId):
    """Returns all reviews for a game."""
    conn = generate_db_conn()
    try:
        game = conn.execute(
            'SELECT game_id FROM games WHERE game_id = %s', (gameId,)
        ).fetchone()
        if not game:
            return jsonify({"error": f"Game with ID {gameId} not found!"}), 404

        reviews = conn.execute(
            """SELECT up.profile_id, up.username, ug.rating, ug.review
               FROM user_games ug
               JOIN user_profiles up ON up.user_id = ug.user_id
               WHERE ug.game_id = %s AND ug.review IS NOT NULL AND ug.review <> ''
               ORDER BY ug.id""",
            (gameId,),
        ).fetchall()
    except Exception as e:
        return jsonify({"error": f"Database error while fetching reviews: {e}"}), 500
    finally:
        conn.close()

    for review in reviews:
        review['profile'] = {
            "href": url_for('profiles.getProfileById', profileId=review['profile_id']),
            "method": "GET",
        }

    return jsonify({"game_id": gameId, "count": len(reviews), "reviews": reviews}), 200


@reviewsBp.get('/games/catalogue/<int:gameId>/rating')
def getGameRating(gameId):
    """Returns a game's average rating and number of ratings."""
    conn = generate_db_conn()
    try:
        game = conn.execute(
            'SELECT game_id FROM games WHERE game_id = %s', (gameId,)
        ).fetchone()
        if not game:
            return jsonify({"error": f"Game with ID {gameId} not found!"}), 404

        stats = conn.execute(
            """SELECT AVG(rating) AS average_rating, COUNT(rating) AS rating_count
               FROM user_games
               WHERE game_id = %s AND rating IS NOT NULL""",
            (gameId,),
        ).fetchone()
    except Exception as e:
        return jsonify({"error": f"Database error while fetching rating: {e}"}), 500
    finally:
        conn.close()

    average = round(float(stats['average_rating']), 2) if stats['average_rating'] is not None else None
    return jsonify({
        "game_id": gameId,
        "average_rating": average,
        "rating_count": stats['rating_count'],
    }), 200


@reviewsBp.get('/profiles/<int:profileId>/reviews')
def getProfileReviews(profileId):
    """Returns all reviews written by a user."""
    conn = generate_db_conn()
    try:
        profile = conn.execute(
            'SELECT user_id, username FROM user_profiles WHERE profile_id = %s', (profileId,)
        ).fetchone()
        if not profile:
            return jsonify({"error": f"Profile with ID {profileId} not found!"}), 404

        reviews = conn.execute(
            """SELECT g.game_id, g.title, ug.rating, ug.review
               FROM user_games ug
               JOIN games g ON g.game_id = ug.game_id
               WHERE ug.user_id = %s AND ug.review IS NOT NULL AND ug.review <> ''
               ORDER BY ug.id""",
            (profile['user_id'],),
        ).fetchall()
    except Exception as e:
        return jsonify({"error": f"Database error while fetching reviews: {e}"}), 500
    finally:
        conn.close()

    return jsonify({
        "profile_id": profileId,
        "username": profile['username'],
        "count": len(reviews),
        "reviews": reviews,
    }), 200