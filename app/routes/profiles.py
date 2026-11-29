from flask import Blueprint, request, jsonify, url_for, session
from psycopg import errors
from ..helpers.utils import generate_db_conn

profilesBp = Blueprint('profiles', __name__, url_prefix='/profiles')

# Fields that can be changed through PUT
editableFields = ['username', 'bio']


def formatProfile(profile):
    """Converts a profile row into the API response format."""
    return {
        "profile_id": profile['profile_id'],
        "user_id": profile['user_id'],
        "username": profile['username'],
        "bio": profile['bio'],
        "avatar_url": profile['avatar_url'],
        "self": {
            "href": url_for('profiles.getProfileById', profileId=profile['profile_id']),
            "method": "GET",
        },
        "list": {
            "href": url_for('lists.getUserList', userId=profile['user_id']),
            "method": "GET",
        },
    }


@profilesBp.get('/<int:profileId>')
def getProfileById(profileId):
    """Returns a single profile by ID."""
    conn = generate_db_conn()
    try:
        profile = conn.execute(
            'SELECT * FROM user_profiles WHERE profile_id = %s', (profileId,)
        ).fetchone()
    except Exception as e:
        return jsonify({"error": f"Database error while fetching profile: {e}"}), 500
    finally:
        conn.close()

    if not profile:
        return jsonify({"error": f"Profile with ID {profileId} not found!"}), 404

    return jsonify({"profile": formatProfile(profile)}), 200