import os
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Room, Booking, ContactMessage, Feedback

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-before-deploying"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "instance", "hotel.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ---------------------------------------------------------------------------
# Helpers / decorators
# ---------------------------------------------------------------------------

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session or not session.get("is_admin"):
            flash("Admin access only.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def current_user():
    if "user_id" in session:
        return User.query.get(session["user_id"])
    return None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    rooms = Room.query.order_by(Room.price_per_night).limit(4).all()
    return render_template("index.html", rooms=rooms)


@app.route("/rooms")
def rooms():
    all_rooms = Room.query.order_by(Room.price_per_night).all()
    return render_template("rooms.html", rooms=all_rooms)


@app.route("/about")
def about():
    return render_template("aboutus.html")


@app.route("/services")
def services():
    return render_template("service.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        message = request.form.get("message", "").strip()

        if not all([name, email, phone, message]):
            flash("Please fill in every field.", "error")
            return redirect(url_for("contact"))

        db.session.add(ContactMessage(name=name, email=email, phone=phone, message=message))
        db.session.commit()
        flash("Thanks! Your message has been sent.", "success")
        return redirect(url_for("contact"))

    return render_template("contactus.html")


@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        rating = request.form.get("rating", "").strip()

        if not all([name, email, message, rating]):
            flash("Please fill in every field.", "error")
            return redirect(url_for("feedback"))

        db.session.add(Feedback(name=name, email=email, message=message, rating=int(rating)))
        db.session.commit()
        flash("Thank you for your feedback!", "success")
        return redirect(url_for("feedback"))

    return render_template("feedback.html")


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not all([username, email, password, confirm]):
            flash("Please fill in every field.", "error")
            return redirect(url_for("signup"))

        if password != confirm:
            flash("Passwords do not match.", "error")
            return redirect(url_for("signup"))

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already registered.", "error")
            return redirect(url_for("signup"))

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            session["is_admin"] = user.is_admin
            flash(f"Welcome back, {user.username}!", "success")

            next_url = request.args.get("next")
            if user.is_admin:
                return redirect(url_for("admin_dashboard"))
            return redirect(next_url or url_for("home"))

        flash("Invalid username or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# Booking
# ---------------------------------------------------------------------------

@app.route("/booking", methods=["GET", "POST"])
@login_required
def booking():
    all_rooms = Room.query.order_by(Room.room_type).all()
    preselected_room_id = request.args.get("room_id", type=int)

    if request.method == "POST":
        full_name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        room_id = request.form.get("room_type", type=int)
        guests = request.form.get("guests", type=int)
        check_in_raw = request.form.get("check_in_date", "")
        check_out_raw = request.form.get("check_out_date", "")

        if not all([full_name, email, room_id, guests, check_in_raw, check_out_raw]):
            flash("Please fill in every field.", "error")
            return redirect(url_for("booking"))

        try:
            check_in = datetime.strptime(check_in_raw, "%Y-%m-%d").date()
            check_out = datetime.strptime(check_out_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid dates.", "error")
            return redirect(url_for("booking"))

        if check_in < date.today():
            flash("Check-in date cannot be in the past.", "error")
            return redirect(url_for("booking"))

        if check_out <= check_in:
            flash("Check-out date must be after check-in date.", "error")
            return redirect(url_for("booking"))

        room = Room.query.get(room_id)
        if room is None:
            flash("Please select a valid room type.", "error")
            return redirect(url_for("booking"))

        # Availability check: count overlapping, non-cancelled bookings for this room
        overlapping = Booking.query.filter(
            Booking.room_id == room_id,
            Booking.status != "cancelled",
            Booking.check_in < check_out,
            Booking.check_out > check_in,
        ).count()

        if overlapping >= room.total_rooms:
            flash(f"Sorry, no {room.room_type} is available for those dates.", "error")
            return redirect(url_for("booking"))

        new_booking = Booking(
            user_id=session["user_id"],
            room_id=room_id,
            full_name=full_name,
            email=email,
            check_in=check_in,
            check_out=check_out,
            guests=guests,
            status="pending",
        )
        db.session.add(new_booking)
        db.session.commit()

        flash("Booking successful! We look forward to hosting you.", "success")
        return redirect(url_for("booking_success"))

    return render_template("booking.html", rooms=all_rooms, preselected_room_id=preselected_room_id)


@app.route("/booking/success")
@login_required
def booking_success():
    return render_template("booking_success.html")


@app.route("/my-bookings")
@login_required
def my_bookings():
    user_bookings = Booking.query.filter_by(user_id=session["user_id"]).order_by(Booking.created_at.desc()).all()
    return render_template("my_bookings.html", bookings=user_bookings)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = {
        "total_bookings": Booking.query.count(),
        "pending_bookings": Booking.query.filter_by(status="pending").count(),
        "total_users": User.query.filter_by(is_admin=False).count(),
        "total_messages": ContactMessage.query.count(),
        "total_feedback": Feedback.query.count(),
    }
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(5).all()
    return render_template("admin/dashboard.html", stats=stats, recent_bookings=recent_bookings)


@app.route("/admin/bookings")
@admin_required
def admin_bookings():
    all_bookings = Booking.query.order_by(Booking.created_at.desc()).all()
    return render_template("admin/bookings.html", bookings=all_bookings)


@app.route("/admin/bookings/<int:booking_id>/status/<string:new_status>")
@admin_required
def admin_update_booking(booking_id, new_status):
    if new_status not in ("pending", "confirmed", "cancelled"):
        flash("Invalid status.", "error")
        return redirect(url_for("admin_bookings"))

    b = Booking.query.get_or_404(booking_id)
    b.status = new_status
    db.session.commit()
    flash(f"Booking #{b.id} marked as {new_status}.", "success")
    return redirect(url_for("admin_bookings"))


@app.route("/admin/rooms", methods=["GET", "POST"])
@admin_required
def admin_rooms():
    if request.method == "POST":
        room_type = request.form.get("room_type", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", type=int)
        total = request.form.get("total_rooms", type=int)
        image_filename = request.form.get("image_filename", "").strip() or None

        if not all([room_type, description, price, total]):
            flash("Please fill in every field.", "error")
        else:
            db.session.add(Room(
                room_type=room_type,
                description=description,
                price_per_night=price,
                total_rooms=total,
                image_filename=image_filename,
            ))
            db.session.commit()
            flash("Room added.", "success")
        return redirect(url_for("admin_rooms"))

    all_rooms = Room.query.order_by(Room.price_per_night).all()
    return render_template("admin/rooms.html", rooms=all_rooms)


@app.route("/admin/rooms/<int:room_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_room(room_id):
    room = Room.query.get_or_404(room_id)

    if request.method == "POST":
        room_type = request.form.get("room_type", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", type=int)
        total = request.form.get("total_rooms", type=int)
        image_filename = request.form.get("image_filename", "").strip() or None

        if not all([room_type, description, price, total]):
            flash("Please fill in every field.", "error")
            return redirect(url_for("admin_edit_room", room_id=room.id))

        room.room_type = room_type
        room.description = description
        room.price_per_night = price
        room.total_rooms = total
        room.image_filename = image_filename
        db.session.commit()

        flash("Room updated.", "success")
        return redirect(url_for("admin_rooms"))

    return render_template("admin/room_edit.html", room=room)


@app.route("/admin/rooms/<int:room_id>/delete")
@admin_required
def admin_delete_room(room_id):
    room = Room.query.get_or_404(room_id)
    db.session.delete(room)
    db.session.commit()
    flash("Room deleted.", "success")
    return redirect(url_for("admin_rooms"))


@app.route("/admin/messages")
@admin_required
def admin_messages():
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template("admin/messages.html", messages=messages)


@app.route("/admin/feedback")
@admin_required
def admin_feedback():
    all_feedback = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template("admin/feedback.html", feedback=all_feedback)


# ---------------------------------------------------------------------------
# Database seeding
# ---------------------------------------------------------------------------

def seed_data():
    """Create tables and seed starter rooms + a default admin account."""
    db.create_all()

    if Room.query.count() == 0:
        starter_rooms = [
            Room(room_type="Single Room", description="A cozy room with one bed, suitable for one person.", price_per_night=2000, total_rooms=8),
            Room(room_type="Twin Room", description="A room with two separate beds, suitable for two people.", price_per_night=18000, total_rooms=6),
            Room(room_type="Double Room", description="A room with one large bed, suitable for two people.", price_per_night=17000, total_rooms=6),
            Room(room_type="Family Room", description="A spacious room with extra beds, breakfast, Wi-Fi and gym access.", price_per_night=30000, total_rooms=4),
            Room(room_type="Deluxe Room", description="Breakfast, Wi-Fi and gym access included.", price_per_night=30000, total_rooms=5),
            Room(room_type="Executive Room", description="Breakfast, Wi-Fi, gym access and a private office.", price_per_night=38000, total_rooms=3),
            Room(room_type="Luxury Suite", description="Breakfast, Wi-Fi, gym access and a private balcony.", price_per_night=35000, total_rooms=3),
            Room(room_type="Presidential Suite", description="Breakfast, Wi-Fi, gym access, private balcony and a personal butler.", price_per_night=40000, total_rooms=2),
        ]
        db.session.bulk_save_objects(starter_rooms)

    if User.query.filter_by(username="admin").first() is None:
        admin = User(username="admin", email="admin@hotelrn.com", is_admin=True)
        admin.set_password("RRN9307")
        db.session.add(admin)

    db.session.commit()


if __name__ == "__main__":
    with app.app_context():
        seed_data()
    app.run(debug=True)
