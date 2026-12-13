"""Comprehensive integration tests for MenuCraft."""

from __future__ import annotations

import io
import re
from pathlib import Path
from urllib.parse import unquote

import pytest
from PIL import Image

from app import create_app


def _extract_csrf(html: str) -> str:
    match = re.search(
        r'<meta name="csrf-token" content="([^"]+)"', html
    ) or re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match is not None, "CSRF token not found in HTML"
    return match.group(1)


def _make_test_png_bytes(color: tuple[int, int, int] = (201, 83, 43)) -> io.BytesIO:
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 64), color)
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


@pytest.fixture
def app_ctx(tmp_path: Path):
    db_path = tmp_path / "test_menucraft.db"
    upload_dir = tmp_path / "uploads"
    qr_dir = tmp_path / "generated_qr"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_path),
            "UPLOAD_FOLDER": str(upload_dir),
            "QR_FOLDER": str(qr_dir),
            "BASE_URL": "https://qr-menu-craft.vercel.app",
            "SECRET_KEY": "test-secret-key",
        }
    )
    return app, db_path, upload_dir, qr_dir


@pytest.fixture
def client(app_ctx):
    app, *_ = app_ctx
    return app.test_client()


def _register_and_login(
    client,
    *,
    owner_name="Aarav Mehta",
    business_name="Cafe Aroma",
    email="aarav@cafearoma.test",
    password="Password123!",
    business_type="Café",
):
    reg_page = client.get("/register")
    assert reg_page.status_code == 200
    csrf = _extract_csrf(reg_page.get_data(as_text=True))

    reg_res = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "owner_name": owner_name,
            "business_name": business_name,
            "email": email,
            "password": password,
            "confirm_password": password,
            "business_type": business_type,
        },
        follow_redirects=True,
    )
    assert reg_res.status_code == 200
    assert b"Account created" in reg_res.data

    login_page = client.get("/login")
    csrf = _extract_csrf(login_page.get_data(as_text=True))
    login_res = client.post(
        "/login",
        data={
            "csrf_token": csrf,
            "email": email,
            "password": password,
        },
        follow_redirects=True,
    )
    assert login_res.status_code == 200
    assert b"Welcome back" in login_res.data
    return csrf


def test_landing_page_and_auth_protection(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Your Menu. One Scan." in res.data

    # Unauthenticated access to dashboard redirects to login
    dash = client.get("/dashboard", follow_redirects=False)
    assert dash.status_code == 302
    assert "/login" in dash.headers["Location"]


def test_full_restaurant_lifecycle_and_whatsapp_order(app_ctx):
    app, db_path, upload_dir, qr_dir = app_ctx
    client = app.test_client()

    _register_and_login(client)

    # 1. Edit Restaurant Profile + Logo upload + WhatsApp number + custom slug
    rest_page = client.get("/dashboard/restaurant")
    assert rest_page.status_code == 200
    csrf = _extract_csrf(rest_page.get_data(as_text=True))

    res = client.post(
        "/dashboard/restaurant",
        data={
            "csrf_token": csrf,
            "name": "Cafe Aroma Bistro",
            "slug": "cafe-aroma",
            "business_category": "Café",
            "currency_symbol": "₹",
            "description": "Specialty coffee & freshly baked flatbreads.",
            "contact_number": "+91 9876543210",
            "whatsapp_number": "+919876543210",
            "opening_hours": "8:00 AM - 10:30 PM",
            "address": "12 Church Street, Bengaluru",
            "is_open": "on",
            "logo": (_make_test_png_bytes(), "logo.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Cafe Aroma Bistro" in res.data
    assert any(upload_dir.glob("logo_*.png"))

    # 2. Category CRUD
    cat_page = client.get("/dashboard/categories")
    csrf = _extract_csrf(cat_page.get_data(as_text=True))
    res = client.post(
        "/dashboard/categories/create",
        data={
            "csrf_token": csrf,
            "name": "Artisan Coffee",
            "description": "Single origin brews",
            "display_order": "1",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Artisan Coffee" in res.data

    # Edit category
    res = client.post(
        "/dashboard/categories/1/edit",
        data={
            "csrf_token": csrf,
            "name": "Artisan Coffee & Tea",
            "description": "Hot & iced",
            "display_order": "2",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert b"Artisan Coffee &amp; Tea" in res.data

    # 3. Menu Item CRUD + Image Upload Validation
    menu_page = client.get("/dashboard/menu")
    csrf = _extract_csrf(menu_page.get_data(as_text=True))

    # Reject invalid non-image extension
    bad_upload = client.post(
        "/dashboard/menu/create",
        data={
            "csrf_token": csrf,
            "name": "Bad File Dish",
            "price": "150",
            "category_id": "1",
            "dietary_type": "veg",
            "is_available": "on",
            "image": (io.BytesIO(b"not an image"), "malware.exe"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Invalid image format" in bad_upload.data

    # Reject fake PNG header
    fake_png = client.post(
        "/dashboard/menu/create",
        data={
            "csrf_token": csrf,
            "name": "Spoofed Dish",
            "price": "150",
            "category_id": "1",
            "dietary_type": "veg",
            "is_available": "on",
            "image": (io.BytesIO(b"plain text disguised as png"), "fake.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"does not appear to be a valid image" in fake_png.data

    # Create valid menu item with real PNG
    res = client.post(
        "/dashboard/menu/create",
        data={
            "csrf_token": csrf,
            "name": "Caramel Cold Brew",
            "description": "18-hour cold brew with house caramel",
            "price": "190.50",
            "category_id": "1",
            "dietary_type": "veg",
            "is_available": "on",
            "is_featured": "on",
            "image": (_make_test_png_bytes((60, 40, 20)), "coldbrew.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Caramel Cold Brew" in res.data
    assert any(upload_dir.glob("item_*.png"))

    # Toggle availability off and back on
    client.post(
        "/dashboard/menu/1/toggle-availability",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    client.post(
        "/dashboard/menu/1/toggle-availability",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )

    # 4. QR Code generation & PNG download
    qr_page = client.get("/dashboard/qr")
    assert qr_page.status_code == 200
    assert b"https://qr-menu-craft.vercel.app/menu/cafe-aroma" in qr_page.data
    qr_files = list(qr_dir.glob("qr_cafe-aroma_*.png"))
    assert qr_files
    assert client.get(f"/media/qr/{qr_files[0].name}").status_code == 200

    dl_res = client.get("/dashboard/qr/download")
    assert dl_res.status_code == 200
    assert dl_res.mimetype == "image/png"
    assert dl_res.data[:8] == b"\x89PNG\r\n\x1a\n"

    # 5. Public Customer Menu & Order Submission (no login needed!)
    anon_client = app.test_client()
    public_menu = anon_client.get("/menu/cafe-aroma")
    assert public_menu.status_code == 200
    html = public_menu.get_data(as_text=True)
    assert "Cafe Aroma Bistro" in html
    assert "Caramel Cold Brew" in html
    pub_csrf = _extract_csrf(html)

    order_res = anon_client.post(
        "/api/menu/cafe-aroma/orders",
        json={
            "customer_name": "Riya Sharma",
            "customer_phone": "+91 9988776655",
            "order_type": "Dine-in",
            "table_number": "Table 4",
            "special_instructions": "Less ice please",
            "items": [{"id": 1, "quantity": 2}],
        },
        headers={"X-CSRFToken": pub_csrf},
    )
    assert order_res.status_code == 201
    order_json = order_res.get_json()
    assert order_json["order_ref"].startswith("MC-")
    assert order_json["total_amount"] == 381.0
    assert order_json["has_whatsapp_number"] is True
    assert order_json["whatsapp_url"].startswith("https://wa.me/919876543210?text=")
    decoded_msg = unquote(order_json["whatsapp_url"])
    assert "Caramel Cold Brew" in decoded_msg
    assert "Table 4" in decoded_msg
    assert order_json["order_ref"] in decoded_msg

    # 6. Dashboard Order Management & Status Update
    orders_page = client.get("/dashboard/orders")
    assert orders_page.status_code == 200
    assert order_json["order_ref"].encode() in orders_page.data
    assert b"Riya Sharma" in orders_page.data

    csrf = _extract_csrf(orders_page.get_data(as_text=True))
    status_res = client.post(
        "/dashboard/orders/1/status",
        data={"csrf_token": csrf, "status": "Preparing", "next": "details"},
        follow_redirects=True,
    )
    assert status_res.status_code == 200
    assert b"Preparing" in status_res.data

    # Dashboard Overview dynamically reflects counts
    dash_res = client.get("/dashboard")
    assert dash_res.status_code == 200
    assert b"Caramel Cold Brew" in dash_res.data

    # 7. Persistence across application restart (new Flask app instance pointing to same SQLite DB)
    restarted_app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_path),
            "UPLOAD_FOLDER": str(upload_dir),
            "QR_FOLDER": str(qr_dir),
            "BASE_URL": "https://qr-menu-craft.vercel.app",
            "SECRET_KEY": "test-secret-key",
        }
    )
    restarted_client = restarted_app.test_client()
    menu_after_restart = restarted_client.get("/menu/cafe-aroma")
    assert menu_after_restart.status_code == 200
    assert b"Caramel Cold Brew" in menu_after_restart.data


def test_ownership_isolation_between_restaurants(app_ctx):
    app, *_ = app_ctx

    # Owner A creates a restaurant, category, item, and receives an order
    client_a = app.test_client()
    _register_and_login(
        client_a,
        owner_name="Owner A",
        business_name="Bistro Alpha",
        email="alpha@example.com",
    )
    csrf_a = _extract_csrf(client_a.get("/dashboard/categories").get_data(as_text=True))
    client_a.post(
        "/dashboard/categories/create",
        data={"csrf_token": csrf_a, "name": "Mains", "is_active": "on"},
    )
    client_a.post(
        "/dashboard/menu/create",
        data={
            "csrf_token": csrf_a,
            "name": "Alpha Pasta",
            "price": "250",
            "category_id": "1",
            "dietary_type": "veg",
            "is_available": "on",
        },
    )

    # Owner B logs in and attempts to mutate Owner A's category, item, and view orders
    client_b = app.test_client()
    _register_and_login(
        client_b,
        owner_name="Owner B",
        business_name="Bistro Beta",
        email="beta@example.com",
    )
    csrf_b = _extract_csrf(client_b.get("/dashboard/categories").get_data(as_text=True))

    res_cat = client_b.post(
        "/dashboard/categories/1/delete",
        data={"csrf_token": csrf_b},
    )
    assert res_cat.status_code == 404

    res_item = client_b.post(
        "/dashboard/menu/1/edit",
        data={
            "csrf_token": csrf_b,
            "name": "Hacked",
            "price": "1",
            "category_id": "1",
        },
    )
    assert res_item.status_code == 404

    # Owner A's menu remains intact
    menu_a = app.test_client().get("/menu/bistro-alpha")
    assert menu_a.status_code == 200
    assert b"Alpha Pasta" in menu_a.data


def test_slug_change_closed_restaurant_filters_and_settings(app_ctx):
    app, _, _, qr_dir = app_ctx
    client = app.test_client()
    _register_and_login(
        client,
        owner_name="Maya Nair",
        business_name="Spice Garden",
        email="maya@spice.test",
        password="OldPassword123",
    )

    # Create category + item
    csrf = _extract_csrf(client.get("/dashboard/categories").get_data(as_text=True))
    client.post(
        "/dashboard/categories/create",
        data={"csrf_token": csrf, "name": "Starters", "is_active": "on"},
    )
    client.post(
        "/dashboard/menu/create",
        data={
            "csrf_token": csrf,
            "name": "Paneer Tikka",
            "price": "220",
            "category_id": "1",
            "dietary_type": "veg",
            "is_available": "on",
        },
    )

    # Dine-in without table number must fail cleanly
    anon = app.test_client()
    anon_html = anon.get("/menu/spice-garden").get_data(as_text=True)
    anon_csrf = _extract_csrf(anon_html)

    bad_dine_in = anon.post(
        "/api/menu/spice-garden/orders",
        json={
            "customer_name": "Karan",
            "customer_phone": "9876543210",
            "order_type": "Dine-in",
            "table_number": "",
            "items": [{"id": 1, "quantity": 1}],
        },
        headers={"X-CSRFToken": anon_csrf},
    )
    assert bad_dine_in.status_code == 400
    assert b"table number" in bad_dine_in.data

    # Takeaway without table number succeeds
    takeaway_ok = anon.post(
        "/api/menu/spice-garden/orders",
        json={
            "customer_name": "Karan",
            "customer_phone": "9876543210",
            "order_type": "Takeaway",
            "items": [{"id": 1, "quantity": 1}],
        },
        headers={"X-CSRFToken": anon_csrf},
    )
    assert takeaway_ok.status_code == 201

    # Filter orders by order_type=Takeaway
    filtered = client.get("/dashboard/orders?order_type=Takeaway&status=Pending")
    assert filtered.status_code == 200
    assert b"Karan" in filtered.data

    # Change slug and close restaurant -> QR regenerated for new slug, orders blocked
    rest_csrf = _extract_csrf(client.get("/dashboard/restaurant").get_data(as_text=True))
    slug_res = client.post(
        "/dashboard/restaurant",
        data={
            "csrf_token": rest_csrf,
            "name": "Spice Garden Kitchen",
            "slug": "spice-kitchen",
            "business_category": "Restaurant",
            "currency_symbol": "₹",
            # omit is_open -> restaurant closed
        },
        follow_redirects=True,
    )
    assert slug_res.status_code == 200
    assert any(qr_dir.glob("qr_spice-kitchen_*.png"))

    closed_menu = anon.get("/menu/spice-kitchen")
    assert closed_menu.status_code == 200
    assert b"currently unavailable" in closed_menu.data
    closed_csrf = _extract_csrf(closed_menu.get_data(as_text=True))
    closed_order = anon.post(
        "/api/menu/spice-kitchen/orders",
        json={
            "customer_name": "Karan",
            "customer_phone": "9876543210",
            "order_type": "Takeaway",
            "items": [{"id": 1, "quantity": 1}],
        },
        headers={"X-CSRFToken": closed_csrf},
    )
    assert closed_order.status_code == 400

    # Unknown slug renders 404 error page cleanly
    not_found = anon.get("/menu/nonexistent-place")
    assert not_found.status_code == 404
    assert b"Page Not Found" in not_found.data

    # Change password in Account Settings, logout, and login with new password
    settings_csrf = _extract_csrf(client.get("/dashboard/settings").get_data(as_text=True))
    pw_res = client.post(
        "/dashboard/settings",
        data={
            "csrf_token": settings_csrf,
            "action": "password",
            "current_password": "OldPassword123",
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
        follow_redirects=True,
    )
    assert b"Password changed successfully" in pw_res.data

    client.post("/logout", data={"csrf_token": settings_csrf}, follow_redirects=True)
    assert client.get("/dashboard", follow_redirects=False).status_code == 302

    login_csrf = _extract_csrf(client.get("/login").get_data(as_text=True))
    relogin = client.post(
        "/login",
        data={"csrf_token": login_csrf, "email": "maya@spice.test", "password": "NewPassword456"},
        follow_redirects=True,
    )
    assert b"Welcome back" in relogin.data


def test_chef_basil_assistant_personalized_and_pitch(app_ctx):
    app, *_ = app_ctx

    # 1. Public landing page pitch script & 5-step tour
    anon = app.test_client()
    landing_html = anon.get("/").get_data(as_text=True)
    assert "Chef Basil" in landing_html
    csrf = _extract_csrf(landing_html)

    pitch_res = anon.post(
        "/api/assistant/ask",
        json={"message": "Explain how to pitch this", "page": "landing"},
        headers={"X-CSRFToken": csrf},
    )
    assert pitch_res.status_code == 200
    pitch_data = pitch_res.get_json()
    assert pitch_data["assistant_name"] == "Chef Basil"
    assert "30-Second" in pitch_data["title"]
    assert "WhatsApp" in pitch_data["reply"]

    step_res = anon.post(
        "/api/assistant/ask",
        json={"step": 3, "page": "landing"},
        headers={"X-CSRFToken": csrf},
    )
    assert step_res.status_code == 200
    step_data = step_res.get_json()
    assert step_data["step"] == 3
    assert step_data["total_steps"] == 5

    # 2. Personalized dashboard guidance for a logged-in owner
    owner_client = app.test_client()
    _register_and_login(
        owner_client,
        owner_name="Rohan Verma",
        business_name="Tandoor Express",
        email="rohan@tandoor.test",
    )
    dash_html = owner_client.get("/dashboard").get_data(as_text=True)
    assert "Chef Basil" in dash_html
    dash_csrf = _extract_csrf(dash_html)

    next_res = owner_client.post(
        "/api/assistant/ask",
        json={"message": "What should I do next?", "page": "overview"},
        headers={"X-CSRFToken": dash_csrf},
    )
    assert next_res.status_code == 200
    next_data = next_res.get_json()
    assert "Rohan Verma" in next_data["reply"]
    assert "Tandoor Express" in next_data["reply"]
    assert next_data["action"]["url"] == "/dashboard/restaurant"


def test_world_cuisines_images_recommendations_and_import(app_ctx):
    from cuisine_catalog import CUISINE_LIST, WORLD_DISHES

    app, _, upload_dir, _ = app_ctx
    anon = app.test_client()

    # 1. Verify EVERY dish image in WORLD_DISHES exists on disk, is valid JPEG, and serves 200
    assert len(WORLD_DISHES) >= 35
    assert "Indian" in CUISINE_LIST
    food_dir = Path(app.root_path) / "static" / "images" / "foods"
    for dish in WORLD_DISHES:
        img_path = food_dir / dish["image"]
        assert img_path.is_file(), f"Missing image file for {dish['id']}: {img_path}"
        with Image.open(img_path) as im:
            im.verify()
        resp = anon.get(f"/static/images/foods/{dish['image']}")
        assert resp.status_code == 200

    # 2. Explore Foods filtering (Indian Veg vs Non-Veg & World search)
    indian_veg = anon.get("/explore-foods?cuisine=Indian&dietary=veg")
    assert indian_veg.status_code == 200
    assert b"Paneer Butter Masala" in indian_veg.data
    assert b"Chicken Dum Biryani" not in indian_veg.data

    indian_nonveg = anon.get("/explore-foods?cuisine=Indian&dietary=non_veg")
    assert indian_nonveg.status_code == 200
    assert b"Hyderabadi Chicken Dum Biryani" in indian_nonveg.data
    assert b"Paneer Butter Masala" not in indian_nonveg.data

    ramen_search = anon.get("/explore-foods?q=Ramen")
    assert ramen_search.status_code == 200
    assert b"Crispy Chicken Katsu Ramen" in ramen_search.data

    # 3. Chef Basil recommends Indian & World Veg/Non-Veg food
    landing_csrf = _extract_csrf(anon.get("/").get_data(as_text=True))
    food_ai = anon.post(
        "/api/assistant/ask",
        json={"message": "Recommend Indian food", "page": "landing"},
        headers={"X-CSRFToken": landing_csrf},
    )
    assert food_ai.status_code == 200
    food_data = food_ai.get_json()
    assert "Indian Cuisine Recommendations" in food_data["title"]
    assert "Paneer Butter Masala" in food_data["reply"]
    assert "Chicken Dum Biryani" in food_data["reply"]
    assert "/explore-foods" in food_data["action"]["url"]

    # 4. Logged-in owner imports a recommended dish & Indian starter pack
    owner = app.test_client()
    _register_and_login(
        owner,
        owner_name="Priya Kapoor",
        business_name="Global Spice Cafe",
        email="priya@globalspice.test",
    )
    menu_csrf = _extract_csrf(owner.get("/dashboard/menu").get_data(as_text=True))

    single_res = owner.post(
        "/dashboard/menu/import-recommended",
        data={
            "csrf_token": menu_csrf,
            "dish_id": "italian-margherita-pizza",
            "next": "menu",
        },
        follow_redirects=True,
    )
    assert single_res.status_code == 200
    assert b"Wood-Fired Margherita Pizza" in single_res.data

    pack_res = owner.post(
        "/dashboard/menu/import-pack",
        data={"csrf_token": menu_csrf, "pack": "indian"},
        follow_redirects=True,
    )
    assert pack_res.status_code == 200
    assert b"Paneer Butter Masala" in pack_res.data
    assert b"Hyderabadi Chicken Dum Biryani" in pack_res.data
    assert any(upload_dir.glob("item_*.jpg"))

    # Verify imported dishes appear on the public customer menu with real images
    public_res = anon.get("/menu/global-spice-cafe")
    assert public_res.status_code == 200
    assert b"Wood-Fired Margherita Pizza" in public_res.data
    assert b"Hyderabadi Chicken Dum Biryani" in public_res.data
    assert b"data-theme-toggle" in public_res.data

    # 3. Chef Basil works even without stale/missing CSRF token (read-only AI guide)
    no_csrf_res = anon.post(
        "/api/assistant/ask",
        json={"message": "Explain how to pitch this", "page": "landing"},
    )
    assert no_csrf_res.status_code == 200
    assert no_csrf_res.get_json()["assistant_name"] == "Chef Basil"

    # State-changing order endpoint still strictly requires CSRF & /api/csrf-token works
    blocked_order = anon.post(
        "/api/menu/global-spice-cafe/orders",
        json={"customer_name": "Test", "customer_phone": "9999999999", "order_type": "Takeaway", "items": []},
    )
    assert blocked_order.status_code == 400
    token_res = anon.get("/api/csrf-token")
    assert token_res.status_code == 200
    assert token_res.get_json()["csrf_token"]

    # 4. Verify culinary background image & dark mode stylesheet
    bg_path = Path(app.root_path) / "static" / "images" / "bg" / "restaurant_bg.jpg"
    assert bg_path.is_file()
    with Image.open(bg_path) as im:
        im.verify()
    assert anon.get("/static/images/bg/restaurant_bg.jpg").status_code == 200
    css_data = anon.get("/static/css/style.css").data
    assert b'[data-theme="dark"]' in css_data
    assert b"restaurant_bg.jpg" in css_data




