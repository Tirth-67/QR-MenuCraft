"""Authentication, session management, and business registration for MenuCraft."""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from database import BUSINESS_TYPES, generate_unique_slug, get_db

auth_bp = Blueprint("auth", __name__)
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to access your restaurant dashboard."
login_manager.login_message_category = "warning"

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User(UserMixin):
    """Authenticated business owner model for Flask-Login."""

    def __init__(self, row) -> None:
        self.id = row["id"]
        self.owner_name = row["owner_name"]
        self.email = row["email"]
        self.business_type = row["business_type"]
        self.created_at = row["created_at"]


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    """Reload a user from SQLite given their session user ID."""
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return None
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    return User(row) if row else None


def _is_safe_url(target: str | None) -> bool:
    """Verify redirect target stays on the same host."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle business owner account registration and initial restaurant setup."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form_data = {
        "owner_name": "",
        "business_name": "",
        "email": "",
        "business_type": "Restaurant",
    }

    if request.method == "POST":
        owner_name = request.form.get("owner_name", "").strip()
        business_name = request.form.get("business_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        business_type = request.form.get("business_type", "Restaurant").strip()

        form_data = {
            "owner_name": owner_name,
            "business_name": business_name,
            "email": email,
            "business_type": business_type,
        }

        errors: list[str] = []
        if len(owner_name) < 2:
            errors.append("Owner name must be at least 2 characters.")
        if len(business_name) < 2:
            errors.append("Business name must be at least 2 characters.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if business_type not in BUSINESS_TYPES:
            errors.append("Please select a valid business type.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Password and confirm password do not match.")

        db = get_db()
        if not errors:
            existing = db.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if existing is not None:
                errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "register.html",
                business_types=BUSINESS_TYPES,
                form_data=form_data,
            ), 400

        password_hash = generate_password_hash(password)
        slug = generate_unique_slug(db, business_name)

        cursor = db.execute(
            """
            INSERT INTO users (owner_name, email, password_hash, business_type)
            VALUES (?, ?, ?, ?)
            """,
            (owner_name, email, password_hash, business_type),
        )
        user_id = cursor.lastrowid
        db.execute(
            """
            INSERT INTO restaurants (
                user_id, name, slug, business_category, is_open
            )
            VALUES (?, ?, ?, ?, 1)
            """,
            (user_id, business_name, slug, business_type),
        )
        db.commit()

        flash(
            f"Account created for {business_name}. Please log in to customize your menu and QR code.",
            "success",
        )
        return redirect(url_for("auth.login"))

    return render_template(
        "register.html",
        business_types=BUSINESS_TYPES,
        form_data=form_data,
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a business owner and establish a session."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    email_value = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        email_value = email

        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("login.html", email_value=email_value), 400

        db = get_db()
        row = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        if row is None or not check_password_hash(row["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", email_value=email_value), 401

        login_user(User(row), remember=remember)
        flash(f"Welcome back, {row['owner_name']}!", "success")

        next_page = request.args.get("next") or request.form.get("next")
        if next_page and _is_safe_url(next_page):
            return redirect(next_page)
        return redirect(url_for("dashboard"))

    return render_template("login.html", email_value=email_value)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """End the current business owner's session."""
    if current_user.is_authenticated:
        logout_user()
        flash("You have been logged out securely.", "info")
    return redirect(url_for("auth.login"))

