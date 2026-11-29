# Blog API
ERD of a database
![Screenshot](./docs/erd.png)

# API
All URLs have no `/` at the end. Send the token in the header `Authorization: Bearer <access token>`.

| Method   | URL                                  | Who                 | What it does                                    |
|----------|--------------------------------------|---------------------|-------------------------------------------------|
| `POST`   | `/api/auths/v1/users/register`       | everyone            | Create a user                                   |
| `POST`   | `/api/auths/v1/users/login`          | everyone            | Email + password -> tokens in response headers  |
| `POST`   | `/api/auths/v1/token/refresh`        | everyone            | `{"refresh": "..."}` -> new access token header |
| `GET`    | `/api/auths/v1/users/me`             | logged in           | Your profile                                    |
| `PATCH`  | `/api/auths/v1/users/me`             | logged in           | Change `first_name`, `last_name`                |
| `GET`    | `/api/blog/v1/categories`            | everyone            | All categories A -> Z (cached in Redis)         |
| `GET`    | `/api/blog/v1/tags`                  | everyone            | All tags A -> Z (cached in Redis)               |
| `GET`    | `/api/blog/v1/posts`                 | everyone            | Published posts, 10 per page, `?category=slug`  |
| `POST`   | `/api/blog/v1/posts`                 | logged in           | Create a post                                   |
| `GET`    | `/api/blog/v1/posts/<id>`            | everyone            | One post (a draft: only its author)             |
| `PATCH`  | `/api/blog/v1/posts/<id>`            | the author          | Change the post                                 |
| `DELETE` | `/api/blog/v1/posts/<id>`            | the author or staff | Delete the post                                 |
| `GET`    | `/api/blog/v1/posts/<id>/comments`   | everyone            | Comments, oldest first                          |
| `POST`   | `/api/blog/v1/posts/<id>/comments`   | logged in           | Add a comment (emails the post author)          |

## How to get a token
1. `POST /api/auths/v1/users/login` with `{"email": "...", "password": "..."}`.
   Seed users have the password `SEED_PASSWORD` (`password123`).
2. The tokens are in the response **headers**: `X-Access-Token` (15 minutes) and `X-Refresh-Token` (1 day).
3. Send `Authorization: Bearer <X-Access-Token>` with every request.
4. When the access token is old (`401`), `POST /api/auths/v1/token/refresh` with
`{"refresh": "<X-Refresh-Token>"}`. The new access token is in the `X-Access-Token` header.
The Postman collection is in `docs/blog-api.postman_collection.json`. The *Login* request saves both
tokens into collection variables, so the other requests work at once.

# Redis and Celery
Add to `settings/.env`:
```
BLOG_REDIS_URL=redis://localhost:6379/0
```
Start Redis (Docker):
```
docker run -d --name blog-redis -p 6379:6379 redis:7
docker exec -it blog-redis redis-cli ping      # -> PONG
```
Start the project and the worker (second terminal):
```
python manage.py migrate
python manage.py seed
python manage.py runserver
celery -A settings worker --loglevel=info      # Windows: add --pool=solo
```

- Categories and tags are cached for 10 minutes (keys `:1:categories`, `:1:tags`).
  `docker exec -it blog-redis redis-cli DEL ":1:categories"` clears the cache at once.
- A new comment sends an email to the post author. Emails are only printed in the **worker** terminal
  (console backend). A comment on your own post sends no email.

# Seed command
Seed command fills all models with generated fake data: users, categories, tags, posts, comments.

- File: apps/blog/management/commands/seed.py
- Run: python manage.py seed

Seed acceps arguments:
| Argument     | Default | Description                         |
|--------------|---------|-------------------------------------|
| `--users`    | `20`    | Number of users to create           |
| `--posts`    | `100`   | Number of posts to create           |
| `--comments` | `500`   | Number of comments to create        |
| `--clear`    | off     | Delete existing data before seeding |

## Example:
1. No arguments
```
python manage.py seed
```
Output:
Seeding completed!
Categories: 8
Tags: 20
Posts: 100
Comments: 500
Time: 10.11 seconds

2. With arguments
```
python manage.py seed --users 5 --posts 10 --comments 20
```
Output:
Seeding completed!
Categories: 8
Tags: 20
Posts: 10
Comments: 20
Time: 10.02 seconds
# Queries
50 Django ORM queries live in `apps/blog/queries.py` (one function per query, mapped by number in the `QUERIES` dict).
The `queries` command runs them and shows the result and the number of SQL queries.

- File: apps/blog/management/commands/queries.py

| Run                                         | What it does                                          |
|---------------------------------------------|-------------------------------------------------------|
| `python manage.py queries`                  | Runs all queries except 40–44 (they change the data)  |
| `python manage.py queries --number 31`      | Runs only query 31 (works for 40–44 too)              |
| `python manage.py queries --number 6 --sql` | Also prints the SQL that Django sent to the database  |

Queries 40–44 change the data. To get fresh data run `python manage.py seed --clear`.

## Example:
```
python manage.py queries --number 31
```
Output:
```
#31 categories_with_post_count — 1 SQL query
  Python {'post_count': 16}
  Web Development {'post_count': 14}
  JavaScript {'post_count': 12}
  DevOps {'post_count': 11}
  Software Engineering {'post_count': 11}
  (8 rows)
```

```
python manage.py queries --number 6 --sql
```
Output:
```
#6 has_drafts — 1 SQL query
SELECT 1 AS "a" FROM "blog_post" WHERE "blog_post"."status" = 'draft' LIMIT 1
  True
```
