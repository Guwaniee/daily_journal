from flask import Flask, render_template, redirect, url_for, request, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import timedelta
from models import db, User, Note

app = Flask(__name__)

# --- Config ---
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///journal.db"
app.config["SECRET_KEY"] = "change-me-session-secret"
app.config["JWT_SECRET_KEY"] = "change-me-jwt-secret"
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)

# --- Init extensions ---
db.init_app(app)
jwt = JWTManager(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ✅ Flask 3–safe table creation (no @before_first_request)
with app.app_context():
    db.create_all()

# ---------------- Views ----------------
@app.route("/")
@login_required
def home():
    notes = (
        Note.query.filter_by(user_id=current_user.id)
        .order_by(Note.updated_at.desc())
        .all()
    )
    return render_template("index.html", notes=notes)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        pwd = request.form["password"]
        if not email or not pwd:
            flash("Email and password required.")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for("register"))
        user = User(email=email, password=generate_password_hash(pwd))
        db.session.add(user)
        db.session.commit()
        flash("Account created. Please log in.")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        pwd = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, pwd):
            login_user(user)
            return redirect(url_for("home"))
        flash("Invalid credentials.")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/add", methods=["POST"])
@login_required
def add():
    text = request.form.get("note", "").strip()
    if text:
        note = Note(text=text, user_id=current_user.id)
        db.session.add(note)
        db.session.commit()
    return redirect(url_for("home"))

@app.route("/delete/<int:id>")
@login_required
def delete(id):
    note = Note.query.get_or_404(id)
    if note.user_id != current_user.id:
        flash("Unauthorized.")
    else:
        db.session.delete(note)
        db.session.commit()
    return redirect(url_for("home"))

# ---------------- JSON API ----------------
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    pwd = data.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if user and check_password_hash(user.password, pwd):
        token = create_access_token(identity=user.id)
        return jsonify({"access_token": token}), 200
    return jsonify({"error": "Invalid credentials"}), 401

@app.route("/api/notes", methods=["GET", "POST"])
@jwt_required()
def api_notes():
    user_id = get_jwt_identity()
    if request.method == "POST":
        data = request.get_json() or {}
        text = (data.get("text") or "").strip()
        if not text:
            return jsonify({"error": "text required"}), 400
        note = Note(text=text, user_id=user_id)
        db.session.add(note)
        db.session.commit()
        return jsonify({"id": note.id, "text": note.text}), 201
    notes = (
        Note.query.filter_by(user_id=user_id)
        .order_by(Note.updated_at.desc())
        .all()
    )
    return jsonify(
        [{"id": n.id, "text": n.text, "created_at": n.created_at.isoformat()} for n in notes]
    ), 200

if __name__ == "__main__":
    app.run(debug=True)
