from flask import Response, render_template, request, redirect, url_for, flash
from models import Admin, Guest
from services import get_username_from_token, generate_guest_token, json_response
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy.exc import IntegrityError

def register_routes(app, db, bcrypt):


    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/invitation/", defaults={"token":None}, methods=["GET", "POST"])
    @app.route("/invitation/<token>", methods=["GET", "POST"])
    def invitation_preview(token):
        guest_name = get_username_from_token(token)
        wish_saved = False

        if request.method == "POST":
            submitted_name = (request.form.get("sender_name") or "").strip()
            if submitted_name:
                guest_name = submitted_name
            wish_saved = True
        return render_template(
            "invitation.html",
            guest_name=guest_name,
            wish_saved=wish_saved
        )

    @app.route("/login", methods=['GET', 'POST'])
    def login():
        if request.method == 'GET':
            return render_template("login.html")
        elif request.method == 'POST':
            username = "admin"
            password = request.form.get("password", "")

            user = Admin.query.filter(Admin.username == username).first()
            if user is None:
                return json_response({"error": "Admin not found."}, 404)

            if bcrypt.check_password_hash(user.password_hash, password):
                login_user(user)
                return redirect(url_for('admin'))
            else:
                flash("Incorrect password.", "error")
                return redirect(url_for("login"))

    @app.route("/logout", methods=['POST'])
    @login_required
    def logout():
        logout_user()
        return redirect(url_for('admin'))

    @app.route("/change_password", methods=['GET', 'POST'])
    @login_required
    def change_password():
        if request.method == 'GET':
            return render_template("change_password.html")
        elif request.method == 'POST':
            username = "admin"
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            if new_password != confirm_password:
                flash("New Password must match Confirm New Password.", "error")
                return redirect(url_for("change_password"))

            user = Admin.query.filter(Admin.username == username).first()
            if bcrypt.check_password_hash(user.password_hash, current_password):
                password_hash = bcrypt.generate_password_hash(new_password).decode("utf-8")
                user.password_hash = password_hash
                db.session.commit()
                return redirect(url_for('admin'))
            else:
                flash("Current Password is incorrect.", "error")
                return redirect(url_for("change_password"))

    @app.route("/admin")
    def admin():
        if not current_user.is_authenticated:
            return redirect(url_for('login'))
        page = request.args.get("page", 1, type=int)
        if page is None or page < 1:
            page = 1
        pagination = Guest.query.order_by(Guest.pid.asc()).paginate(
            page=page,
            per_page=100,
            error_out=False
        )
        return render_template(
            "admin.html", 
            guests=pagination.items,
            pagination=pagination
        )

    @app.route("/admin/guests", methods=['POST'])
    @login_required
    def create_guest():
        payload=request.get_json(silent=True) or request.form
        name = (payload.get("name") or "").strip()
        phone = (payload.get("phone") or "").strip() or None
        email = (payload.get("email") or "").strip() or None

        if not name:
            return json_response({"error": "Guest name is required."}, 400)

        token = generate_guest_token()

        guest = Guest(
            token=token,
            name=name,
            email=email,
            phone=phone
        )

        db.session.add(guest)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return json_response({"error": "Could not generate a unique token. Please retry."}, 409)
        return json_response(
            {
                "guest": {
                    "pid": guest.pid,
                    "token": guest.token,
                    "name": guest.name,
                    "email": guest.email or "",
                    "phone": guest.phone or "",
                    "wish": guest.wishes or ""
                }
            },
            201
        )

    @app.route("/admin/guests/<int:pid>", methods=['PATCH'])
    @login_required
    def update_guest(pid):
        payload=request.get_json(silent=True) or request.form
        name = (payload.get("name") or "").strip()
        phone = (payload.get("phone") or "").strip() or None
        email = (payload.get("email") or "").strip() or None

        if not name:
            return json_response({"error": "Guest name is required."}, 400)

        guest = Guest.query.filter_by(pid=pid).first()
        if guest is None:
            return json_response({"error": "Guest not found."}, 404)

        guest.name = name
        guest.phone = phone
        guest.email = email
        
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return json_response({"error": "Could not update guest. Please retry."}, 409)
        return json_response(
            {
                "guest": {
                    "pid": guest.pid,
                    "token": guest.token,
                    "name": guest.name,
                    "email": guest.email or "",
                    "phone": guest.phone or "",
                    "wish": guest.wishes or ""
                }
            },
            200
        )

    @app.route("/admin/guests/<int:pid>", methods=['DELETE'])
    @login_required
    def uninvite_guest(pid):
        confirm_name = (request.args.get("confirm_name") or "").strip()

        if not confirm_name:
            return json_response({"error": "Typing the Guest's name is required."}, 400)

        guest = Guest.query.filter_by(pid=pid).first()
        if guest is None:
            return json_response({"error": "Guest not found."}, 404)

        if confirm_name != guest.name:
            return json_response({"error": "Guest's name must be typed correctly."}, 400)

        db.session.delete(guest)
        
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return json_response({"error": "Could not delete guest. Please retry."}, 409)
        return json_response(
            {
                "guest": {
                    "pid": guest.pid,
                    "token": guest.token,
                    "name": guest.name,
                    "email": guest.email or "",
                    "phone": guest.phone or "",
                    "wish": guest.wishes or ""
                }
            },
            200
        )
