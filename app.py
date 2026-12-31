import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from urllib.parse import quote_plus
from openai import OpenAI

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
# Keep authenticated sessions across browser restarts, while allowing explicit logout.
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("RENDER") == "true"
app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=365)
app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"
app.config["REMEMBER_COOKIE_SECURE"] = os.environ.get("RENDER") == "true"
database_url = os.environ.get("DATABASE_URL", "sqlite:///lunelle.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
if database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    routines = db.relationship("Routine", backref="owner", cascade="all, delete-orphan")
    entries = db.relationship("JournalEntry", backref="owner", cascade="all, delete-orphan")
    moods = db.relationship("Mood", backref="owner", cascade="all, delete-orphan")
    goals = db.relationship("Goal", backref="owner", cascade="all, delete-orphan")

class Routine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    done = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

class JournalEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

class Mood(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    feeling = db.Column(db.String(40), nullable=False)
    note = db.Column(db.String(300), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

class Goal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    done = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

class SkinProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    skin_type = db.Column(db.String(40), nullable=False)
    skin_feel = db.Column(db.String(40), nullable=False)
    concerns = db.Column(db.Text, default="")
    sensitivity = db.Column(db.String(40), nullable=False)
    allergies = db.Column(db.Text, default="")
    interests = db.Column(db.Text, default="")
    routine_level = db.Column(db.String(40), default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.before_request
def require_login_for_site_features():
    """Keep all LUNELLE features behind authentication and persist signed-in sessions."""
    session.permanent = True
    public_endpoints = {"login", "signup", "health", "service_worker", "static"}
    endpoint = request.endpoint
    if endpoint is None or endpoint in public_endpoints:
        return None
    if not current_user.is_authenticated:
        return redirect(url_for("login"))
    return None


@app.context_processor
def inject_year():
    return {"current_year": datetime.now().year}

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            login_user(user, remember=True)
            flash("Your account is ready. Let's personalise your beauty space!", "success")
            return redirect(url_for("skin_survey"))
    return render_template("auth.html", mode="signup")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        identifier = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        # Accept either the registered email address or account name.
        user = User.query.filter_by(email=identifier.lower()).first()
        if user is None and identifier:
            matching_users = User.query.filter(db.func.lower(User.name) == identifier.lower()).limit(2).all()
            # Names are not unique, so only accept a name when it identifies one account.
            if len(matching_users) == 1:
                user = matching_users[0]
        if user and check_password_hash(user.password_hash, password):
            # Always remember this account across browser restarts until the user logs out.
            login_user(user, remember=True)
            if not SkinProfile.query.filter_by(user_id=user.id).first():
                return redirect(url_for("skin_survey"))
            return redirect(url_for("home"))
        flash("Those details didn't match. Please try again.", "error")
    return render_template("auth.html", mode="login")

@app.route("/skin-survey", methods=["GET", "POST"])
@login_required
def skin_survey():
    profile = SkinProfile.query.filter_by(user_id=current_user.id).first()
    if request.method == "POST":
        skin_type = request.form.get("skin_type", "").strip()
        skin_feel = request.form.get("skin_feel", "").strip()
        sensitivity = request.form.get("sensitivity", "").strip()
        allowed_types = {"Dry", "Oily", "Combination", "Normal", "Not sure"}
        allowed_feels = {"Tight or flaky", "Shiny", "Both dry and shiny", "Comfortable", "Changes often", "Not sure"}
        allowed_sensitivity = {"Often reacts", "Sometimes reacts", "Rarely reacts", "Not sure"}
        if skin_type not in allowed_types or skin_feel not in allowed_feels or sensitivity not in allowed_sensitivity:
            flash("Please answer the required questions to continue.", "error")
            return render_template("skin_survey.html", profile=profile)
        values = {
            "skin_type": skin_type,
            "skin_feel": skin_feel,
            "sensitivity": sensitivity,
            "concerns": ", ".join(request.form.getlist("concerns"))[:500],
            "allergies": request.form.get("allergies", "").strip()[:500],
            "interests": ", ".join(request.form.getlist("interests"))[:500],
            "routine_level": request.form.get("routine_level", "").strip()[:40]
        }
        if profile:
            for key, value in values.items():
                setattr(profile, key, value)
        else:
            profile = SkinProfile(user_id=current_user.id, **values)
            db.session.add(profile)
        db.session.commit()

        skin_guidance = {
            "Dry": {
                "headline": "Your skin appears to lean dry.",
                "description": "Dry-leaning skin can feel tight or rough when it needs more moisture. A gentle, moisturising routine can help support the skin barrier and keep skin comfortable.",
                "look_for": ["Glycerin to attract moisture", "Ceramides to support the skin barrier", "Hyaluronic acid for hydration", "A fragrance-free cream moisturiser"],
                "morning": ["Use a gentle, non-stripping cleanser or rinse with water if cleansing feels drying.", "Apply a moisturiser with glycerin or ceramides.", "Finish with broad-spectrum SPF 30 or higher sunscreen."],
                "evening": ["Cleanse gently to remove sunscreen and daily build-up.", "Apply a moisturiser while skin is slightly damp."],
                "avoid_note": "Avoid harsh scrubs and cleansers that leave your skin feeling stripped."
            },
            "Oily": {
                "headline": "Your skin appears to lean oily.",
                "description": "Oily-leaning skin naturally produces more surface oil. It still benefits from hydration, so choose comfortable, lightweight products rather than skipping moisturiser.",
                "look_for": ["A gentle gel cleanser", "A lightweight, non-comedogenic moisturiser", "Glycerin or hyaluronic acid for hydration", "Broad-spectrum SPF 30 or higher sunscreen"],
                "morning": ["Wash with a gentle cleanser.", "Apply a lightweight moisturiser.", "Finish with broad-spectrum SPF 30 or higher sunscreen."],
                "evening": ["Cleanse gently to remove sunscreen and daily build-up.", "Apply a lightweight moisturiser."],
                "avoid_note": "Avoid aggressive cleansing or trying to remove all natural oil; this can leave skin uncomfortable."
            },
            "Combination": {
                "headline": "Your skin appears to have combination tendencies.",
                "description": "Combination skin can feel oilier in some areas and drier in others. A balanced, gentle routine is a useful starting point; adjust moisturiser amount by comfort rather than using lots of separate products.",
                "look_for": ["A gentle cleanser", "A lightweight moisturiser with glycerin", "Ceramides if some areas feel dry", "Broad-spectrum SPF 30 or higher sunscreen"],
                "morning": ["Cleanse gently, without scrubbing.", "Apply a light layer of moisturiser and add a little more only where skin feels dry.", "Finish with broad-spectrum SPF 30 or higher sunscreen."],
                "evening": ["Cleanse to remove sunscreen and daily build-up.", "Apply moisturiser, adjusting the amount to what feels comfortable."],
                "avoid_note": "Avoid using strong products on the whole face just to target one area."
            },
            "Normal": {
                "headline": "Your skin appears to be fairly balanced.",
                "description": "Skin needs can still change with weather, environment and everyday life. A simple, consistent routine is usually a sensible place to start.",
                "look_for": ["A gentle cleanser", "A simple moisturiser with glycerin or ceramides", "Broad-spectrum SPF 30 or higher sunscreen"],
                "morning": ["Cleanse gently if needed.", "Apply a comfortable moisturiser.", "Finish with broad-spectrum SPF 30 or higher sunscreen."],
                "evening": ["Cleanse to remove sunscreen and daily build-up.", "Apply moisturiser."],
                "avoid_note": "You don't need a complicated routine or lots of active ingredients to care for your skin."
            },
            "Not sure": {
                "headline": "Let's start with a simple, balanced routine.",
                "description": "It's okay if your skin type isn't clear yet. Skin can vary over time, so begin with gentle basics and notice which textures feel comfortable.",
                "look_for": ["A gentle, fragrance-free cleanser", "A simple moisturiser with glycerin or ceramides", "Broad-spectrum SPF 30 or higher sunscreen"],
                "morning": ["Use a gentle cleanser if needed.", "Apply a simple moisturiser.", "Finish with broad-spectrum SPF 30 or higher sunscreen."],
                "evening": ["Cleanse gently to remove sunscreen and daily build-up.", "Apply moisturiser."],
                "avoid_note": "Keep the routine simple while you learn what feels comfortable. Introduce only one new product at a time."
            }
        }
        guidance = skin_guidance.get(profile.skin_type, skin_guidance["Not sure"])
        sensitivity_note = (
            "Because your skin may react easily, favour fragrance-free formulas, check the full ingredient list, and introduce one new product at a time. Stop using a product if it causes discomfort. Ask a healthcare professional about recurring or significant reactions."
            if profile.sensitivity in {"Often reacts", "Sometimes reacts"}
            else "Even if your skin does not usually react, check product labels and introduce new products one at a time."
        )
        if profile.allergies:
            sensitivity_note += " Remember to check every product against any ingredients you personally know you need to avoid."
        summary = {
            "headline": guidance["headline"],
            "description": guidance["description"],
            "look_for": guidance["look_for"],
            "morning": guidance["morning"],
            "evening": guidance["evening"],
            "avoid_note": guidance["avoid_note"],
            "sensitivity_note": sensitivity_note,
            "skin_type": profile.skin_type
        }
        return render_template("skin_summary.html", summary=summary, profile=profile)
    return render_template("skin_survey.html", profile=profile)

@app.get("/skin-survey/skip")
@login_required
def skip_skin_survey():
    profile = SkinProfile.query.filter_by(user_id=current_user.id).first()
    if not profile:
        db.session.add(SkinProfile(
            user_id=current_user.id,
            skin_type="Not sure",
            skin_feel="Not sure",
            sensitivity="Not sure",
            routine_level="Not answered"
        ))
        db.session.commit()
    return redirect(url_for("home"))

@app.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        routines=Routine.query.filter_by(user_id=current_user.id).all(),
        goals=Goal.query.filter_by(user_id=current_user.id).all(),
        latest_entry=JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.created_at.desc()).first(),
        latest_mood=Mood.query.filter_by(user_id=current_user.id).order_by(Mood.created_at.desc()).first()
    )

@app.route("/routines", methods=["GET", "POST"])
@login_required
def routines():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.session.add(Routine(title=title, user_id=current_user.id))
            db.session.commit()
            flash("Routine added.", "success")
        return redirect(url_for("routines"))
    items = Routine.query.filter_by(user_id=current_user.id).order_by(Routine.id.desc()).all()
    return render_template("routines.html", items=items)

@app.post("/routines/<int:item_id>/toggle")
@login_required
def toggle_routine(item_id):
    item = Routine.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    item.done = not item.done
    db.session.commit()
    return redirect(url_for("routines"))

@app.post("/routines/<int:item_id>/delete")
@login_required
def delete_routine(item_id):
    item = Routine.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for("routines"))

@app.route("/journal", methods=["GET", "POST"])
@login_required
def journal():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if title and body:
            db.session.add(JournalEntry(title=title, body=body, user_id=current_user.id))
            db.session.commit()
            flash("Your entry has been saved.", "success")
            return redirect(url_for("journal"))
        flash("Add a title and a few words before saving.", "error")
    entries = JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.created_at.desc()).all()
    return render_template("journal.html", entries=entries)

@app.post("/journal/<int:entry_id>/delete")
@login_required
def delete_entry(entry_id):
    entry = JournalEntry.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    return redirect(url_for("journal"))

@app.route("/mood", methods=["GET", "POST"])
@login_required
def mood():
    if request.method == "POST":
        feeling = request.form.get("feeling", "").strip()
        note = request.form.get("note", "").strip()
        if feeling in {"Happy", "Calm", "Okay", "Tired", "Stressed", "Sad"}:
            db.session.add(Mood(feeling=feeling, note=note[:300], user_id=current_user.id))
            db.session.commit()
            flash("Mood check-in saved.", "success")
            return redirect(url_for("mood"))
    history = Mood.query.filter_by(user_id=current_user.id).order_by(Mood.created_at.desc()).limit(20).all()
    return render_template("mood.html", history=history)

@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.session.add(Goal(title=title, user_id=current_user.id))
            db.session.commit()
            flash("Goal added.", "success")
        return redirect(url_for("goals"))
    items = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.id.desc()).all()
    return render_template("goals.html", items=items)

@app.post("/goals/<int:item_id>/toggle")
@login_required
def toggle_goal(item_id):
    item = Goal.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    item.done = not item.done
    db.session.commit()
    return redirect(url_for("goals"))

@app.post("/goals/<int:item_id>/delete")
@login_required
def delete_goal(item_id):
    item = Goal.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for("goals"))

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            current_user.name = name[:80]
            db.session.commit()
            flash("Profile updated.", "success")
    return render_template("profile.html")

@app.get("/sw.js")
def service_worker():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), "sw.js", mimetype="application/javascript")

@app.get("/health")
def health():
    return jsonify(status="ok", app="LUNELLE")



@app.post("/api/chat")
def beauty_chat():
    """Answer beauty-product questions without exposing the API key to the browser."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return jsonify(error="The AI assistant is not activated yet. The site owner needs to add OPENAI_API_KEY in the hosting environment settings."), 503

    payload = request.get_json(silent=True) or {}
    messages = payload.get("messages", [])
    if not isinstance(messages, list) or not messages:
        return jsonify(error="Please enter a question first."), 400

    safe_messages = []
    for item in messages[-8:]:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            continue
        content = item.get("content", "")
        if isinstance(content, str) and content.strip():
            safe_messages.append({"role": item["role"], "content": content.strip()[:1200]})
    if not safe_messages or safe_messages[-1]["role"] != "user":
        return jsonify(error="Please send a question to continue."), 400

    profile_context = ""
    if current_user.is_authenticated:
        profile = SkinProfile.query.filter_by(user_id=current_user.id).first()
        if profile:
            profile_context = (
                " The signed-in user's optional self-reported preferences are: "
                f"skin type {profile.skin_type}; usual post-cleansing feel {profile.skin_feel}; "
                f"product sensitivity {profile.sensitivity}; interests {profile.interests}; "
                f"known avoidances they entered {profile.allergies}. Treat these as preferences, "
                "not diagnoses. Do not infer anything beyond what they selected."
            )

    instructions = (
        "You are Luna, LUNELLE's careful, friendly beauty-product information assistant. "
        "Explain cosmetics and skincare in clear, age-appropriate language. For a product, cover: "
        "what it is, common uses, key ingredients when known, how to follow the product label, "
        "general precautions, and what claims are uncertain. Never invent ingredients, clinical "
        "proof, prices, stock, seller authenticity, or product links. If product details are unclear, "
        "say so and ask for the exact product name or a photo/ingredient list (do not request personal photos). "
        "Do not diagnose skin conditions or prescribe treatments. Avoid personalized medical or "
        "appearance advice; encourage a qualified healthcare professional for persistent irritation, "
        "allergies, acne concerns, or medication interactions. Mention patch testing and sunscreen "
        "where relevant, without guaranteeing outcomes. Do not recommend harsh DIY treatments or "
        "unsafe cosmetic procedures. Be neutral about appearance and never imply someone needs a product. "
        "When discussing where to buy, say that retailer search links are provided separately and "
        "availability, price and authenticity must be checked with the seller. Keep answers organized "
        "with short headings and practical, non-prescriptive guidance."
    )

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-6.3-astra"),
            instructions=instructions + profile_context + " Always respond in English, regardless of any language field in the request.",
            tools=[{"type": "web_search"}],
            input=safe_messages,
            max_output_tokens=850
        )
        answer = (response.output_text or "").strip()
        if not answer:
            answer = "I couldn't prepare an answer just now. Please try asking in a different way."
        last_question = safe_messages[-1]["content"]
        # Keep retailer searches focused on the product named in discovery prompts.
        import re
        product_match = re.search(r"(?:research this beauty product or ingredient|about)\s*:\s*([^.!?]+)", last_question, re.IGNORECASE)
        retailer_query = product_match.group(1).strip() if product_match else last_question[:100]
        search_term = quote_plus(retailer_query[:100])
        retailers = [
            {"name": "Nykaa", "url": "https://www.nykaa.com/search/result/?q=" + search_term},
            {"name": "Tira", "url": "https://www.tirabeauty.com/search?q=" + search_term},
            {"name": "Amazon India", "url": "https://www.amazon.in/s?k=" + search_term},
            {"name": "Myntra", "url": "https://www.myntra.com/" + search_term.replace("+", "%20")}
        ]
        return jsonify(answer=answer, retailers=retailers)
    except Exception:
        app.logger.exception("Beauty assistant request failed")
        return jsonify(error="The assistant is temporarily unavailable. Please try again in a moment."), 502

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("LUNELLE database tables created.")

# Create missing tables when the app starts (including under Gunicorn on Render).
# Existing tables and user data are left untouched.
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
