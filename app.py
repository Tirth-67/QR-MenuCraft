"""MenuCraft — Smart Digital Menu & Ordering Platform."""

from __future__ import annotations

import os
import re
import secrets
import shutil
import uuid
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from flask_wtf.csrf import CSRFError, CSRFProtect, generate_csrf
from werkzeug.security import check_password_hash, generate_password_hash

from assistant import assistant_bp
from auth import EMAIL_RE, auth_bp, login_manager
from cuisine_catalog import (
    CUISINE_LIST,
    WORLD_DISHES,
    get_dish_by_id,
    get_recommended_dishes,
)
from database import (
    BUSINESS_TYPES,
    CURRENCY_OPTIONS,
    ORDER_STATUSES,
    ORDER_TYPES,
    close_db,
    generate_unique_slug,
    get_dashboard_stats,
    get_db,
    get_restaurant_by_slug,
    get_restaurant_by_user,
    init_db,
    slugify,
)
from qr_service import build_public_menu_url, generate_restaurant_qr
from utils import (
    build_whatsapp_order_url,
    delete_uploaded_file,
    generate_order_ref,
    save_validated_image,
)

csrf = CSRFProtect()


def _load_or_create_secret_key(instance_path: str) -> str:
    """Load SECRET_KEY from environment or persist a local dev key inside instance/."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    os.makedirs(instance_path, exist_ok=True)
    key_file = Path(instance_path) / ".secret_key"
    if key_file.is_file():
        stored = key_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(32)
    key_file.write_text(generated, encoding="utf-8")
    return generated


def _resolve_base_url() -> str:
    """Resolve public BASE_URL from env or Vercel deployment environment variables."""
    if os.environ.get("BASE_URL"):
        return os.environ["BASE_URL"].strip().rstrip("/")
    if os.environ.get("VERCEL_PROJECT_PRODUCTION_URL"):
        return f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL'].strip()}"
    if os.environ.get("VERCEL_URL"):
        return f"https://{os.environ['VERCEL_URL'].strip()}"
    return "http://127.0.0.1:5000"


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    is_vercel = bool(os.environ.get("VERCEL"))

    if is_vercel and not test_config:
        secret_dir = "/tmp"
        db_path = "/tmp/menucraft.db"
        upload_folder = "/tmp/uploads"
        qr_folder = "/tmp/generated_qr"
    else:
        os.makedirs(app.instance_path, exist_ok=True)
        secret_dir = app.instance_path
        db_path = os.path.join(app.instance_path, "menucraft.db")
        upload_folder = os.path.join(app.root_path, "static", "uploads")
        qr_folder = os.path.join(app.root_path, "static", "generated_qr")

    app.config.from_mapping(
        SECRET_KEY=_load_or_create_secret_key(secret_dir),
        DATABASE=db_path,
        BASE_URL=_resolve_base_url(),
        UPLOAD_FOLDER=upload_folder,
        QR_FOLDER=qr_folder,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=is_vercel,
        SESSION_COOKIE_SAMESITE="Lax",
        WTF_CSRF_TIME_LIMIT=86400,
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["QR_FOLDER"], exist_ok=True)

    init_db(app.config["DATABASE"])

    csrf.init_app(app)
    csrf.exempt(assistant_bp)
    login_manager.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(assistant_bp)
    app.teardown_appcontext(close_db)

    def require_restaurant(view_func):
        """Ensure the authenticated business owner has an associated restaurant record."""

        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            db = get_db()
            restaurant = get_restaurant_by_user(db, current_user.id)
            if restaurant is None:
                slug = generate_unique_slug(db, f"{current_user.owner_name}-kitchen")
                db.execute(
                    """
                    INSERT INTO restaurants (user_id, name, slug, business_category, is_open)
                    VALUES (?, ?, ?, ?, 1)
                    """,
                    (
                        current_user.id,
                        f"{current_user.owner_name}'s Kitchen",
                        slug,
                        current_user.business_type,
                    ),
                )
                db.commit()
                restaurant = get_restaurant_by_user(db, current_user.id)
            return view_func(restaurant, *args, **kwargs)

        return wrapped

    def _ensure_qr_exists(restaurant) -> tuple[str, str]:
        """Generate QR PNG if missing on disk and return (qr_filename, menu_url)."""
        db = get_db()
        qr_filename = restaurant["qr_filename"] or ""
        qr_path = Path(app.config["QR_FOLDER"]) / Path(qr_filename).name if qr_filename else None
        base_url = app.config["BASE_URL"]
        menu_url = build_public_menu_url(base_url, restaurant["slug"])

        if not qr_filename or qr_path is None or not qr_path.is_file():
            qr_filename, menu_url = generate_restaurant_qr(
                restaurant_name=restaurant["name"],
                slug=restaurant["slug"],
                base_url=base_url,
                output_dir=app.config["QR_FOLDER"],
                previous_filename="",
            )
            db.execute(
                "UPDATE restaurants SET qr_filename = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (qr_filename, restaurant["id"]),
            )
            db.commit()
        return qr_filename, menu_url

    @app.route("/media/uploads/<path:filename>")
    def serve_upload(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], Path(filename).name)

    @app.route("/media/qr/<path:filename>")
    def serve_qr(filename: str):
        return send_from_directory(app.config["QR_FOLDER"], Path(filename).name)

    @app.route("/api/csrf-token")
    def get_csrf_token():
        return jsonify({"csrf_token": generate_csrf()})

    # ------------------------------------------------------------------
    # Public Marketing Landing Page & World Cuisines Showcase
    # ------------------------------------------------------------------
    @app.route("/")
    def landing():
        showcase_ids = [
            "indian-paneer-butter-masala",
            "indian-chicken-biryani",
            "indian-masala-dosa",
            "indian-butter-chicken",
            "italian-margherita-pizza",
            "japanese-chicken-ramen",
            "mexican-veggie-tacos",
            "korean-fried-chicken",
        ]
        showcase_dishes = [d for d in (get_dish_by_id(sid) for sid in showcase_ids) if d]
        return render_template(
            "landing.html",
            showcase_dishes=showcase_dishes,
            cuisines_count=len(CUISINE_LIST),
            total_world_dishes=len(WORLD_DISHES),
        )

    @app.route("/explore-foods")
    def explore_foods():
        cuisine = request.args.get("cuisine", "All").strip()
        dietary = request.args.get("dietary", "").strip()
        recommended_only = request.args.get("recommended", "") == "1"
        search_q = request.args.get("q", "").strip().lower()

        dishes = get_recommended_dishes(
            cuisine=cuisine,
            dietary=dietary,
            recommended_only=recommended_only,
        )
        if search_q:
            dishes = [
                d
                for d in dishes
                if search_q in d["name"].lower()
                or search_q in d["cuisine"].lower()
                or search_q in d["description"].lower()
            ]

        owner_restaurant = None
        if current_user.is_authenticated:
            owner_restaurant = get_restaurant_by_user(get_db(), current_user.id)

        return render_template(
            "explore_foods.html",
            dishes=dishes,
            cuisines=CUISINE_LIST,
            filters={
                "cuisine": cuisine,
                "dietary": dietary,
                "recommended": recommended_only,
                "q": request.args.get("q", "").strip(),
            },
            restaurant=owner_restaurant,
        )

    # ------------------------------------------------------------------
    # Business Owner Dashboard: Overview
    # ------------------------------------------------------------------
    @app.route("/dashboard")
    @require_restaurant
    def dashboard(restaurant):
        db = get_db()
        stats = get_dashboard_stats(db, restaurant["id"])
        menu_url = build_public_menu_url(app.config["BASE_URL"], restaurant["slug"])

        checklist = [
            {
                "label": "Add restaurant description & address",
                "done": bool(restaurant["description"].strip() and restaurant["address"].strip()),
                "url": url_for("restaurant_settings"),
            },
            {
                "label": "Set WhatsApp order number",
                "done": bool(restaurant["whatsapp_number"].strip()),
                "url": url_for("restaurant_settings"),
            },
            {
                "label": "Create at least one menu category",
                "done": stats["total_categories"] > 0,
                "url": url_for("categories"),
            },
            {
                "label": "Add menu items for customers",
                "done": stats["total_items"] > 0,
                "url": url_for("menu_items"),
            },
        ]
        completed_steps = sum(1 for item in checklist if item["done"])

        return render_template(
            "dashboard.html",
            restaurant=restaurant,
            stats=stats,
            menu_url=menu_url,
            checklist=checklist,
            completed_steps=completed_steps,
            active_nav="overview",
        )

    # ------------------------------------------------------------------
    # Restaurant Profile Management
    # ------------------------------------------------------------------
    @app.route("/dashboard/restaurant", methods=["GET", "POST"])
    @require_restaurant
    def restaurant_settings(restaurant):
        db = get_db()

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            raw_slug = request.form.get("slug", "").strip()
            description = request.form.get("description", "").strip()
            address = request.form.get("address", "").strip()
            contact_number = request.form.get("contact_number", "").strip()
            whatsapp_number = request.form.get("whatsapp_number", "").strip()
            opening_hours = request.form.get("opening_hours", "").strip()
            business_category = request.form.get("business_category", "Restaurant").strip()
            currency_symbol = request.form.get("currency_symbol", "₹").strip()
            is_open = 1 if request.form.get("is_open") == "on" else 0
            remove_logo = request.form.get("remove_logo") == "on"

            errors: list[str] = []
            if len(name) < 2:
                errors.append("Restaurant name must be at least 2 characters.")
            if business_category not in BUSINESS_TYPES:
                errors.append("Please choose a valid business category.")
            if currency_symbol not in {c[0] for c in CURRENCY_OPTIONS}:
                currency_symbol = "₹"

            if whatsapp_number:
                digits = re.sub(r"\D+", "", whatsapp_number)
                if len(digits) < 8 or len(digits) > 15:
                    errors.append(
                        "WhatsApp number should include country code (8 to 15 digits, e.g. +919876543210)."
                    )

            desired_slug = slugify(raw_slug or name)
            new_slug = generate_unique_slug(
                db, desired_slug, exclude_restaurant_id=restaurant["id"]
            )

            logo_filename = restaurant["logo_filename"]
            if remove_logo and logo_filename:
                delete_uploaded_file(app.config["UPLOAD_FOLDER"], logo_filename)
                logo_filename = ""

            uploaded_logo = request.files.get("logo")
            if uploaded_logo and uploaded_logo.filename:
                saved_logo, upload_err = save_validated_image(
                    uploaded_logo,
                    app.config["UPLOAD_FOLDER"],
                    prefix=f"logo_{restaurant['id']}",
                    previous_filename=logo_filename,
                )
                if upload_err:
                    errors.append(upload_err)
                elif saved_logo:
                    logo_filename = saved_logo

            if errors:
                for err in errors:
                    flash(err, "error")
                return render_template(
                    "restaurant_settings.html",
                    restaurant=restaurant,
                    business_types=BUSINESS_TYPES,
                    currency_options=CURRENCY_OPTIONS,
                    menu_url=build_public_menu_url(app.config["BASE_URL"], restaurant["slug"]),
                    active_nav="restaurant",
                ), 400

            slug_changed = new_slug != restaurant["slug"]
            qr_filename = restaurant["qr_filename"]
            if slug_changed or not qr_filename:
                qr_filename, _ = generate_restaurant_qr(
                    restaurant_name=name,
                    slug=new_slug,
                    base_url=app.config["BASE_URL"],
                    output_dir=app.config["QR_FOLDER"],
                    previous_filename=qr_filename,
                )

            db.execute(
                """
                UPDATE restaurants
                SET name = ?, slug = ?, description = ?, logo_filename = ?,
                    address = ?, contact_number = ?, whatsapp_number = ?,
                    opening_hours = ?, business_category = ?, currency_symbol = ?,
                    is_open = ?, qr_filename = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
                """,
                (
                    name,
                    new_slug,
                    description,
                    logo_filename,
                    address,
                    contact_number,
                    whatsapp_number,
                    opening_hours,
                    business_category,
                    currency_symbol,
                    is_open,
                    qr_filename,
                    restaurant["id"],
                    current_user.id,
                ),
            )
            db.commit()

            if slug_changed:
                flash(
                    f"Restaurant profile updated! Public URL changed to /menu/{new_slug} and QR code was regenerated.",
                    "success",
                )
            else:
                flash("Restaurant profile updated successfully.", "success")
            return redirect(url_for("restaurant_settings"))

        return render_template(
            "restaurant_settings.html",
            restaurant=restaurant,
            business_types=BUSINESS_TYPES,
            currency_options=CURRENCY_OPTIONS,
            menu_url=build_public_menu_url(app.config["BASE_URL"], restaurant["slug"]),
            active_nav="restaurant",
        )

    # ------------------------------------------------------------------
    # Menu Category Management
    # ------------------------------------------------------------------
    @app.route("/dashboard/categories")
    @require_restaurant
    def categories(restaurant):
        db = get_db()
        category_rows = db.execute(
            """
            SELECT c.*, COUNT(mi.id) AS item_count
            FROM categories c
            LEFT JOIN menu_items mi ON mi.category_id = c.id
            WHERE c.restaurant_id = ?
            GROUP BY c.id
            ORDER BY c.display_order ASC, c.id ASC
            """,
            (restaurant["id"],),
        ).fetchall()

        return render_template(
            "categories.html",
            restaurant=restaurant,
            categories=category_rows,
            active_nav="categories",
        )

    @app.route("/dashboard/categories/create", methods=["POST"])
    @require_restaurant
    def create_category(restaurant):
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        raw_order = request.form.get("display_order", "0").strip()
        is_active = 1 if request.form.get("is_active") == "on" else 0

        if len(name) < 2:
            flash("Category name must be at least 2 characters.", "error")
            return redirect(url_for("categories"))

        try:
            display_order = max(0, int(raw_order or 0))
        except ValueError:
            display_order = 0

        db = get_db()
        db.execute(
            """
            INSERT INTO categories (restaurant_id, name, description, display_order, is_active)
            VALUES (?, ?, ?, ?, ?)
            """,
            (restaurant["id"], name, description, display_order, is_active),
        )
        db.commit()
        flash(f"Category '{name}' created.", "success")
        return redirect(url_for("categories"))

    @app.route("/dashboard/categories/<int:category_id>/edit", methods=["POST"])
    @require_restaurant
    def edit_category(restaurant, category_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT * FROM categories WHERE id = ? AND restaurant_id = ?",
            (category_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        raw_order = request.form.get("display_order", "0").strip()
        is_active = 1 if request.form.get("is_active") == "on" else 0

        if len(name) < 2:
            flash("Category name must be at least 2 characters.", "error")
            return redirect(url_for("categories"))

        try:
            display_order = max(0, int(raw_order or 0))
        except ValueError:
            display_order = existing["display_order"]

        db.execute(
            """
            UPDATE categories
            SET name = ?, description = ?, display_order = ?, is_active = ?
            WHERE id = ? AND restaurant_id = ?
            """,
            (name, description, display_order, is_active, category_id, restaurant["id"]),
        )
        db.commit()
        flash(f"Category '{name}' updated.", "success")
        return redirect(url_for("categories"))

    @app.route("/dashboard/categories/<int:category_id>/toggle", methods=["POST"])
    @require_restaurant
    def toggle_category(restaurant, category_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT id, name, is_active FROM categories WHERE id = ? AND restaurant_id = ?",
            (category_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        new_state = 0 if existing["is_active"] else 1
        db.execute(
            "UPDATE categories SET is_active = ? WHERE id = ? AND restaurant_id = ?",
            (new_state, category_id, restaurant["id"]),
        )
        db.commit()
        label = "activated" if new_state else "deactivated"
        flash(f"Category '{existing['name']}' {label}.", "info")
        return redirect(url_for("categories"))

    @app.route("/dashboard/categories/<int:category_id>/delete", methods=["POST"])
    @require_restaurant
    def delete_category(restaurant, category_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT id, name FROM categories WHERE id = ? AND restaurant_id = ?",
            (category_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        item_images = db.execute(
            "SELECT image_filename FROM menu_items WHERE category_id = ? AND restaurant_id = ?",
            (category_id, restaurant["id"]),
        ).fetchall()
        for row in item_images:
            if row["image_filename"]:
                delete_uploaded_file(app.config["UPLOAD_FOLDER"], row["image_filename"])

        db.execute(
            "DELETE FROM categories WHERE id = ? AND restaurant_id = ?",
            (category_id, restaurant["id"]),
        )
        db.commit()
        flash(f"Category '{existing['name']}' deleted.", "info")
        return redirect(url_for("categories"))

    # ------------------------------------------------------------------
    # Menu Item Management
    # ------------------------------------------------------------------
    @app.route("/dashboard/menu")
    @require_restaurant
    def menu_items(restaurant):
        db = get_db()
        search_q = request.args.get("q", "").strip()
        category_filter = request.args.get("category_id", "").strip()
        dietary_filter = request.args.get("dietary", "").strip()
        availability_filter = request.args.get("availability", "").strip()

        category_rows = db.execute(
            """
            SELECT * FROM categories
            WHERE restaurant_id = ?
            ORDER BY display_order ASC, id ASC
            """,
            (restaurant["id"],),
        ).fetchall()

        query = """
            SELECT mi.*, c.name AS category_name
            FROM menu_items mi
            JOIN categories c ON c.id = mi.category_id
            WHERE mi.restaurant_id = ?
        """
        params: list = [restaurant["id"]]

        if search_q:
            query += " AND (LOWER(mi.name) LIKE ? OR LOWER(mi.description) LIKE ?)"
            like_q = f"%{search_q.lower()}%"
            params.extend([like_q, like_q])
        if category_filter.isdigit():
            query += " AND mi.category_id = ?"
            params.append(int(category_filter))
        if dietary_filter in ("veg", "non_veg"):
            query += " AND mi.dietary_type = ?"
            params.append(dietary_filter)
        if availability_filter == "available":
            query += " AND mi.is_available = 1"
        elif availability_filter == "unavailable":
            query += " AND mi.is_available = 0"

        query += " ORDER BY c.display_order ASC, mi.is_featured DESC, mi.id DESC"
        items = db.execute(query, params).fetchall()

        return render_template(
            "menu_items.html",
            restaurant=restaurant,
            categories=category_rows,
            items=items,
            filters={
                "q": search_q,
                "category_id": category_filter,
                "dietary": dietary_filter,
                "availability": availability_filter,
            },
            active_nav="menu",
        )

    def _import_dish_into_restaurant(db, restaurant_id: int, dish: dict) -> bool:
        """Import a recommended world dish and copy its local food photo safely."""
        existing_item = db.execute(
            "SELECT id FROM menu_items WHERE restaurant_id = ? AND LOWER(name) = LOWER(?)",
            (restaurant_id, dish["name"]),
        ).fetchone()
        if existing_item is not None:
            return False

        cat_name = dish["category"]
        cat_row = db.execute(
            "SELECT id FROM categories WHERE restaurant_id = ? AND LOWER(name) = LOWER(?)",
            (restaurant_id, cat_name),
        ).fetchone()
        if cat_row is None:
            max_order_row = db.execute(
                "SELECT COALESCE(MAX(display_order), -1) AS max_order FROM categories WHERE restaurant_id = ?",
                (restaurant_id,),
            ).fetchone()
            next_order = (max_order_row["max_order"] if max_order_row else -1) + 1
            cat_cursor = db.execute(
                """
                INSERT INTO categories (restaurant_id, name, description, display_order, is_active)
                VALUES (?, ?, ?, ?, 1)
                """,
                (restaurant_id, cat_name, f"Curated {cat_name} selections", next_order),
            )
            category_id = cat_cursor.lastrowid
        else:
            category_id = cat_row["id"]

        image_filename = ""
        src_image = Path(app.root_path) / "static" / "images" / "foods" / dish["image"]
        if src_image.is_file():
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            ext = src_image.suffix.lower() or ".jpg"
            copied_name = f"item_{restaurant_id}_{uuid.uuid4().hex[:10]}{ext}"
            shutil.copy2(src_image, Path(app.config["UPLOAD_FOLDER"]) / copied_name)
            image_filename = copied_name

        db.execute(
            """
            INSERT INTO menu_items (
                restaurant_id, category_id, name, description, price,
                image_filename, dietary_type, is_available, is_featured
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                restaurant_id,
                category_id,
                dish["name"],
                dish["description"],
                dish["price"],
                image_filename,
                dish["dietary_type"],
                1 if dish.get("is_recommended") else 0,
            ),
        )
        return True

    @app.route("/dashboard/menu/import-recommended", methods=["POST"])
    @require_restaurant
    def import_recommended_dish(restaurant):
        dish_id = request.form.get("dish_id", "").strip()
        dish = get_dish_by_id(dish_id)
        if dish is None:
            flash("Selected recommended dish was not found.", "error")
            return redirect(request.referrer or url_for("explore_foods"))

        db = get_db()
        added = _import_dish_into_restaurant(db, restaurant["id"], dish)
        db.commit()

        if added:
            flash(
                f"Added '{dish['name']}' ({dish['cuisine']} · {'Veg' if dish['dietary_type'] == 'veg' else 'Non-Veg'}) to your menu!",
                "success",
            )
        else:
            flash(f"'{dish['name']}' is already on your menu.", "info")

        next_url = request.form.get("next", "")
        if next_url == "menu":
            return redirect(url_for("menu_items"))
        return redirect(request.referrer or url_for("explore_foods"))

    @app.route("/dashboard/menu/import-pack", methods=["POST"])
    @require_restaurant
    def import_cuisine_pack(restaurant):
        pack = request.form.get("pack", "indian").strip().lower()
        if pack == "indian":
            selected = [d for d in WORLD_DISHES if d["cuisine"] == "Indian"]
            pack_label = "Indian Veg & Non-Veg Starter Pack"
        elif pack == "world_veg":
            selected = [d for d in WORLD_DISHES if d["dietary_type"] == "veg" and d.get("is_recommended")][:8]
            pack_label = "Global Vegetarian Favorites Pack"
        else:
            selected = [d for d in WORLD_DISHES if d.get("is_recommended")][:10]
            pack_label = "World Cuisines Veg & Non-Veg Pack"

        db = get_db()
        added_count = 0
        for dish in selected:
            if _import_dish_into_restaurant(db, restaurant["id"], dish):
                added_count += 1
        db.commit()

        if added_count > 0:
            flash(f"Imported {added_count} dish(es) from '{pack_label}' with photos!", "success")
        else:
            flash(f"All dishes from '{pack_label}' are already on your menu.", "info")
        return redirect(url_for("menu_items"))

    @app.route("/dashboard/menu/create", methods=["POST"])
    @require_restaurant
    def create_menu_item(restaurant):
        db = get_db()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        raw_price = request.form.get("price", "").strip()
        raw_category_id = request.form.get("category_id", "").strip()
        dietary_type = request.form.get("dietary_type", "veg").strip()
        is_available = 1 if request.form.get("is_available") == "on" else 0
        is_featured = 1 if request.form.get("is_featured") == "on" else 0

        errors: list[str] = []
        if len(name) < 2:
            errors.append("Item name must be at least 2 characters.")

        try:
            price = round(float(raw_price), 2)
            if price <= 0:
                errors.append("Price must be greater than zero.")
        except ValueError:
            price = 0.0
            errors.append("Please enter a valid numeric price.")

        if not raw_category_id.isdigit():
            errors.append("Please select a category.")
            category_id = 0
        else:
            category_id = int(raw_category_id)
            cat_row = db.execute(
                "SELECT id FROM categories WHERE id = ? AND restaurant_id = ?",
                (category_id, restaurant["id"]),
            ).fetchone()
            if cat_row is None:
                errors.append("Selected category was not found.")

        if dietary_type not in ("veg", "non_veg"):
            dietary_type = "veg"

        image_filename = ""
        uploaded_img = request.files.get("image")
        if uploaded_img and uploaded_img.filename:
            saved_img, upload_err = save_validated_image(
                uploaded_img,
                app.config["UPLOAD_FOLDER"],
                prefix=f"item_{restaurant['id']}",
            )
            if upload_err:
                errors.append(upload_err)
            elif saved_img:
                image_filename = saved_img

        if errors:
            if image_filename:
                delete_uploaded_file(app.config["UPLOAD_FOLDER"], image_filename)
            for err in errors:
                flash(err, "error")
            return redirect(url_for("menu_items"))

        db.execute(
            """
            INSERT INTO menu_items (
                restaurant_id, category_id, name, description, price,
                image_filename, dietary_type, is_available, is_featured
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                restaurant["id"],
                category_id,
                name,
                description,
                price,
                image_filename,
                dietary_type,
                is_available,
                is_featured,
            ),
        )
        db.commit()
        flash(f"Menu item '{name}' added.", "success")
        return redirect(url_for("menu_items"))

    @app.route("/dashboard/menu/<int:item_id>/edit", methods=["POST"])
    @require_restaurant
    def edit_menu_item(restaurant, item_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT * FROM menu_items WHERE id = ? AND restaurant_id = ?",
            (item_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        raw_price = request.form.get("price", "").strip()
        raw_category_id = request.form.get("category_id", "").strip()
        dietary_type = request.form.get("dietary_type", "veg").strip()
        is_available = 1 if request.form.get("is_available") == "on" else 0
        is_featured = 1 if request.form.get("is_featured") == "on" else 0
        remove_image = request.form.get("remove_image") == "on"

        errors: list[str] = []
        if len(name) < 2:
            errors.append("Item name must be at least 2 characters.")

        try:
            price = round(float(raw_price), 2)
            if price <= 0:
                errors.append("Price must be greater than zero.")
        except ValueError:
            price = existing["price"]
            errors.append("Please enter a valid numeric price.")

        if not raw_category_id.isdigit():
            errors.append("Please select a valid category.")
            category_id = existing["category_id"]
        else:
            category_id = int(raw_category_id)
            cat_row = db.execute(
                "SELECT id FROM categories WHERE id = ? AND restaurant_id = ?",
                (category_id, restaurant["id"]),
            ).fetchone()
            if cat_row is None:
                errors.append("Selected category does not belong to your restaurant.")

        if dietary_type not in ("veg", "non_veg"):
            dietary_type = "veg"

        image_filename = existing["image_filename"]
        if remove_image and image_filename:
            delete_uploaded_file(app.config["UPLOAD_FOLDER"], image_filename)
            image_filename = ""

        uploaded_img = request.files.get("image")
        if uploaded_img and uploaded_img.filename:
            saved_img, upload_err = save_validated_image(
                uploaded_img,
                app.config["UPLOAD_FOLDER"],
                prefix=f"item_{restaurant['id']}",
                previous_filename=image_filename,
            )
            if upload_err:
                errors.append(upload_err)
            elif saved_img:
                image_filename = saved_img

        if errors:
            for err in errors:
                flash(err, "error")
            return redirect(url_for("menu_items"))

        db.execute(
            """
            UPDATE menu_items
            SET category_id = ?, name = ?, description = ?, price = ?,
                image_filename = ?, dietary_type = ?, is_available = ?,
                is_featured = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND restaurant_id = ?
            """,
            (
                category_id,
                name,
                description,
                price,
                image_filename,
                dietary_type,
                is_available,
                is_featured,
                item_id,
                restaurant["id"],
            ),
        )
        db.commit()
        flash(f"Menu item '{name}' updated.", "success")
        return redirect(url_for("menu_items"))

    @app.route("/dashboard/menu/<int:item_id>/toggle-availability", methods=["POST"])
    @require_restaurant
    def toggle_menu_item_availability(restaurant, item_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT id, name, is_available FROM menu_items WHERE id = ? AND restaurant_id = ?",
            (item_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        new_state = 0 if existing["is_available"] else 1
        db.execute(
            "UPDATE menu_items SET is_available = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND restaurant_id = ?",
            (new_state, item_id, restaurant["id"]),
        )
        db.commit()
        status_label = "available" if new_state else "unavailable"
        flash(f"'{existing['name']}' marked as {status_label}.", "info")
        return redirect(url_for("menu_items"))

    @app.route("/dashboard/menu/<int:item_id>/toggle-featured", methods=["POST"])
    @require_restaurant
    def toggle_menu_item_featured(restaurant, item_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT id, name, is_featured FROM menu_items WHERE id = ? AND restaurant_id = ?",
            (item_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        new_state = 0 if existing["is_featured"] else 1
        db.execute(
            "UPDATE menu_items SET is_featured = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND restaurant_id = ?",
            (new_state, item_id, restaurant["id"]),
        )
        db.commit()
        msg = "added to Featured" if new_state else "removed from Featured"
        flash(f"'{existing['name']}' {msg}.", "info")
        return redirect(url_for("menu_items"))

    @app.route("/dashboard/menu/<int:item_id>/delete", methods=["POST"])
    @require_restaurant
    def delete_menu_item(restaurant, item_id: int):
        db = get_db()
        existing = db.execute(
            "SELECT id, name, image_filename FROM menu_items WHERE id = ? AND restaurant_id = ?",
            (item_id, restaurant["id"]),
        ).fetchone()
        if existing is None:
            abort(404)

        if existing["image_filename"]:
            delete_uploaded_file(app.config["UPLOAD_FOLDER"], existing["image_filename"])

        db.execute(
            "DELETE FROM menu_items WHERE id = ? AND restaurant_id = ?",
            (item_id, restaurant["id"]),
        )
        db.commit()
        flash(f"Menu item '{existing['name']}' deleted.", "info")
        return redirect(url_for("menu_items"))

    # ------------------------------------------------------------------
    # Orders Management
    # ------------------------------------------------------------------
    @app.route("/dashboard/orders")
    @require_restaurant
    def orders(restaurant):
        db = get_db()
        status_filter = request.args.get("status", "").strip()
        type_filter = request.args.get("order_type", "").strip()
        date_filter = request.args.get("date", "").strip()
        search_q = request.args.get("q", "").strip()

        query = "SELECT * FROM orders WHERE restaurant_id = ?"
        params: list = [restaurant["id"]]

        if status_filter in ORDER_STATUSES:
            query += " AND status = ?"
            params.append(status_filter)
        if type_filter in ORDER_TYPES:
            query += " AND order_type = ?"
            params.append(type_filter)
        if date_filter:
            query += " AND date(created_at) = ?"
            params.append(date_filter)
        if search_q:
            query += " AND (LOWER(order_ref) LIKE ? OR LOWER(customer_name) LIKE ? OR customer_phone LIKE ?)"
            like_q = f"%{search_q.lower()}%"
            params.extend([like_q, like_q, f"%{search_q}%"])

        query += " ORDER BY datetime(created_at) DESC, id DESC"
        order_rows = db.execute(query, params).fetchall()

        items_by_order: dict[int, list] = {}
        if order_rows:
            order_ids = [row["id"] for row in order_rows]
            placeholders = ",".join("?" for _ in order_ids)
            item_rows = db.execute(
                f"SELECT * FROM order_items WHERE order_id IN ({placeholders}) ORDER BY id ASC",
                order_ids,
            ).fetchall()
            for item in item_rows:
                items_by_order.setdefault(item["order_id"], []).append(item)

        return render_template(
            "orders.html",
            restaurant=restaurant,
            orders=order_rows,
            items_by_order=items_by_order,
            order_statuses=ORDER_STATUSES,
            order_types=ORDER_TYPES,
            filters={
                "status": status_filter,
                "order_type": type_filter,
                "date": date_filter,
                "q": search_q,
            },
            active_nav="orders",
        )

    @app.route("/dashboard/orders/<int:order_id>")
    @require_restaurant
    def order_details(restaurant, order_id: int):
        db = get_db()
        order = db.execute(
            "SELECT * FROM orders WHERE id = ? AND restaurant_id = ?",
            (order_id, restaurant["id"]),
        ).fetchone()
        if order is None:
            abort(404)

        items = db.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC",
            (order_id,),
        ).fetchall()

        return render_template(
            "order_details.html",
            restaurant=restaurant,
            order=order,
            items=items,
            order_statuses=ORDER_STATUSES,
            active_nav="orders",
        )

    @app.route("/dashboard/orders/<int:order_id>/status", methods=["POST"])
    @require_restaurant
    def update_order_status(restaurant, order_id: int):
        db = get_db()
        order = db.execute(
            "SELECT id, order_ref FROM orders WHERE id = ? AND restaurant_id = ?",
            (order_id, restaurant["id"]),
        ).fetchone()
        if order is None:
            abort(404)

        new_status = request.form.get("status", "").strip()
        if new_status not in ORDER_STATUSES:
            flash("Invalid order status selected.", "error")
            return redirect(request.referrer or url_for("orders"))

        db.execute(
            "UPDATE orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND restaurant_id = ?",
            (new_status, order_id, restaurant["id"]),
        )
        db.commit()
        flash(f"Order {order['order_ref']} updated to {new_status}.", "success")

        next_target = request.form.get("next", "")
        if next_target == "details":
            return redirect(url_for("order_details", order_id=order_id))
        return redirect(url_for("orders"))

    # ------------------------------------------------------------------
    # QR Code Generation, Download & Printing
    # ------------------------------------------------------------------
    @app.route("/dashboard/qr")
    @require_restaurant
    def qr_code_page(restaurant):
        qr_filename, menu_url = _ensure_qr_exists(restaurant)
        is_localhost = "127.0.0.1" in menu_url or "localhost" in menu_url

        return render_template(
            "qr_code.html",
            restaurant=restaurant,
            qr_filename=qr_filename,
            menu_url=menu_url,
            base_url=app.config["BASE_URL"],
            is_localhost=is_localhost,
            active_nav="qr",
        )

    @app.route("/dashboard/qr/regenerate", methods=["POST"])
    @require_restaurant
    def regenerate_qr(restaurant):
        db = get_db()
        qr_filename, menu_url = generate_restaurant_qr(
            restaurant_name=restaurant["name"],
            slug=restaurant["slug"],
            base_url=app.config["BASE_URL"],
            output_dir=app.config["QR_FOLDER"],
            previous_filename=restaurant["qr_filename"] or "",
        )
        db.execute(
            "UPDATE restaurants SET qr_filename = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (qr_filename, restaurant["id"]),
        )
        db.commit()
        flash(f"QR code regenerated for {menu_url}.", "success")
        return redirect(url_for("qr_code_page"))

    @app.route("/dashboard/qr/download")
    @require_restaurant
    def download_qr(restaurant):
        qr_filename, _ = _ensure_qr_exists(restaurant)
        qr_path = Path(app.config["QR_FOLDER"]) / Path(qr_filename).name
        if not qr_path.is_file():
            abort(404)
        return send_file(
            qr_path,
            mimetype="image/png",
            as_attachment=True,
            download_name=f"{restaurant['slug']}-menucraft-qr.png",
        )

    # ------------------------------------------------------------------
    # Account Settings
    # ------------------------------------------------------------------
    @app.route("/dashboard/settings", methods=["GET", "POST"])
    @require_restaurant
    def account_settings(restaurant):
        db = get_db()

        if request.method == "POST":
            action = request.form.get("action", "profile")

            if action == "profile":
                owner_name = request.form.get("owner_name", "").strip()
                email = request.form.get("email", "").strip().lower()
                business_type = request.form.get("business_type", "Restaurant").strip()

                errors: list[str] = []
                if len(owner_name) < 2:
                    errors.append("Owner name must be at least 2 characters.")
                if not EMAIL_RE.match(email):
                    errors.append("Please provide a valid email address.")
                if business_type not in BUSINESS_TYPES:
                    errors.append("Please choose a valid business type.")

                existing = db.execute(
                    "SELECT id FROM users WHERE email = ? AND id != ?",
                    (email, current_user.id),
                ).fetchone()
                if existing is not None:
                    errors.append("Another account already uses that email.")

                if errors:
                    for err in errors:
                        flash(err, "error")
                    return redirect(url_for("account_settings"))

                db.execute(
                    """
                    UPDATE users
                    SET owner_name = ?, email = ?, business_type = ?
                    WHERE id = ?
                    """,
                    (owner_name, email, business_type, current_user.id),
                )
                db.commit()
                flash("Account details updated.", "success")
                return redirect(url_for("account_settings"))

            if action == "password":
                current_pw = request.form.get("current_password", "")
                new_pw = request.form.get("new_password", "")
                confirm_pw = request.form.get("confirm_password", "")

                user_row = db.execute(
                    "SELECT password_hash FROM users WHERE id = ?",
                    (current_user.id,),
                ).fetchone()
                if user_row is None or not check_password_hash(
                    user_row["password_hash"], current_pw
                ):
                    flash("Current password is incorrect.", "error")
                    return redirect(url_for("account_settings"))

                if len(new_pw) < 8:
                    flash("New password must be at least 8 characters.", "error")
                    return redirect(url_for("account_settings"))

                if new_pw != confirm_pw:
                    flash("New password and confirmation do not match.", "error")
                    return redirect(url_for("account_settings"))

                db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new_pw), current_user.id),
                )
                db.commit()
                flash("Password changed successfully.", "success")
                return redirect(url_for("account_settings"))

        return render_template(
            "account_settings.html",
            restaurant=restaurant,
            business_types=BUSINESS_TYPES,
            base_url=app.config["BASE_URL"],
            active_nav="settings",
        )

    # ------------------------------------------------------------------
    # Public Customer Digital Menu & Ordering API
    # ------------------------------------------------------------------
    @app.route("/menu/<slug>")
    def customer_menu(slug: str):
        db = get_db()
        restaurant = get_restaurant_by_slug(db, slug)
        if restaurant is None:
            abort(404)

        active_categories = db.execute(
            """
            SELECT * FROM categories
            WHERE restaurant_id = ? AND is_active = 1
            ORDER BY display_order ASC, id ASC
            """,
            (restaurant["id"],),
        ).fetchall()

        menu_rows = db.execute(
            """
            SELECT mi.*, c.name AS category_name
            FROM menu_items mi
            JOIN categories c ON c.id = mi.category_id
            WHERE mi.restaurant_id = ? AND c.is_active = 1
            ORDER BY c.display_order ASC, mi.is_featured DESC, mi.id ASC
            """,
            (restaurant["id"],),
        ).fetchall()

        featured_items = [
            item for item in menu_rows if item["is_featured"] and item["is_available"]
        ]

        items_by_category: dict[int, list] = {}
        for item in menu_rows:
            items_by_category.setdefault(item["category_id"], []).append(item)

        # Keep categories that actually have items for cleaner navigation
        populated_categories = [
            cat for cat in active_categories if cat["id"] in items_by_category
        ]

        return render_template(
            "customer_menu.html",
            restaurant=restaurant,
            categories=populated_categories,
            featured_items=featured_items,
            items_by_category=items_by_category,
            total_menu_items=len(menu_rows),
        )

    @app.route("/api/menu/<slug>/orders", methods=["POST"])
    def submit_customer_order(slug: str):
        db = get_db()
        restaurant = get_restaurant_by_slug(db, slug)
        if restaurant is None:
            return jsonify({"error": "Restaurant not found."}), 404

        if not restaurant["is_open"]:
            return jsonify(
                {
                    "error": "This restaurant is currently unavailable and not accepting new orders."
                }
            ), 400

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Invalid JSON order payload."}), 400

        customer_name = str(payload.get("customer_name", "")).strip()
        customer_phone = str(payload.get("customer_phone", "")).strip()
        order_type = str(payload.get("order_type", "")).strip()
        table_number = str(payload.get("table_number", "")).strip()
        special_instructions = str(payload.get("special_instructions", "")).strip()
        raw_items = payload.get("items")

        if len(customer_name) < 2:
            return jsonify({"error": "Please enter your full name."}), 400

        phone_digits = re.sub(r"\D+", "", customer_phone)
        if len(phone_digits) < 7 or len(phone_digits) > 15:
            return jsonify({"error": "Please enter a valid mobile number."}), 400

        if order_type not in ORDER_TYPES:
            return jsonify({"error": "Order type must be Dine-in or Takeaway."}), 400

        if order_type == "Dine-in" and not table_number:
            return jsonify({"error": "Please enter your table number for dine-in orders."}), 400

        if order_type == "Takeaway":
            table_number = ""

        if not isinstance(raw_items, list) or len(raw_items) == 0:
            return jsonify({"error": "Your cart is empty."}), 400

        # Aggregate duplicate item IDs safely and validate quantities
        requested_qty: dict[int, int] = {}
        for entry in raw_items:
            if not isinstance(entry, dict):
                return jsonify({"error": "Invalid cart item format."}), 400
            try:
                item_id = int(entry.get("id"))
                qty = int(entry.get("quantity"))
            except (TypeError, ValueError):
                return jsonify({"error": "Invalid item ID or quantity."}), 400
            if qty < 1 or qty > 50:
                return jsonify({"error": "Item quantity must be between 1 and 50."}), 400
            requested_qty[item_id] = requested_qty.get(item_id, 0) + qty

        placeholders = ",".join("?" for _ in requested_qty)
        db_items = db.execute(
            f"""
            SELECT mi.id, mi.name, mi.price, mi.is_available
            FROM menu_items mi
            JOIN categories c ON c.id = mi.category_id
            WHERE mi.restaurant_id = ? AND c.is_active = 1 AND mi.id IN ({placeholders})
            """,
            [restaurant["id"], *requested_qty.keys()],
        ).fetchall()

        db_item_map = {row["id"]: row for row in db_items}
        if len(db_item_map) != len(requested_qty):
            return jsonify(
                {"error": "One or more selected items are no longer on the menu."}
            ), 400

        order_lines: list[dict] = []
        subtotal = 0.0
        for item_id, qty in requested_qty.items():
            row = db_item_map[item_id]
            if not row["is_available"]:
                return jsonify(
                    {
                        "error": f"'{row['name']}' is currently unavailable. Please remove it from your cart."
                    }
                ), 400
            unit_price = round(float(row["price"]), 2)
            line_total = round(unit_price * qty, 2)
            subtotal = round(subtotal + line_total, 2)
            order_lines.append(
                {
                    "menu_item_id": row["id"],
                    "item_name": row["name"],
                    "unit_price": unit_price,
                    "quantity": qty,
                    "line_total": line_total,
                }
            )

        total_amount = subtotal
        order_ref = generate_order_ref()
        while (
            db.execute(
                "SELECT id FROM orders WHERE order_ref = ?", (order_ref,)
            ).fetchone()
            is not None
        ):
            order_ref = generate_order_ref()

        cursor = db.execute(
            """
            INSERT INTO orders (
                restaurant_id, order_ref, customer_name, customer_phone,
                order_type, table_number, special_instructions,
                subtotal, total_amount, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
            """,
            (
                restaurant["id"],
                order_ref,
                customer_name,
                customer_phone,
                order_type,
                table_number,
                special_instructions,
                subtotal,
                total_amount,
            ),
        )
        order_id = cursor.lastrowid

        for line in order_lines:
            db.execute(
                """
                INSERT INTO order_items (
                    order_id, menu_item_id, item_name, unit_price, quantity, line_total
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    line["menu_item_id"],
                    line["item_name"],
                    line["unit_price"],
                    line["quantity"],
                    line["line_total"],
                ),
            )
        db.commit()

        whatsapp_url, whatsapp_message = build_whatsapp_order_url(
            whatsapp_number=restaurant["whatsapp_number"],
            restaurant_name=restaurant["name"],
            order_ref=order_ref,
            customer_name=customer_name,
            customer_phone=customer_phone,
            order_type=order_type,
            table_number=table_number,
            items=order_lines,
            total_amount=total_amount,
            currency_symbol=restaurant["currency_symbol"],
            special_instructions=special_instructions,
        )

        return (
            jsonify(
                {
                    "order_ref": order_ref,
                    "subtotal": subtotal,
                    "total_amount": total_amount,
                    "currency_symbol": restaurant["currency_symbol"],
                    "whatsapp_url": whatsapp_url,
                    "whatsapp_message": whatsapp_message,
                    "has_whatsapp_number": whatsapp_url is not None,
                    "notice": (
                        "Your order request has been saved. Please send the message on WhatsApp "
                        "to communicate and confirm your order with the restaurant. No online payment has been processed."
                    ),
                }
            ),
            201,
        )

    # ------------------------------------------------------------------
    # Error Handlers
    # ------------------------------------------------------------------
    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Security token expired. Please refresh the page."}), 400
        flash("Your form session expired. Please try again.", "error")
        return redirect(request.referrer or url_for("landing"))

    @app.errorhandler(404)
    def handle_404(_err):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message="The menu or page you requested does not exist or may have moved.",
            ),
            404,
        )

    @app.errorhandler(413)
    def handle_413(_err):
        flash("Uploaded file is too large. Maximum allowed size is 5 MB.", "error")
        return redirect(request.referrer or url_for("dashboard"))

    @app.errorhandler(500)
    def handle_500(_err):
        return (
            render_template(
                "error.html",
                code=500,
                title="Something Went Wrong",
                message="An unexpected server error occurred. Please try again in a moment.",
            ),
            500,
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

