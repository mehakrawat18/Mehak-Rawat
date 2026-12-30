# LUNELLE — AI Beauty Assistant 💜🌿

LUNELLE is a Flask web application that helps people learn about beauty and skincare products through an AI chat interface.

## Features
- Chat-style beauty product and ingredient Q&A
- General product uses, how-to-use guidance and precautions
- Web-assisted answers when the AI service is configured
- Search links for Indian beauty and shopping retailers (availability and prices are checked on the retailer's website)
- Responsive lavender and soft sage-green design
- Existing account/profile pages retained

## Deploy on Render
1. Connect this GitHub repository to a Render **Web Service**.
2. Runtime: Python. Build command: `pip install -r requirements.txt`.
3. Start command: `gunicorn app:app`.
4. Add `SECRET_KEY` as a private environment variable.
5. Add `OPENAI_API_KEY` as a private environment variable to activate the AI chat. Never put this key in frontend JavaScript or commit it to GitHub.
6. Optional: set `OPENAI_MODEL` to a model available to the API project. The default in the app is `gpt-6.3-astra`.
7. If using PostgreSQL, set `DATABASE_URL` to the database's internal connection URL.

Render can automatically deploy when changes are pushed to the connected branch. Check the Render Events and Logs to confirm the deploy completed.

## AI service
The server calls the OpenAI Responses API. The browser sends chat messages only to the Flask backend; the API key stays on the server. Web search is enabled for current product information. Retailer buttons open search pages rather than claiming a particular listing is in stock.

The AI feature requires an API key and API access/billing configured by the account owner. A responsible adult should handle any account setup or billing if needed. Never share the API key in chat or source code.

## Run locally
```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
# Set SECRET_KEY and OPENAI_API_KEY in your local environment
python app.py
```
Open http://127.0.0.1:5000.

## Safety and limitations
LUNELLE provides general educational information, not dermatological diagnosis or medical advice. Product formulas can change; always check the current packaging and seller information. The app does not verify product authenticity, prices, or stock.
