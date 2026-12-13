"""Database connection, schema initialization, and query helpers for MenuCraft."""

from __future__ import annotations

import os
import re
import sqlite3
from typing import Any

from flask import current_app, g

BUSINESS_TYPES = (
    "Restaurant",
    "Café",
    "Bakery",
    "Hotel",
    "Fast Food",
    "Food Truck",
    "Other",
)

ORDER_STATUSES = (
    "Pending",
    "Accepted",
    "Preparing",
    "Ready",
    "Completed",
    "Cancelled",
)

ORDER_TYPES = ("Dine-in", "Takeaway")

CURRENCY_OPTIONS = (
    ("₹", "INR (₹)"),
    ("$", "USD ($)"),
    ("€", "EUR (€)"),
    ("£", "GBP (£)"),
)


def connect_db(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with Row factory and foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the per-request SQLite connection, creating it if needed."""
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        if not os.path.isfile(db_path):
            init_db(db_path)
        g.db = connect_db(db_path)
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    """Close the per-request SQLite connection at teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str) -> None:
    """Safely create all required tables and indexes without resetting existing data."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = connect_db(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                business_type TEXT NOT NULL DEFAULT 'Restaurant',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS restaurants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                name TEXT NOT NULL,
                slug TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                logo_filename TEXT NOT NULL DEFAULT '',
                address TEXT NOT NULL DEFAULT '',
                contact_number TEXT NOT NULL DEFAULT '',
                whatsapp_number TEXT NOT NULL DEFAULT '',
                opening_hours TEXT NOT NULL DEFAULT '',
                business_category TEXT NOT NULL DEFAULT 'Restaurant',
                currency_symbol TEXT NOT NULL DEFAULT '₹',
                is_open INTEGER NOT NULL DEFAULT 1,
                qr_filename TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                restaurant_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                display_order INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                restaurant_id INTEGER NOT NULL,
                category_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL,
                image_filename TEXT NOT NULL DEFAULT '',
                dietary_type TEXT NOT NULL DEFAULT 'veg',
                is_available INTEGER NOT NULL DEFAULT 1,
                is_featured INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants (id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                restaurant_id INTEGER NOT NULL,
                order_ref TEXT NOT NULL UNIQUE,
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                order_type TEXT NOT NULL,
                table_number TEXT NOT NULL DEFAULT '',
                special_instructions TEXT NOT NULL DEFAULT '',
                subtotal REAL NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (restaurant_id) REFERENCES restaurants (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                menu_item_id INTEGER,
                item_name TEXT NOT NULL,
                unit_price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                line_total REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
                FOREIGN KEY (menu_item_id) REFERENCES menu_items (id) ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_restaurants_slug ON restaurants (slug);
            CREATE INDEX IF NOT EXISTS idx_categories_restaurant ON categories (restaurant_id, display_order);
            CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant ON menu_items (restaurant_id, category_id);
            CREATE INDEX IF NOT EXISTS idx_orders_restaurant_created ON orders (restaurant_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items (order_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def slugify(text: str) -> str:
    """Convert arbitrary text into a clean URL-safe slug."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")
    return cleaned or "restaurant"


def generate_unique_slug(
    db: sqlite3.Connection,
    desired_name: str,
    exclude_restaurant_id: int | None = None,
) -> str:
    """Generate a unique slug for a restaurant, appending numeric suffixes if needed."""
    base = slugify(desired_name)[:60]
    candidate = base
    suffix = 2
    while True:
        if exclude_restaurant_id is not None:
            existing = db.execute(
                "SELECT id FROM restaurants WHERE slug = ? AND id != ?",
                (candidate, exclude_restaurant_id),
            ).fetchone()
        else:
            existing = db.execute(
                "SELECT id FROM restaurants WHERE slug = ?",
                (candidate,),
            ).fetchone()
        if existing is None:
            return candidate
        candidate = f"{base}-{suffix}"
        suffix += 1


def get_restaurant_by_user(db: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    """Return the restaurant owned by the given user ID."""
    return db.execute(
        "SELECT * FROM restaurants WHERE user_id = ?",
        (user_id,),
    ).fetchone()


def get_restaurant_by_slug(db: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    """Return a restaurant by its public URL slug."""
    return db.execute(
        "SELECT * FROM restaurants WHERE slug = ?",
        (slug,),
    ).fetchone()


def get_dashboard_stats(db: sqlite3.Connection, restaurant_id: int) -> dict[str, Any]:
    """Compute live dashboard metrics for a restaurant from SQLite."""
    item_counts = db.execute(
        """
        SELECT
            COUNT(*) AS total_items,
            COALESCE(SUM(CASE WHEN is_available = 1 THEN 1 ELSE 0 END), 0) AS active_items
        FROM menu_items
        WHERE restaurant_id = ?
        """,
        (restaurant_id,),
    ).fetchone()

    cat_counts = db.execute(
        "SELECT COUNT(*) AS total_categories FROM categories WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()

    order_counts = db.execute(
        """
        SELECT
            COUNT(*) AS total_orders,
            COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending_orders,
            COALESCE(SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed_orders
        FROM orders
        WHERE restaurant_id = ?
        """,
        (restaurant_id,),
    ).fetchone()

    recent_orders = db.execute(
        """
        SELECT id, order_ref, customer_name, order_type, total_amount, status, created_at
        FROM orders
        WHERE restaurant_id = ?
        ORDER BY datetime(created_at) DESC, id DESC
        LIMIT 5
        """,
        (restaurant_id,),
    ).fetchall()

    popular_items = db.execute(
        """
        SELECT
            mi.id,
            mi.name,
            mi.price,
            mi.image_filename,
            mi.dietary_type,
            mi.is_available,
            mi.is_featured,
            COALESCE(SUM(oi.quantity), 0) AS ordered_qty
        FROM menu_items mi
        LEFT JOIN order_items oi ON oi.menu_item_id = mi.id
        LEFT JOIN orders o ON o.id = oi.order_id AND o.status != 'Cancelled'
        WHERE mi.restaurant_id = ?
        GROUP BY mi.id
        ORDER BY ordered_qty DESC, mi.is_featured DESC, mi.id DESC
        LIMIT 5
        """,
        (restaurant_id,),
    ).fetchall()

    return {
        "total_items": item_counts["total_items"],
        "active_items": item_counts["active_items"],
        "total_categories": cat_counts["total_categories"],
        "total_orders": order_counts["total_orders"],
        "pending_orders": order_counts["pending_orders"],
        "completed_orders": order_counts["completed_orders"],
        "recent_orders": recent_orders,
        "popular_items": popular_items,
    }

