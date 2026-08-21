# Hotel RN — Hotel Management System

A full-stack hotel booking site: Flask backend + SQLite database, built on top
of your original HTML pages.

## How to run it

1. **Install Python 3.9+** if you don't already have it.
2. Open a terminal in this folder and create a virtual environment (recommended):
   ```
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # Mac/Linux
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Run the app:
   ```
   python app.py
   ```
5. Open **http://127.0.0.1:5000** in your browser.

The database (`instance/hotel.db`) and starter data (8 room types + an admin
account) are created automatically the first time you run the app.

## Default admin login

The admin account is created automatically the first time you run the app.
Set the username and password in `app.py`'s `seed_data()` function before
running it, or use `change_admin_password.py` to update it afterward.

Log in with this account and you'll be sent straight to `/admin` — the
dashboard for managing bookings, rooms, contact messages, and feedback.
**Change this password** (or edit it directly in `app.py`'s `seed_data()`
function) before showing this to anyone else.

## Project structure

```
hotel_management_system/
├── app.py                 # All routes (pages, auth, booking, admin)
├── models.py               # Database tables (User, Room, Booking, ContactMessage, Feedback)
├── requirements.txt
├── static/
│   ├── css/style.css       # All styling
│   └── js/script.js        # Small client-side helpers
├── templates/
│   ├── base.html           # Shared layout (nav, footer, flash messages)
│   ├── index.html          # Home page (was HMS.html)
│   ├── rooms.html          # Room listing (new — was linked but missing)
│   ├── service.html        # Services page (new — was linked but missing)
│   ├── aboutus.html
│   ├── contactus.html
│   ├── feedback.html
│   ├── booking.html
│   ├── booking_success.html
│   ├── my_bookings.html    # A guest's own bookings
│   ├── login.html
│   ├── signup.html         # New — your original site had no way to register
│   └── admin/               # Admin-only pages
│       ├── dashboard.html
│       ├── bookings.html
│       ├── rooms.html
│       ├── messages.html
│       └── feedback.html
└── instance/hotel.db       # SQLite database (created automatically)
```

## What changed from your original files, and why

- **Local image paths removed.** Your HTML had `<img src="C:\Users\HP\...">` —
  those only work on your own computer. I replaced them with styled CSS
  placeholder blocks so the site looks complete for everyone. See
  **"Adding your own photos"** below to swap in real images.
- **Missing pages created.** `rooms.html` and `service.html` were linked from
  your nav bar but never existed — I built both.
- **Missing CSS/JS created.** `style.css`, `login.css`, `script.js`, `login1.js`
  were referenced but not uploaded — I designed a full stylesheet from
  scratch (see the "Design" section below).
- **Fixed a duplicate `id="name"`** in the booking form (Full Name and Email
  had the same id, which breaks JavaScript/forms).
- **Login page rebuilt.** The original login button didn't submit anywhere
  and the inputs had no `name` attributes — both fixed, and hooked up to real
  authentication.
- **Added a signup page** — your original site let people log in but never
  sign up.
- **Booking payment field** — your form had a plain text box labeled
  "Payment," which doesn't actually process a payment (that requires a
  payment gateway like Razorpay/Stripe, which needs a business account).
  I replaced it with a note that payment is collected at the front desk. If
  you want online payments wired in later, that's a separate integration —
  happy to help when you're ready.

## How the backend works

- **Rooms** are stored in the database (not hardcoded in HTML) so the admin
  can add/remove room types without touching code.
- **Bookings** check real availability: each room type has a `total_rooms`
  count, and a booking is only accepted if fewer than that many rooms are
  already booked for overlapping dates.
- **Passwords** are hashed with Werkzeug's `generate_password_hash` — never
  stored as plain text.
- **Sessions** track logged-in users; `@login_required` and `@admin_required`
  decorators in `app.py` protect the relevant pages.

## Adding your own photos

Put image files in `static/images/`, then in a template replace a
`.room-card-image` div with a real `<img>` tag, e.g.:

```html
<img src="{{ url_for('static', filename='images/deluxe-room.jpg') }}" alt="Deluxe Room">
```

## Next steps you might want

- Real payment gateway integration (Razorpay is common in India)
- Email confirmation when a booking is placed
- Deploy it (Render and PythonAnywhere both have free tiers for Flask apps)
