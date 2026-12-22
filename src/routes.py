from flask import render_template, request, redirect, url_for, flash, send_file
from models import Admin, Guest
from services import get_username_from_token, generate_guest_token, json_response, get_workbook_from_file, validate_header, get_rows_to_import
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy.exc import IntegrityError
from pathlib import Path

def register_routes(app, db, bcrypt):
    @app.route("/", methods=['GET', 'POST'])
    def index():
        if request.method == "POST":
            EXPECTED_HEADERS = ["Name", "Email", "Phone"]
            MAX_IMPORT_ROWS = 500  
            
            upload = request.files.get("file")
            wb = get_workbook_from_file(upload)
            if validate_header(wb, EXPECTED_HEADERS) == False:
                return json_response(
                    {
                        "error": "Invalid columns. Row 1 must have exact headers: Name, Email, Phone (no missing or extra columns)."
                    },
                    400,
                )
            rows_to_import = get_rows_to_import(wb, MAX_IMPORT_ROWS)

            # Validate & build Guest objects with server-side tokens
            created_guests = []
            skipped = 0
    
            for _row_idx, name, email, phone in rows_to_import:
                if not name:
                    skipped += 1
                    continue
    
                guest = Guest(
                    token=generate_guest_token(),
                    name=name,
                    email=email,
                    phone=phone,
                )
                db.session.add(guest)
                created_guests.append(guest)
    
            if not created_guests:
                db.session.rollback()
                return json_response(
                    {"error": "All rows were missing a Name and were skipped."},
                    400,
                )
    
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                return json_response(
                    {"error": "Token collision occurred during import. Please retry."},
                    409,
                )
    
            return json_response(
                {
                    "created": [
                        {
                            "pid": g.pid,
                            "token": g.token,
                            "name": g.name,
                            "email": g.email or "",
                            "phone": g.phone or "",
                            "wishes": g.wishes or "",
                        }
                        for g in created_guests
                    ],
                    "skipped": skipped,
                },
                201,
            )
        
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

    @app.route("/admin/guests/template", methods=['GET'])
    @login_required
    def download_guest_template():
        filepath = Path(app.root_path) / "static" / "templates" / "guest_template.xlsx"
        return send_file(
            path_or_file=filepath,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

    @app.route("/admin/guests/import", methods=["POST"])
    @login_required
    def import_guests_excel():
        EXPECTED_HEADERS = ["Name", "Email", "Phone"]
        MAX_IMPORT_ROWS = 500  
        
        upload = request.files.get("file")

        try:
            ws = get_workbook_from_file(upload)
        except ValueError as exc:
            return json_response({"error": str(exc)}, 400)
        
        if not validate_header(ws, EXPECTED_HEADERS):
            return json_response(
                {
                    "error": "Invalid columns. Row 1 must have exact headers: Name, Email, Phone (no missing or extra columns)."
                },
                400,
            )

        try:
            rows_to_import = get_rows_to_import(ws, MAX_IMPORT_ROWS)
        except ValueError as exc:
            return json_response({"error": str(exc)}, 400)

        # Validate & build Guest objects with server-side tokens
        created_guests = []

        for _row_idx, name, email, phone in rows_to_import:
            guest = Guest(
                token=generate_guest_token(),
                name=name,
                email=email,
                phone=phone,
            )
            db.session.add(guest)
            created_guests.append(guest)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return json_response(
                {"error": "Token collision occurred during import. Please retry."},
                409,
            )

        return json_response(
            {
                "created": [
                    {
                        "pid": g.pid,
                        "token": g.token,
                        "name": g.name,
                        "email": g.email or "",
                        "phone": g.phone or "",
                        "wishes": g.wishes or "",
                    }
                    for g in created_guests
                ],
            },
            201,
        )
