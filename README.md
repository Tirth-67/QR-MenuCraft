# MenuCraft — Smart Digital Menu & QR Ordering

**MenuCraft** lets restaurants, cafés, bakeries, and food businesses create a digital menu, print a table QR code, and receive orders straight to their dashboard and WhatsApp—with **no app downloads** and **no commissions**.

It includes **two separate experiences**:
- **Owner Dashboard** — Set up your restaurant, categories, dishes, photos, QR codes, and live orders.
- **Customer Menu** — Guests scan a QR code, browse Veg/Non-Veg dishes, add to cart, and send their order on WhatsApp.

---

## Preview

### Landing Page & Chef Basil AI Guide
| Light Theme | Dark Theme |
| :---: | :---: |
| ![MenuCraft Landing Page — Light](docs/screenshots/landing-page.png) | ![MenuCraft Landing Page — Dark](docs/screenshots/landing-dark.png) |

### Customer Digital Menu
| Light Theme | Dark Theme |
| :---: | :---: |
| ![Customer Digital Menu — Light](docs/screenshots/customer-menu-desktop.png) | ![Customer Digital Menu — Dark](docs/screenshots/customer-menu-dark.png) |

### Owner Dashboard & World Cuisines Explorer
| Owner Dashboard (Dark Theme) | Indian & World Cuisines (36 Dishes) |
| :---: | :---: |
| ![MenuCraft Owner Dashboard — Dark](docs/screenshots/dashboard-dark.png) | ![World Cuisines Showcase](docs/screenshots/world-cuisines.png) |

---

## How It Works (3 Simple Steps)

1. **Create Your Menu** — Sign up, add your WhatsApp number, and add dishes with prices and photos.
2. **Print Your QR Code** — Download your restaurant's branded QR card and place it on tables.
3. **Receive Orders** — Guests scan, order (Dine-in or Takeaway), and confirm via WhatsApp while you track statuses in your dashboard.

---

## Key Features

### For Restaurant Owners
- **Easy Menu Builder** — Create categories, upload food photos, set Veg/Non-Veg tags, and hide sold-out items in 1 click.
- **1-Click World Cuisines** — Browse 36 ready-to-use Indian and world dishes with real photos across 17 cuisines and add them to your menu instantly.
- **Printable QR Codes** — Generate, download (PNG), and print QR cards branded with your restaurant name.
- **Order Tracking** — Filter orders by date, type, or status (`Pending` → `Accepted` → `Preparing` → `Ready` → `Completed`).
- **Chef Basil (AI Guide)** — Built-in assistant that explains every step, gives a 30-second pitch script for restaurants, and suggests food ideas (100% free & local).

### For Customers
- **No App or Sign-Up** — Opens directly in any smartphone browser from a QR scan.
- **Fast Search & Veg Filter** — Filter by category, search dishes, or tap **Veg Only**.
- **Simple Cart & WhatsApp Checkout** — Choose Dine-in (with table number) or Takeaway and send a pre-filled WhatsApp order message.
- **Light & Dark Mode** — Switch cleanly between warm cream and espresso dark themes anytime.

---

## Tech Stack

- **Backend:** Python 3.13, Flask, Flask-Login, Flask-WTF, Werkzeug
- **Database:** SQLite (`sqlite3` with foreign keys enabled)
- **QR & Images:** `qrcode[pil]`, Pillow
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Testing:** `pytest`

---

## Run Locally (Windows PowerShell)

```powershell
git clone https://github.com/Tirth-67/QR-MenuCraft.git
cd QR-MenuCraft
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000/** in your browser.

To run the automated tests:

```powershell
pytest -v
```

> **Note:** Local QR codes use `http://127.0.0.1:5000` for testing on your computer. When deploying to a real website, set `$env:BASE_URL="https://your-domain.com"` and click **Regenerate QR Code** in the dashboard. No online payments are processed—orders are confirmed via WhatsApp.

---

## Project Files

```text
├── app.py                  # Main Flask routes & dashboard logic
├── auth.py                 # Owner registration, login & sessions
├── database.py             # SQLite tables & queries
├── assistant.py            # Chef Basil built-in AI guide
├── cuisine_catalog.py      # 36 Indian & World Veg/Non-Veg dishes
├── qr_service.py           # Printable PNG QR code generator
├── utils.py                # Upload checks & WhatsApp link builder
├── requirements.txt        # Python packages
├── docs/screenshots/       # Light & Dark theme preview images
├── static/                 # CSS, JS, food photos & background image
├── templates/              # HTML pages
└── tests/                  # Automated pytest suite
```
