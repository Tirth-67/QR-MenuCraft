# MenuCraft — Smart Digital Menu & QR Ordering Platform

MenuCraft is a modern, open-source web platform where restaurants, cafés, bakeries, hotels, and food businesses can build digital menus, generate printable QR codes, and accept customer orders directly through their dashboard and WhatsApp.

It has **two separate experiences**:
1. **Business Owner Dashboard** — Manage your restaurant profile, categories, dishes, food photos, QR codes, and live orders.
2. **Customer Digital Menu** — Guests scan a table QR code on their phone (no app or login needed), browse Veg/Non-Veg dishes, build a cart, and send their order to your WhatsApp & kitchen queue.

---

## Preview

### Landing Page & Chef Basil AI Guide (Light & Dark Themes)
| Light Theme | Dark Theme |
| :---: | :---: |
| ![MenuCraft Landing Page — Light](docs/screenshots/landing-page.png) | ![MenuCraft Landing Page — Dark](docs/screenshots/landing-dark.png) |

### Customer Digital Menu (Veg & Non-Veg + Live Cart)
| Light Theme | Dark Theme |
| :---: | :---: |
| ![Customer Digital Menu — Light](docs/screenshots/customer-menu-desktop.png) | ![Customer Digital Menu — Dark](docs/screenshots/customer-menu-dark.png) |

### Owner Dashboard & World Cuisines Explorer
| Owner Dashboard (Dark Theme) | Indian & World Cuisines (36 Dishes) |
| :---: | :---: |
| ![MenuCraft Owner Dashboard — Dark](docs/screenshots/dashboard-dark.png) | ![World Cuisines Showcase](docs/screenshots/world-cuisines.png) |

---

## Key Features

- **Simple 3-Step Setup:** Register → Add Categories & Dishes → Download Printable QR Code.
- **Chef Basil (Built-In AI Guide):** Friendly food-named assistant that explains every step of the website, provides a 30-second restaurant pitch script, checks your restaurant's live setup status, and recommends Indian & world Veg/Non-Veg dishes (100% local, zero paid APIs).
- **Indian & World Cuisines Library:** 36 curated Veg & Non-Veg dishes with local food photography across 17 cuisines (*Indian, Italian, Mexican, Chinese, Japanese, Thai, Korean, Middle Eastern, American, French, Greek, Spanish, Turkish, Vietnamese, British, Brazilian, and African*) with 1-click import into your menu.
- **Light & Dark Mode:** Smooth Light and Dark themes with persistent preference and a subtle culinary background across public pages, dashboard, and customer menus.
- **Smart Cart & WhatsApp Order Flow:** Calculates totals server-side, saves orders in SQLite with a unique reference (`MC-XXXXXX`), and generates an official `https://wa.me/...` order message for direct confirmation.
- **Printable QR Codes:** Generates branded PNG QR cards with your restaurant name and supports configurable `BASE_URL` for deployment.
- **Security Built In:** `Werkzeug` password hashing, `Flask-Login` sessions, global `Flask-WTF` CSRF protection, Pillow-verified image uploads, parameterized SQL queries, and strict per-restaurant ownership isolation.

---

## Tech Stack

- **Backend:** Python 3.13, Flask 3.1, Flask-Login, Flask-WTF, Werkzeug
- **Database:** SQLite (`sqlite3` with `PRAGMA foreign_keys = ON`)
- **QR & Images:** `qrcode[pil]`, Pillow
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Testing:** `pytest`

---

## Quick Start (Windows PowerShell)

1. **Clone the repository and open the folder:**
   ```powershell
   git clone https://github.com/Tirth-67/QR-MenuCraft.git
   cd QR-MenuCraft
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Run the website locally:**
   ```powershell
   python app.py
   ```
   Open **http://127.0.0.1:5000/** in your browser.

5. **Run the automated tests:**
   ```powershell
   pytest -v
   ```

---

## QR Codes & WhatsApp Notes

- **Local vs Deployed QR Codes:** By default, `BASE_URL` is `http://127.0.0.1:5000` for local testing. When deploying to a live domain, set `$env:BASE_URL="https://yourdomain.com"` before starting Flask and click **Regenerate QR Code** in the dashboard.
- **WhatsApp Ordering:** MenuCraft does not process online payments; orders are saved as `Pending` requests in SQLite and sent via `wa.me` so the customer and restaurant can confirm directly.

---

## Project Structure

```text
├── app.py                  # Flask application factory & routes
├── auth.py                 # Registration, login, logout & session loader
├── database.py             # SQLite schema & parameterized query helpers
├── assistant.py            # Chef Basil built-in personalized AI guide
├── cuisine_catalog.py      # 36 Indian & World Veg/Non-Veg dishes
├── qr_service.py           # Branded QR PNG generator
├── utils.py                # Upload validation & WhatsApp wa.me formatter
├── requirements.txt        # Python dependencies
├── docs/screenshots/       # Website preview screenshots
├── static/
│   ├── css/                # Stylesheets (Light & Dark themes)
│   ├── js/                 # Cart, Dashboard & Chef Basil scripts
│   └── images/             # Verified food & background photography
├── templates/              # Jinja2 HTML templates
└── tests/                  # Pytest integration suite
```
