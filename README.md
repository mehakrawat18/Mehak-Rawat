# LUNELLE — A little space to bloom 🌷

A pastel self-care and personal progress web app built with Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Account registration, login and logout
- Personal dashboard
- Daily journal entries
- Mood check-ins
- Self-care routines with completion tracking
- Personal goals with completion tracking
- Profile name editing
- Responsive lavender design
- Service worker registration for basic offline caching of static assets

## Run locally (Windows)

1. Install Python 3.10 or newer.
2. Open PowerShell in this project folder.
3. Create a virtual environment:
   ```powershell
   py -m venv .venv
   ```
4. Activate it:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
5. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
6. Copy `.env.example` to `.env` and set a private `SECRET_KEY`.
7. Start the app:
   ```powershell
   python app.py
   ```
8. Visit http://127.0.0.1:5000

The database is created automatically on first run.

## GitHub and hosting

GitHub Pages only hosts static files. It cannot execute `app.py` or provide Flask sessions/database features. Keep this repository on GitHub, then deploy the Flask app to a Python-compatible host. Set `SECRET_KEY` and `DATABASE_URL` as environment variables in the hosting dashboard. Do not commit `.env`, database files, or user data.

## Important security note

This is a learning project starter, not a production-ready service. Before hosting publicly, add CSRF protection (for example Flask-WTF), HTTPS, secure cookie settings, rate limiting, email verification and password reset, backups, and a managed production database. Set `FLASK_DEBUG` off in production. Never share your secret key or user passwords.
