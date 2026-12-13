"""Chef Basil — Personalized, built-in AI guide for MenuCraft (no paid APIs required)."""

from __future__ import annotations

import re
from typing import Any

from flask import Blueprint, jsonify, request, url_for
from flask_login import current_user

from cuisine_catalog import CUISINE_LIST, get_recommended_dishes
from database import get_dashboard_stats, get_db, get_restaurant_by_user

assistant_bp = Blueprint("assistant", __name__)

WALKTHROUGH_STEPS = [
    {
        "step": 1,
        "title": "Step 1: Set Up Your Restaurant Profile",
        "summary": (
            "Enter your restaurant name, address, opening hours, and WhatsApp number (with country code). "
            "MenuCraft automatically creates your unique public menu web link like /menu/your-cafe."
        ),
        "pitch_tip": "Pitch tip: Tell restaurant owners setup takes 2 minutes and requires zero coding or app store approvals.",
        "action_label": "Open My Restaurant",
        "endpoint": "restaurant_settings",
    },
    {
        "step": 2,
        "title": "Step 2: Create Menu Categories",
        "summary": (
            "Organize your menu into clear sections such as Starters, Main Course, Beverages, and Desserts. "
            "Set display order numbers so your best-selling sections appear first."
        ),
        "pitch_tip": "Pitch tip: Seasonal or breakfast categories can be hidden with one click instead of reprinting paper menus.",
        "action_label": "Manage Categories",
        "endpoint": "categories",
    },
    {
        "step": 3,
        "title": "Step 3: Add Dishes, Prices & Photos",
        "summary": (
            "Add each dish with its price, description, photo, Veg/Non-Veg badge, and Featured toggle. "
            "If an item sells out during dinner service, mark it Unavailable in one click."
        ),
        "pitch_tip": "Pitch tip: Highlight high-margin signature dishes as Featured so guests notice them first.",
        "action_label": "Manage Menu Items",
        "endpoint": "menu_items",
    },
    {
        "step": 4,
        "title": "Step 4: Download & Print Your QR Code",
        "summary": (
            "Go to the QR Code page to download a branded PNG card with your restaurant name or print table tents. "
            "Place them on tables, takeaway counters, or menus."
        ),
        "pitch_tip": "Pitch tip: One QR code works for all phones—customers just point their camera and browse.",
        "action_label": "View QR Code",
        "endpoint": "qr_code_page",
    },
    {
        "step": 5,
        "title": "Step 5: Receive Orders on Dashboard & WhatsApp",
        "summary": (
            "Customers pick dishes, enter Dine-in (with table number) or Takeaway details, and send their order. "
            "Every order is saved in your Orders tab and opens WhatsApp so you can confirm directly with the customer."
        ),
        "pitch_tip": "Pitch tip: Zero middleman commissions—orders go directly from the guest to your WhatsApp and kitchen screen.",
        "action_label": "Open Orders Queue",
        "endpoint": "orders",
    },
]

PAGE_GUIDES = {
    "landing": {
        "title": "MenuCraft Overview",
        "reply": (
            "Welcome! I'm Chef Basil, your MenuCraft guide. In simple terms: MenuCraft turns any restaurant's menu "
            "into a fast smartphone web menu with a printable QR code and direct WhatsApp ordering—no app download or commission fees."
        ),
    },
    "overview": {
        "title": "Dashboard Overview",
        "reply": (
            "This is your command center. It shows live counts of your dishes, categories, and incoming orders, "
            "plus your 4-step readiness checklist and recent orders."
        ),
    },
    "restaurant": {
        "title": "My Restaurant Profile",
        "reply": (
            "Here you customize how customers see your brand: restaurant name, custom URL slug, logo, address, "
            "opening hours, currency, open/closed switch, and the WhatsApp number that receives order messages."
        ),
    },
    "categories": {
        "title": "Menu Categories",
        "reply": (
            "Categories are the sections of your menu (like Starters, Pizzas, or Coffee). Use Display Order (0, 1, 2...) "
            "to control which section appears at the top of your customer menu."
        ),
    },
    "menu": {
        "title": "Menu Management",
        "reply": (
            "Add, edit, or search your food and drink items here. You can upload food photos, mark Veg or Non-Veg, "
            "feature popular dishes, or mark sold-out items Unavailable in one click."
        ),
    },
    "orders": {
        "title": "Customer Orders",
        "reply": (
            "Every order placed from your QR menu appears here with its reference code (like MC-1A2B3C), customer phone, "
            "Dine-in table number or Takeaway tag, and status selector (Pending -> Accepted -> Preparing -> Ready -> Completed)."
        ),
    },
    "qr": {
        "title": "QR Code Generator",
        "reply": (
            "This page creates a ready-to-print PNG QR card for your restaurant. Download it for table stickers or click Print QR. "
            "Note: 127.0.0.1 works for local demos on this PC; set BASE_URL to your live domain before printing for public phones."
        ),
    },
    "settings": {
        "title": "Account Settings",
        "reply": (
            "Update your owner name, login email, business type, or change your password safely here."
        ),
    },
}


def _get_personalized_context() -> dict[str, Any] | None:
    """Gather live restaurant metrics for the currently logged-in owner."""
    if not current_user.is_authenticated:
        return None
    db = get_db()
    restaurant = get_restaurant_by_user(db, current_user.id)
    if restaurant is None:
        return None
    stats = get_dashboard_stats(db, restaurant["id"])
    return {
        "owner_name": current_user.owner_name,
        "restaurant_name": restaurant["name"],
        "slug": restaurant["slug"],
        "has_whatsapp": bool(restaurant["whatsapp_number"].strip()),
        "has_details": bool(restaurant["description"].strip() and restaurant["address"].strip()),
        "is_open": bool(restaurant["is_open"]),
        "total_categories": stats["total_categories"],
        "total_items": stats["total_items"],
        "active_items": stats["active_items"],
        "pending_orders": stats["pending_orders"],
        "total_orders": stats["total_orders"],
    }


def _next_recommended_step(ctx: dict[str, Any]) -> tuple[str, dict[str, str]]:
    """Suggest the single highest-impact next action for the logged-in owner."""
    if not ctx["has_whatsapp"] or not ctx["has_details"]:
        return (
            f"Next up for {ctx['restaurant_name']}: add your WhatsApp number, address, and description in My Restaurant so customers can send orders.",
            {"label": "Go to My Restaurant", "url": url_for("restaurant_settings")},
        )
    if ctx["total_categories"] == 0:
        return (
            f"Your profile looks good! Next, create at least one menu category (like Starters or Beverages) so you can add dishes.",
            {"label": "Add First Category", "url": url_for("categories")},
        )
    if ctx["total_items"] == 0:
        return (
            f"You have {ctx['total_categories']} category ready. Now add your dishes and prices in Menu Management!",
            {"label": "Add First Dish", "url": url_for("menu_items")},
        )
    if ctx["pending_orders"] > 0:
        return (
            f"Heads up, {ctx['owner_name']}: you have {ctx['pending_orders']} pending order(s) waiting for confirmation in Orders.",
            {"label": "Review Pending Orders", "url": url_for("orders")},
        )
    return (
        f"{ctx['restaurant_name']} is live with {ctx['active_items']} active dish(es)! Download your QR code or preview your public menu anytime.",
        {"label": "Open QR Code", "url": url_for("qr_code_page")},
    )


def _format_walkthrough_step(step_num: int, is_authed: bool) -> dict[str, Any]:
    """Return a structured walkthrough step payload."""
    idx = max(1, min(len(WALKTHROUGH_STEPS), step_num)) - 1
    data = WALKTHROUGH_STEPS[idx]
    action_url = url_for(data["endpoint"]) if is_authed else url_for("auth.register")
    action_label = data["action_label"] if is_authed else "Try It Free — Create Account"
    return {
        "assistant_name": "Chef Basil",
        "step": data["step"],
        "total_steps": len(WALKTHROUGH_STEPS),
        "title": data["title"],
        "reply": f"{data['summary']}\n\n{data['pitch_tip']}",
        "action": {"label": action_label, "url": action_url},
        "suggestions": [
            "Explain how to pitch this",
            "How does WhatsApp ordering work?",
            "Explain QR codes",
        ],
    }


@assistant_bp.route("/api/assistant/ask", methods=["POST"])
def ask_chef_basil():
    """Respond to user questions or walkthrough requests with personalized MenuCraft guidance."""
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    page = str(payload.get("page", "landing")).strip().lower()
    requested_step = payload.get("step")

    ctx = _get_personalized_context()
    is_authed = ctx is not None

    # 1. Step-by-step walkthrough mode
    if requested_step is not None:
        try:
            step_num = int(requested_step)
        except (TypeError, ValueError):
            step_num = 1
        return jsonify(_format_walkthrough_step(step_num, is_authed))

    q = re.sub(r"\s+", " ", message.lower()).strip()

    # 2. Personalized status / "what should I do next" query
    if any(k in q for k in ("next", "status", "progress", "my restaurant", "ready")):
        if ctx is not None:
            advice, action = _next_recommended_step(ctx)
            summary = (
                f"Hi {ctx['owner_name']}! Here is the live snapshot for {ctx['restaurant_name']}:\n"
                f"• Categories: {ctx['total_categories']}\n"
                f"• Active Dishes: {ctx['active_items']} / {ctx['total_items']}\n"
                f"• Total Orders: {ctx['total_orders']} ({ctx['pending_orders']} pending)\n"
                f"• WhatsApp Connected: {'Yes' if ctx['has_whatsapp'] else 'Not yet'}\n\n"
                f"{advice}"
            )
            return jsonify(
                {
                    "assistant_name": "Chef Basil",
                    "title": f"Personalized Guide for {ctx['restaurant_name']}",
                    "reply": summary,
                    "action": action,
                    "suggestions": ["Walk me through all 5 steps", "Explain this page", "Pitch script for restaurants"],
                }
            )
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "Getting Started in 2 Minutes",
                "reply": (
                    "Create a free business account, enter your restaurant name & WhatsApp number, add a few dishes, "
                    "and download your printable QR code. Want me to walk you through all 5 steps?"
                ),
                "action": {"label": "Create Free Menu", "url": url_for("auth.register")},
                "suggestions": ["Walk me through all 5 steps", "Explain how to pitch this", "How does WhatsApp ordering work?"],
            }
        )

    # 3. Pitching MenuCraft to a restaurant owner
    if any(k in q for k in ("pitch", "sell", "explain to restaurant", "client", "demo", "convince", "benefit")):
        pitch_text = (
            "Here is an easy 30-second pitch you can say to any restaurant or café owner:\n\n"
            "\"Instead of reprinting paper menus or paying 25% delivery app commissions, MenuCraft gives your restaurant "
            "a custom QR code for every table. Customers scan with their camera—no app download needed—browse your food photos, "
            "and tap to send their Dine-in or Takeaway order straight to your WhatsApp and kitchen dashboard. "
            "You can change prices or mark sold-out dishes unavailable in 5 seconds.\""
        )
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "30-Second Restaurant Pitch Script",
                "reply": pitch_text,
                "action": (
                    {"label": "Open Public Menu Preview", "url": url_for("customer_menu", slug=ctx["slug"])}
                    if ctx
                    else {"label": "Create Demo Account", "url": url_for("auth.register")}
                ),
                "suggestions": ["Walk me through all 5 steps", "How does WhatsApp ordering work?", "Do customers pay online?"],
            }
        )

    # 3b. Food & World Cuisine Recommendations (Veg & Non-Veg)
    matched_cuisine = next((c for c in CUISINE_LIST if c.lower() in q), "")
    asks_veg = bool(re.search(r"\bveg\b|vegetarian", q))
    asks_nonveg = bool(re.search(r"non[- ]?veg|meat|chicken|prawn|seafood", q))
    if (
        matched_cuisine
        or asks_veg
        or asks_nonveg
        or any(k in q for k in ("recommend", "food", "dish", "cuisine", "world", "idea", "menu idea", "suggest"))
    ):
        dietary = "non_veg" if asks_nonveg else ("veg" if asks_veg else "")
        picks = get_recommended_dishes(
            cuisine=matched_cuisine,
            dietary=dietary,
            recommended_only=not bool(matched_cuisine),
        )[:6]
        if not picks:
            picks = get_recommended_dishes(cuisine=matched_cuisine, dietary=dietary)[:6]

        veg_lines = [f"• [Veg] {d['name']} ({d['cuisine']}) — ₹{d['price']:.0f}" for d in picks if d["dietary_type"] == "veg"]
        nonveg_lines = [f"• [Non-Veg] {d['name']} ({d['cuisine']}) — ₹{d['price']:.0f}" for d in picks if d["dietary_type"] == "non_veg"]

        heading = f"{matched_cuisine} Cuisine Recommendations" if matched_cuisine else "Chef Basil's World Cuisine Recommendations"
        sections = []
        if veg_lines:
            sections.append("Vegetarian Picks:\n" + "\n".join(veg_lines))
        if nonveg_lines:
            sections.append("Non-Vegetarian Picks:\n" + "\n".join(nonveg_lines))
        body = "\n\n".join(sections) if sections else "Browse all 36 Veg & Non-Veg dishes across 17 world cuisines with photos."

        explore_url = url_for(
            "explore_foods",
            cuisine=matched_cuisine or "All",
            dietary=dietary or None,
        )
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": heading,
                "reply": body,
                "action": {"label": "View Dishes & Photos", "url": explore_url},
                "suggestions": [
                    "Recommend Indian food",
                    "Suggest Veg dishes",
                    "Suggest Non-Veg dishes",
                    "Walk me through all 5 steps",
                ],
            }
        )

    # 4. Page-specific explanation
    if any(k in q for k in ("this page", "where am i", "explain page", "help here")):
        guide = PAGE_GUIDES.get(page, PAGE_GUIDES["landing"])
        reply = guide["reply"]
        action = None
        if ctx is not None:
            advice, action = _next_recommended_step(ctx)
            reply = f"Hi {ctx['owner_name']}! {reply}\n\n{advice}"
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": guide["title"],
                "reply": reply,
                "action": action,
                "suggestions": ["Walk me through all 5 steps", "Explain how to pitch this", "What should I do next?"],
            }
        )

    # 5. Domain-specific Q&A
    if any(k in q for k in ("whatsapp", "wa.me", "confirm", "message")):
        reply = (
            "How WhatsApp Ordering Works:\n"
            "1. A diner scans your QR code, adds items to their cart, and enters their name, phone, and table number (for Dine-in).\n"
            "2. MenuCraft saves the order in your SQLite database with a unique code (like MC-4F8A92).\n"
            "3. A formatted WhatsApp message opens via the official wa.me link to your restaurant's registered WhatsApp number so you can confirm directly."
        )
        action = (
            {"label": "Set WhatsApp Number", "url": url_for("restaurant_settings")}
            if is_authed
            else {"label": "Get Started Free", "url": url_for("auth.register")}
        )
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "WhatsApp Order Flow",
                "reply": reply,
                "action": action,
                "suggestions": ["Do customers pay online?", "Walk me through all 5 steps", "Explain how to pitch this"],
            }
        )

    if any(k in q for k in ("pay", "payment", "stripe", "upi", "money", "price", "cost", "free")):
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "Payments & Pricing",
                "reply": (
                    "MenuCraft intentionally does NOT process online payments or charge per-order commissions. "
                    "Orders are saved as requests and sent via WhatsApp for confirmation, and customers pay the restaurant directly at the table or counter. "
                    "MenuCraft uses 100% free, open-source technology."
                ),
                "suggestions": ["How does WhatsApp ordering work?", "Explain how to pitch this"],
            }
        )

    if any(k in q for k in ("qr", "scan", "print", "localhost", "127.0.0.1", "phone", "camera")):
        reply = (
            "QR Code Guide:\n"
            "• Every restaurant gets a unique PNG QR card with its name printed underneath.\n"
            "• Locally, the QR points to http://127.0.0.1:5000/menu/<slug>, which works on your own computer for demos.\n"
            "• When you deploy online later, set the BASE_URL environment variable to your public domain and click 'Regenerate QR Code' so any smartphone can scan it!"
        )
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "How QR Codes Work",
                "reply": reply,
                "action": {"label": "Open QR Code Page", "url": url_for("qr_code_page")} if is_authed else None,
                "suggestions": ["Walk me through all 5 steps", "Explain how to pitch this"],
            }
        )

    if any(k in q for k in ("step", "walkthrough", "tour", "guide", "explain everything", "how it works", "start")):
        return jsonify(_format_walkthrough_step(1, is_authed))

    if any(k in q for k in ("category", "categories", "dish", "menu item", "photo", "image", "veg", "sold out")):
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "Building Your Digital Menu",
                "reply": (
                    "1. First create Categories (e.g., Starters, Drinks) and set their Display Order.\n"
                    "2. Then open Menu Management to add dishes with price, Veg/Non-Veg label, Featured toggle, and JPG/PNG/WEBP food photos (up to 5 MB).\n"
                    "3. Out of stock? Click the Available button on any dish card to mark it Unavailable immediately."
                ),
                "action": {"label": "Open Menu Management", "url": url_for("menu_items")} if is_authed else None,
                "suggestions": ["Walk me through all 5 steps", "Open QR Code guide"],
            }
        )

    if any(k in q for k in ("order", "status", "table", "dine", "takeaway", "kitchen")):
        return jsonify(
            {
                "assistant_name": "Chef Basil",
                "title": "Managing Orders",
                "reply": (
                    "Customers choose Dine-in (with a Table Number) or Takeaway. All orders land in your Orders tab where you can "
                    "filter by date, type, or status and advance orders through Pending -> Accepted -> Preparing -> Ready -> Completed."
                ),
                "action": {"label": "View Orders", "url": url_for("orders")} if is_authed else None,
                "suggestions": ["How does WhatsApp ordering work?", "What should I do next?"],
            }
        )

    # 6. Friendly personalized fallback
    greeting = f"Hi {ctx['owner_name']}! " if ctx else "Hi there! "
    return jsonify(
        {
            "assistant_name": "Chef Basil",
            "title": "Chef Basil — MenuCraft AI Guide",
            "reply": (
                f"{greeting}I'm Chef Basil, your culinary tech guide. Ask me anything about pitching MenuCraft to restaurants, "
                "setting up categories & dishes, printing QR codes, or managing WhatsApp orders—or start the 5-step walkthrough below!"
            ),
            "suggestions": [
                "Walk me through all 5 steps",
                "Explain how to pitch this",
                "What should I do next?" if ctx else "How does WhatsApp ordering work?",
                "Explain this page",
            ],
        }
    )

