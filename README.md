# LUNELLE — AI Beauty Assistant 💜🌿

LUNELLE is a Flask web application that helps people learn about beauty and skincare products through an AI chat interface.

## Features
- Chat-style beauty product and ingredient Q&A
- General product uses, how-to-use guidance and precautions
- Web-assisted answers when the AI service is configured
- Search links for Indian beauty and shopping retailers (availability and prices are checked on the retailer's website)
- Responsive lavender and soft sage-green design
- Account registration, login and profile pages backed by SQL

## SQL account storage
LUNELLE uses Flask-SQLAlchemy. The `User` model in `app.py` creates a SQL table containing:
- `id` — unique account ID
- `name` — account name
- `email` — unique email address
- `password_hash` — a Werkzeug password hash (the original password is never stored)
- `created_at` — account creation timestamp

Registration inserts a new user row; login looks up the account by email (or an unambiguous account name) and verifies the entered password against the stored hash. SQLAlchemy creates missing tables automatically when the app starts.

### Local development
By default, the app uses SQLite at `instance/lunelle.db` (via `sqlite:///lunelle.db`). This is suitable for local testing.

### Persistent deployment on Render
For production, attach a managed PostgreSQL database to the Render web service and set `DATABASE_URL` to its connection URL in the service's environment variables. Use the database's **internal** connection URL when the database and web service are in the same Render region. Do not commit database credentials to GitHub.

The app already reads `DATABASE_URL`, normalizes the PostgreSQL URL scheme for psycopg2, and uses PostgreSQL when that environment variable points to a PostgreSQL database. Existing SQLite data is not automatically copied into PostgreSQL; migrate it separately if you already have registered users you need to keep.

## Deploy on Render
1. Connect this GitHub repository to a Render **Web Service**.
2. Runtime: Python. Build command: `pip install -r requirements.txt`.
3. Start command: `gunicorn app:app`.
4. Add `SECRET_KEY` as a private environment variable.
5. Create/attach a PostgreSQL database and set `DATABASE_URL` to its internal connection URL.
6. Add `OPENAI_API_KEY` as a private environment variable to activate the AI chat. Never put this key in frontend JavaScript or commit it to GitHub.
7. Optional: set `OPENAI_MODEL` to a model available to the API project.

Render can automatically deploy when changes are pushed to the connected branch. Check the Render Events and Logs to confirm the deploy completed.

## AI service
The server calls the OpenAI Responses API. The browser sends chat messages only to the Flask backend; the API key stays on the server. Web search is enabled for current product information. Retailer buttons open search pages rather than claiming a particular listing is in stock.

The AI feature requires an API key and API access/billing configured by the account owner. A responsible adult should handle any account setup or billing if needed. Never share the API key in chat or source code.

## Run locally
```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
# Set SECRET_KEY and optionally DATABASE_URL in your local environment
python app.py
```
Open http://127.0.0.1:5000.

## Safety and limitations
LUNELLE provides general educational information, not dermatological diagnosis or medical advice. Product formulas can change; always check the current packaging and seller information. The app does not verify product authenticity, prices, or stock.
