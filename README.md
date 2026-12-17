# Financial Records API

A small REST API that stores personal income and expenses in SQLite.
Built with FastAPI, Pydantic and plain SQL (aiosqlite, no ORM).

## Setup and run

Python 3.10 or newer is required.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger UI is then at <http://127.0.0.1:8000/docs>. The database file
`finance.db` and its table are created on the first start.

## Token

Every endpoint needs the `X-Token` header. The default token for local testing is:

```text
secret-token-123
```

In Swagger UI, press **Authorize** and paste the token once. To use another
token, set `API_TOKEN` before starting the app:

```bash
API_TOKEN=my-own-token uvicorn main:app --reload
```

## Endpoints

| Method | Path            | Purpose              | Success                      |
| ------ | --------------- | -------------------- | ---------------------------- |
| POST   | `/records`      | Add a record         | 201 with the saved record    |
| GET    | `/records`      | List all records     | 200 with an array            |
| GET    | `/records/{id}` | Get one record       | 200 with the record          |
| DELETE | `/records/{id}` | Delete one record    | 200 with a message           |

Errors: `401` missing or wrong token, `404` no record with that id, `422` invalid data.

```bash
curl -X POST http://127.0.0.1:8000/records \
  -H "X-Token: secret-token-123" \
  -H "Content-Type: application/json" \
  -d '{"title": "Weekly groceries", "amount": 45.50, "type": "expense", "date": "2026-12-15", "category": "food"}'
```

## Project structure

```text
finance_api/
├── main.py            # app, logging middleware, 422 error handler
├── database.py        # connection, table creation, all SQL
├── schemas.py         # RecordCreate, RecordResponse, MessageResponse
├── auth.py            # X-Token check (dependency)
├── routers/
│   ├── __init__.py
│   └── records.py     # the four endpoints
├── tests/             # pytest suite (fresh SQLite file per test)
├── screenshots/       # Swagger UI calls
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

17 tests cover the token check, create/list/get/delete, 404s and the 422
validation rules (non-positive or text amounts, wrong type, bad dates, 1e999).
Each test uses its own temporary database, so `finance.db` is never touched.
They also run in CI on every push and pull request.

## Screenshots

| Call                         | File                                                                  |
| ---------------------------- | --------------------------------------------------------------------- |
| POST `/records`, 201         | [01_post_record_201.png](screenshots/01_post_record_201.png)          |
| GET `/records`, 200          | [02_list_records_200.png](screenshots/02_list_records_200.png)        |
| GET `/records/1`, 200        | [03_get_record_200.png](screenshots/03_get_record_200.png)            |
| DELETE `/records/1`, 200     | [04_delete_record_200.png](screenshots/04_delete_record_200.png)      |
| No token, 401                | [05_error_401_no_token.png](screenshots/05_error_401_no_token.png)    |
| Deleted record, 404          | [06_error_404_not_found.png](screenshots/06_error_404_not_found.png)  |
| Short title, bad amount, 422 | [07_error_422_validation.png](screenshots/07_error_422_validation.png) |

## Use of AI tools

This project was made with Claude Code (Anthropic). The AI wrote the code and
drafted this README, including the answers below. It also tested the running API
and took the Swagger UI screenshots.

Testing led to these changes after the first version:

- `date` accepted numbers (timestamps) as well as text, so a check for the
  `YYYY-MM-DD` format was added.
- `amount` accepted `true` as 1, so the field was made strict.
- An id too large for SQLite, a token with non-ASCII letters and an infinite
  amount each caused a 500 error. They now return 422, 401 and 422.
- Many writes at the same moment could fail with "database is locked", so a
  request now waits up to 30 seconds for its turn.

## Questions

### 1. Why middleware or a dependency for token authentication?

The token check is a dependency, `verify_token` in `auth.py`, set once on the
records router. It protects all four endpoints but leaves `/docs` open, while
middleware would run for every path and need a list of exceptions. Another
advantage is that FastAPI knows about the dependency, so Swagger UI shows an
Authorize button.

### 2. Why are parameterized queries safer than f-strings?

With `?` placeholders the SQL text is fixed and the value is sent separately, so
SQLite treats it only as data. With an f-string the value becomes part of the
command. For example, in `f"DELETE FROM records WHERE title = '{title}'"` the
input `' OR '1'='1` makes the condition always true and deletes every record.

### 3. What is the difference between `RecordCreate` and `RecordResponse`?

`RecordCreate` describes what the client sends: it has no `id` and holds the
validation rules. `RecordResponse` describes what the API returns and includes
the `id` made by the database. Keeping them separate means a client cannot
choose an id, and each model can change without affecting the other.

### 4. What happens when a client sends a valid POST `/records`?

The request first enters the logging middleware in `main.py`, which starts a
timer, and is then matched to `create_record` in `routers/records.py`. Before
that function runs, `auth.py` checks the token, `database.py` opens a connection
and `RecordCreate` in `schemas.py` validates the body. The function calls
`insert_record` in `database.py`, which runs the INSERT and returns the new id.
FastAPI shapes the result with `RecordResponse` and sends 201, and the
middleware prints the method, path, status code and time.

### 5. What was the hardest bug, and how was it fixed?

Sending the amount `1e999` returned 500 instead of 422. Python reads that number
as infinity, and validation rejected it correctly, but FastAPI's default error
response repeats the rejected value and infinity cannot be written as JSON. The
fix is the `validation_error` handler in `main.py`, which returns the place,
message and type of each error without the value.
