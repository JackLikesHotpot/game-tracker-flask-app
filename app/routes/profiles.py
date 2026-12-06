from flask import Blueprint, request, jsonify, url_for, session
from psycopg import errors
from ..helpers.utils import generate_db_conn

profilesBp = Blueprint('profiles', __name__, url_prefix='/profiles')

# Fields that can be changed through PUT
editableFields = ['username', 'bio', 'avatar_url']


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
        # "list": {
        #     "href": url_for('lists.getUserList', userId=profile['user_id']),
        #     "method": "GET",
        # },
    }


@profilesBp.get('/search')
def searchProfiles():
    """Returns profiles whose username contains the search term (case-insensitive)."""
    username = request.args.get('username', default='').strip()
    if not username:
        return jsonify({"error": "username query parameter is required, e.g. /profiles/search?username=arda"}), 400

    conn = generate_db_conn()
    try:
        profiles = conn.execute(
            'SELECT * FROM user_profiles WHERE username ILIKE %s ORDER BY username',
            (f'%{username}%',),).fetchall()
    except Exception as e:
        return jsonify({"error": f"Database error while searching profiles: {e}"}), 500
    finally:
        conn.close()

    # No matches is valid, so return empty list
    return jsonify({"profiles": [formatProfile(profile) for profile in profiles]}), 200

@profilesBp.get('/<int:profileId>')
def getProfileById(profileId):
    """Returns a single profile by ID."""
    conn = generate_db_conn()
    try:
        profile = conn.execute(
            'SELECT * FROM user_profiles WHERE profile_id = %s', (profileId,)).fetchone()
    except Exception as e:
        return jsonify({"error": f"Database error while fetching profile: {e}"}), 500
    finally:
        conn.close()

    if not profile:
        return jsonify({"error": f"Profile with ID {profileId} not found!"}), 404

    return jsonify({"profile": formatProfile(profile)}), 200

@profilesBp.put('/<int:profileId>')
def updateProfile(profileId):
    """Updates a profile's username, bio and avatar. Owner only."""
    data = request.get_json(silent=True)
    if not data or not any(field in data for field in editableFields):
        return jsonify({"error": f"JSON body must contain at least one of: {', '.join(editableFields)}"}), 400

    if 'username' in data and not (data['username'] or '').strip():
        return jsonify({"error": "username cannot be empty."}), 400

    avatarUrl = data.get('avatar_url')
    if avatarUrl is not None:
        if not isinstance(avatarUrl, str) or not avatarUrl.startswith(('http://', 'https://')):
            return jsonify({"error": "avatar_url must be an http(s) link or null."}), 400
        if len(avatarUrl) > 255:
            return jsonify({"error": "avatar_url must be 255 characters or fewer."}), 400

    conn = generate_db_conn()
    try:
        profile = conn.execute(
            'SELECT * FROM user_profiles WHERE profile_id = %s', (profileId,)
        ).fetchone()
        if not profile:
            return jsonify({"error": f"Profile with ID {profileId} not found!"}), 404

        if not session.get('loggedin'):
            return jsonify({"error": "You must be logged in to do this."}), 401
        if session.get('id') != profile['user_id']:
            return jsonify({"error": "You can only edit your own profile."}), 403

        # Only overwrite fields sent in the request
        for field in editableFields:
            if field in data:
                profile[field] = data[field].strip() if field == 'username' else data[field]

        updatedProfile = conn.execute(
            """UPDATE user_profiles
               SET username = %s, bio = %s, avatar_url = %s
               WHERE profile_id = %s
               RETURNING *""",
            (profile['username'], profile['bio'], profile['avatar_url'], profileId),).fetchone()
        conn.commit()
    except errors.UniqueViolation:
        conn.rollback()
        return jsonify({"error": "That username is already taken."}), 409
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Database error while updating profile: {e}"}), 500
    finally:
        conn.close()

    # Keep session username in sync
    session['username'] = updatedProfile['username']

    return jsonify({
        "message": "Profile updated successfully!",
        "profile": formatProfile(updatedProfile),
    }), 200