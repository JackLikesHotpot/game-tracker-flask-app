# game-tracker-flask-app

A REST API built with Flask for tracking video games players. Users can register and login with an account, and build a personal list of games that they can rate and review, as well as view other users' profiles and reviews. Game data is pulled using the IGDB API and stored into our own PostgreSQL database which is hosted on Google Cloud.

No frontend for this project is provided - every feature is used through the API routes listed below.

The API is hosted on Google Cloud using Cloud Run and is available here: https://game-tracker-flask-app-710885592816.europe-west2.run.app/

The deployment branch for this project is [master](https://github.com/JackLikesHotpot/game-tracker-flask-app/tree/master).

___

## Contributors

- Arda Aydemir
- Rhys Keiran Harripersad
- Xia Jie Li
- Sanooj Kumar Singh
- Hubert Wyderski

___

**Access:** 
- Public = no login needed. 
- User = logged in. 
- Owner = logged in as the profile's owner. 
- Admin = logged in as an admin.

### Auth

| Method | Route | Description | Access |
|---|---|---|---|
| `POST` | `/api/register` | Create an account | Public |
| `POST` | `/api/login` | Log in and start a session | Public |
| `POST` | `/api/logout` | Log out and end the session | User |
| `GET` | `/api/me` | Get the logged-in user | User |

### Game catalogue

| Method | Route | Description | Access |
|---|---|---|---|
| `GET` | `/games/catalogue` | Get all games | Public |
| `GET` | `/games/catalogue/<game_id>` | Get a game by ID | Public |
| `GET` | `/games/catalogue/<genre>` | Get all games in a genre | Public |
| `GET` | `/games/catalogue/search?name=<name>` | Search for a game by name | Public |
| `POST` | `/games/catalogue` | Add a game (JSON body) | Admin |
| `PUT` | `/games/catalogue/<game_id>` | Update a game (JSON body) | Admin |
| `DELETE` | `/games/catalogue/<game_id>` | Delete a game | Admin |

### Profiles

| Method | Route | Description | Access |
|---|---|---|---|
| `GET` | `/profiles/<profile_id>` | Get a profile | Public |
| `PUT` | `/profiles/<profile_id>` | Update the profile bio (JSON body) | Owner |

### Reviews

| Method | Route | Description | Access |
|---|---|---|---|
| `GET` | `/games/catalogue/<game_id>/reviews` | Get all reviews for a game | Public |
| `GET` | `/games/catalogue/<game_id>/rating` | Get a game's average rating and number of ratings | Public |
| `GET` | `/profiles/<profile_id>/reviews` | Get all reviews by a user | Public |

### Planned routes

These are designed but not yet built.

#### Lists

| Method | Route | Description | Access |
|---|---|---|---|
| `GET` | `/lists/<profile_id>` | Get a user's games | Public |
| `POST` | `/lists/<profile_id>` | Add a game to the list (JSON body: `game_id`) | Owner |
| `PUT` | `/lists/<profile_id>/<game_id>` | Add or update a review and/or rating (JSON body) | Owner |
| `DELETE` | `/lists/<profile_id>/<game_id>` | Remove a game from the list | Owner |

#### Profiles

| Method | Route | Description | Access |
|---|---|---|---|
| `GET` | `/profiles/search?username=<name>` | Search users by username | Public |
| `PUT` | `/profiles/<profile_id>` | Also accept `avatar_url` | Owner |

#### Account

| Method | Route | Description | Access |
|---|---|---|---|
| `PUT` | `/api/me` | Change email or password | User |
| `DELETE` | `/api/me` | Delete the account | User |

___

### Database Schema:

### `users`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `user_id` | `INTEGER` | Primary key | Unique user ID |
| `email` | `VARCHAR(120)` | Not null, unique | Login email |
| `password_hash` | `VARCHAR(255)` | Not null | Hashed password |
| `created_at` | `TIMESTAMP` | Not null, default now | When the account was created |

### `user_profiles`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `profile_id` | `INTEGER` | Primary key | Unique profile ID |
| `user_id` | `INTEGER` | Not null, unique, FK → `users.user_id` (cascade delete) | The user who owns the profile |
| `username` | `VARCHAR(255)` | Not null, unique | Public display name |
| `bio` | `TEXT` | | Profile bio |
| `avatar_url` | `VARCHAR(255)` | | Profile picture URL |

### `games`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `game_id` | `INTEGER` | Primary key | IGDB's game ID |
| `title` | `VARCHAR(150)` | Not null | Game title |
| `description` | `TEXT` | | Game summary |
| `release_year` | `INTEGER` | | Year of release |
| `genre` | `VARCHAR(50)` | | Genre |
| `cover_image_url` | `VARCHAR(255)` | | Cover art URL |

### `user_games`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | Primary key | Unique list entry ID |
| `user_id` | `INTEGER` | Not null, FK → `users.user_id` (cascade delete) | The user who owns the entry |
| `game_id` | `INTEGER` | Not null, FK → `games.game_id` (cascade delete) | The game on the list |
| `review` | `TEXT` | | The user's review |
| `rating` | `INTEGER` | | The user's rating |

___

### Tech Stack

- Language: Python 3.13+
- Framework: Flask 
- Database: PostgreSQL on Google Cloud SQL with row-level security policies
- Authentication: Flask sessions with hashed passwords
- External API: IGDB (via Twitch authentication)
- Hosting: Google Cloud Run
- CI/CD: Google Cloud Build
- Secrets: Google Secrets Manager

___

### Running Locally

The app can connect to the database using the Cloud SQL Auth Proxy on your local machine, so you can run and test API routes locally.

#### Prerequisites

- A PostgreSQL instance on Google Cloud SQL with the project's database applied (available in [schema.sql](db/schema.sql))
 - Optional but recommended - the commands in [security.sql](db/security.sql) applied for RLS.
- Cloud SQL Auth Proxy and `gcloud` CLI installed on local machine.

##### 1. One-time setup

```bash
gcloud auth application-default login
```

You can find your instance's connection name on GCP (format `PROJECT_ID:REGION:INSTANCE_NAME`) or via command:

```bash
gcloud sql instances describe INSTANCE_NAME --format='value(connectionName)'
```

#### 2. Start the proxy

Run this in its own terminal and leave it running:

```bash
cloud-sql-proxy INSTANCE_CONNECTION_NAME --port 5432
```

#### 3. Point the app at it

In your local `.env` / environment:

```
DATABASE_URL='postgresql://game_tracker:<password>@127.0.0.1:5432/postgres'
SECRET_KEY=''
```

Connect as **`game_tracker`**, not `postgres`. The `postgres` role owns the tables and bypasses row-level security, so the access policies would not be enforced.

Keep the single quotes around the value if the password contains `!`.

<password> should be replaced by whatever password you used to create the game_tracker role with.

SECRET_KEY can be of any value.

#### 4. Run the app

```bash
flask run
```