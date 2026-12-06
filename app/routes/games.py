from flask import Blueprint, request, jsonify, abort, url_for
from ..helpers.utils import generate_db_conn, validate_year
from ..services.igdb import igdb_post
from..services.populate_db import convert_game_to_row, push_to_db
from psycopg import errors as pg_errors
import arrow
from werkzeug.exceptions import HTTPException
import requests
import logging

games_bp = Blueprint('games', __name__, url_prefix='/games')
logger = logging.getLogger(__name__)

@games_bp.get('/catalogue')
def get_all_games():
    """
    Queries database for all games and returns them.
    """
    conn = generate_db_conn()
    try:
        games = conn.execute('SELECT * FROM games ORDER BY title').fetchall()
    finally:
        conn.close()

    response_body = []
    for game in games:
        response_body.append({
            "game_id": game["game_id"],
            "title": game["title"],
            "description": game["description"],
            "release_year": game["release_year"],
            "genre": game["genre"],
            "cover_image_url": game["cover_image_url"],
            "self": {
                "href": url_for("games.get_game_by_id", game_id=game["game_id"]),
                "method": "GET",
        }})

    return jsonify({
        "games": response_body,
        "search": {"href": url_for("games.search")}}), 200


@games_bp.get('/catalogue/<int:game_id>')
def get_game_by_id(game_id):
    """
    Queries database for one game of a given ID and returns it.
    """
    conn = generate_db_conn()
    try:
        game = conn.execute('SELECT * FROM games WHERE game_id = %s', (game_id,)).fetchone()
    finally:
        conn.close()

    if not game:
        abort(404, description=f'Game of ID {game_id} not found!')
    
    return jsonify({"game": {
        "game_id": game["game_id"],
        "title": game["title"],
        "description": game["description"],
        "release_year": game["release_year"],
        "genre": game["genre"],
        "cover_image_url": game["cover_image_url"],
        "self": {
            "href": url_for("games.get_game_by_id", game_id=game["game_id"]),
            "method": "GET"},
        "similar": {
            "href": url_for("games.get_similar", game_id=game["game_id"]),
            "method": "GET"}},
        "search": {"href": url_for("games.search")}}), 200

@games_bp.get('/catalogue/<genre>')
def get_games_by_genre(genre):
    """
    Queries database for all games of a given genre and returns it.
    """
    conn = generate_db_conn()
    try:
        games = conn.execute("SELECT * FROM games where genre ILIKE %s", (f"%{genre}%",)).fetchall()
    finally:
        conn.close()

    if not games:
        abort(404, description=f'Genre of {genre} not found!')

    response_body = []
    for game in games:
        link = {
            "game_id": game['game_id'],
            "title": game['title'],
            "description": game['description'],
            "release_year": game['release_year'],
            "cover_image_url": game['cover_image_url'],
            "self": {
                "href": url_for('games.get_game_by_id', game_id=game['game_id']),
                "method": 'GET'
                }}
        response_body.append(link)
    return jsonify({"games": response_body,
                    "search": {"href": url_for('games.search')},}), 200

@games_bp.get('/catalogue/search')
def search():
    """
    GET route that queries database via game name and genre from query parameters in URL, and returns a result.
    """
    game_name = request.args.get('name', default='')
    if not game_name:
        abort(404, description="JSON body containing title and year is required for POST request")
    
    conn = generate_db_conn()
    try:
        games = conn.execute("SELECT * FROM games where title ILIKE %s", (f"%{game_name}%",)).fetchall()
    finally:
        conn.close()
    
    if not games:
        abort(404, description=f'Game of title {game_name} not found!')

    response_body = []
    for game in games:
        link = {
            "game_id": game['game_id'],
            "title": game['title'],
            "description": game['description'],
            "release_year": game['release_year'],
            "cover_image_url": game['cover_image_url'],
            "self": {
                "href": url_for('games.get_game_by_id', game_id=game['game_id']),
                "method": 'GET'
                },
        }
        response_body.append(link)
    return jsonify({"games": response_body,   
                    "search": {"href": url_for('games.search')}}), 200


@games_bp.post('/catalogue')
def add_game():
    """
    POST route which requires JSON body containing the title (and optionally the release year) of a game to be queried in the IGDB API before being added to the database.
    """
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "JSON body containing title and year is required for POST request"}), 400
    
    title = data.get('title', '')
    release_year = data.get('year')

    if not title:
        return jsonify({"error": "Title is required in JSON body"}), 400

    where = ""
    if release_year:
        release_year = validate_year(release_year)
        start, end = arrow.get(release_year, 1, 1).span('year')
        where = f"where first_release_date >= {start.int_timestamp} & first_release_date < {end.int_timestamp}"
    query = f"""
        search "{title}";
        fields id, name, summary, first_release_date, genres.name, cover.url; 
        {where};
        limit 10;
        """
    try:
        games = igdb_post('games', query=query)
        if not games:
            abort(404, description=f"No game called '{title}' found on IGDB")        
        game_tuple = convert_game_to_row(games[0])
        game = push_to_db(game_tuple, 'single')

        return jsonify({
            "message": "Added game successfully!",
            "game": {
                "game_id": game['game_id'],
                "title": game['title'],
                "release_year": game['release_year'],
                "self":
                    {"href": url_for("games.get_game_by_id", game_id=game['game_id']),
                     "method": "GET"}},
            "catalogue":
                    {"href": url_for("games.get_all_games"),
                    "method": "GET"}
            }), 201

    except HTTPException:
        raise

    except pg_errors.InsufficientPrivilege:
        abort(403, description="Only admins can add games to the catalogue.")

    except requests.RequestException as error:
        logger.exception(error)
        abort(502, description='Could not currently reach IGDB, try again later.')
        
    except Exception as error:
        logger.exception(error)
        abort(500, description=f"Error trying to add new game to database.")

@games_bp.put('/catalogue/<int:game_id>')
def change_game_details(game_id):
    """
    PUT route that checks for a game in the database by its game_id, modifies it with a provided JSON body, and overwrites it in the database.
    """
    data = request.get_json(silent=True)
    if not data:
        abort(400, description='Details must be passed into body! (title, description, release_year, genre, cover_image_url)')

    if data.get('release_year') is not None:
        data['release_year'] = validate_year(data['release_year'])

    conn = generate_db_conn()
    try:
        game = conn.execute("SELECT * FROM games where game_id = %s", (game_id,)).fetchone()
        if not game:
            abort(404, description=f"Game with ID {game_id} not found!")

        updates = 0
        for field in ['title', 'description', 'release_year', 'genre', 'cover_image_url']:
            if data.get(field) != None:
                game[field] = data[field]
                updates += 1
        if updates == 0:
            abort(400, description='Body must contain at least one of: title, description, release_year, genre, cover_image_url to update.')

        conn.execute("""
            UPDATE games set 
            title = %s,
            description = %s,
            release_year = %s,
            genre = %s,
            cover_image_url = %s
            WHERE game_id = %s
        """,
        (game['title'], game['description'], game['release_year'], game['genre'], game['cover_image_url'], game_id),)

        conn.commit()
        return jsonify({
            "game": game,
            "self": {
                "href": url_for("games.get_game_by_id", game_id=game['game_id']),
                "method": "GET",
            },
            "catalogue": {
                "href": url_for("games.get_all_games"),
                "method": "GET",
            }}), 200
    
    except HTTPException:
        raise

    except Exception as e:
        conn.rollback()
        logger.exception(e)
        abort(500, description=f'Database error while updating game.')
    finally:
        conn.close()

@games_bp.delete('/catalogue/<int:game_id>')
def delete_game(game_id):
    """
    DELETE request that deletes a game with a specific game id from the database, returns a 204 if successful.
    """
    conn = generate_db_conn()
    try:
        deleted = conn.execute("DELETE FROM games WHERE game_id = %s RETURNING game_id", (game_id,)).fetchone()
        if not deleted:
            abort(404, description=f'Game with ID of {game_id} not found!')
        conn.commit()
        return jsonify({
            "message": f"Game with ID {game_id} deleted successfully!",
            "catalogue": {
                "href": url_for("games.get_all_games"),
                "method": "GET",
            }}), 200

    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        logger.exception(e)
        abort(500, description=f'Database error while deleting game.')
    finally:
        conn.close()

@games_bp.get('/catalogue/<int:game_id>/similar')
def get_similar(game_id):
    """
    GET request that queries the IGDB API to get similar games of a specific game identified by its ID.
    Iterates through each game and formats the output into a response body to be returned by the API in a presentable format.
    """
    query = f"""
        fields id, name, similar_games;
        where id = {game_id};
        limit 10;
        """    
    try:
        games = igdb_post('games', query=query)
        if not games:
            abort(404, description=f"Game of ID {game_id} not found on IGDB!")
        game = games[0]
        similar_game_ids = game.get('similar_games', [])
        if not similar_game_ids:
            abort(404, description=f"No similar games found for '{game['name']}'")

        query = f"""
            fields id, name, summary, first_release_date, genres.name, cover.url; 
            where id = ({','.join(str(id) for id in similar_game_ids)});
            limit {len(similar_game_ids)};
            """
        similar_games = igdb_post('games', query=query)

        response = []
        for game in similar_games:
            cover = game.get('cover')
            genres = game.get('genres') or []
            release_date = game.get('first_release_date')
            response.append({
                "game_id": game['id'],
                "title": game['name'],
                "description": game.get('summary'),
                "release_year": arrow.get(release_date).year if release_date else None,
                "cover_image_url": f"https:{cover['url']}" if cover else None,
                "genres": ", ".join(g["name"] for g in genres)
            })

        return jsonify({"similar_games": response}), 200

    except HTTPException:
        raise

    except requests.RequestException as error:
        logger.exception(error)
        abort(502, description='Could not currently reach IGDB, try again later.')

    except Exception as error:
        logger.exception(error)
        abort(500, description="Error trying to fetch similar games.") 