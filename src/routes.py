from flask import render_template, request, redirect, url_for, flash, send_file
from models import Admin, Guest
from services import generate_guest_token, json_response, get_workbook_from_file, validate_header, get_rows_to_import, _parse_bool_param, _invitation_context
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy.exc import IntegrityError
from pathlib import Path

def register_routes(app, db, bcrypt):
    @app.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "GET":
            return render_template("index.html", **_invitation_context())

        payload = request.get_json(silent=True) or {}
        raw_query = payload.get("query")
        if not isinstance(raw_query, str):
            return json_response({"error": "Invalid lookup query."}, 400)

        query = raw_query.strip()
        if not query:
            return json_response({"error": "Please enter a name, email, or phone number."}, 400)

        lowered = query.lower()
        digits = "".join(ch for ch in query if ch.isdigit())

        guest = Guest.query.filter(
            db.or_(
                db.func.lower(Guest.email) == lowered,
                db.func.lower(Guest.name) == lowered,
                Guest.phone == query,
            )
        ).first()

        if guest is None and len(digits) >= 7:
            for candidate in Guest.query.filter(Guest.phone.isnot(None)).all():
                candidate_digits = "".join(ch for ch in candidate.phone if ch.isdigit())
                if candidate_digits and candidate_digits == digits:
                    guest = candidate
                    break

        if guest is None:
            return json_response({"matched": False}, 200)

        return json_response(
            {
                "matched": True,
                "guest_name": guest.name,
                "invitation_url": url_for("invitation_preview", token=guest.token),
            },
            200,
        )

    @app.route("/invitation/", defaults={"token":None}, methods=["GET", "PUT"])
    @app.route("/invitation/<token>", methods=["GET", "PUT"])
    def invitation_preview(token):
        if token is None:
            family_invited = _parse_bool_param(request.args.get("family"))
            return render_template(
                "invitation.html",
                **_invitation_context(
                    is_personalized=False,
                    guest_name="",
                    guest_pid="",
                    guest_wish="",
                    family_invited=family_invited
                )
            )

        guest = Guest.query.filter_by(token=token).first_or_404()

        if request.method == "GET":
            return render_template(
                "invitation.html",
                **_invitation_context(
                    is_personalized=True,
                    guest_name=guest.name,
                    guest_pid=guest.pid,
                    guest_wish=guest.wishes or "",
                    family_invited=guest.is_family_invited or False
                )
            )
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return json_response({"error": "Invalid JSON payload."}, 400)

        raw_wishes = payload.get("wishes")
        if not isinstance(raw_wishes, str):
            return json_response({"error": "Wishes must be text."}, 400)

        wishes = raw_wishes.strip()
        if not wishes:
            return json_response({"error": "Please write a message before sending."}, 400)

        if len(wishes) > 1000:
            return json_response({"error": "Message must be 1000 characters or fewer."}, 400)

        guest.wishes = wishes
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            return json_response({"error": "Could not save your wishes. Please try again."}, 500)

        return json_response(
            {
                "pid": guest.pid,
                "wishes": guest.wishes,
            },
            200,
        )
            
        

    @app.route("/login", methods=['GET', 'POST'])
    def login():
        if request.method == 'GET':
            return render_template("login.html", **_invitation_context())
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
            return render_template("change_password.html", **_invitation_context())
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
        is_family_invited = _parse_bool_param(payload.get("is_family_invited"))

        if not name:
            return json_response({"error": "Guest name is required."}, 400)

        token = generate_guest_token()

        guest = Guest(
            token=token,
            name=name,
            email=email,
            phone=phone,
            is_family_invited=is_family_invited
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
                    "is_family_invited": guest.is_family_invited or False,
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
        is_family_invited = _parse_bool_param(payload.get("is_family_invited"))

        if not name:
            return json_response({"error": "Guest name is required."}, 400)

        guest = Guest.query.filter_by(pid=pid).first()
        if guest is None:
            return json_response({"error": "Guest not found."}, 404)

        guest.name = name
        guest.phone = phone
        guest.email = email
        guest.is_family_invited = is_family_invited
        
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
                    "is_family_invited": guest.is_family_invited or False,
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
        EXPECTED_HEADERS = [
            "Name (String | Required)", 
            "Email (String | Optional)", 
            "Phone (String | Optional)", 
            "Is Family Invited? (Boolean | Optional | Default = FALSE)"
        ]
        MAX_IMPORT_ROWS = 500  
        
        upload = request.files.get("file")

        try:
            ws = get_workbook_from_file(upload)
        except ValueError as exc:
            return json_response({"error": str(exc)}, 400)
        
        if not validate_header(ws, EXPECTED_HEADERS):
            return json_response(
                {
                    "error": "Invalid columns. Row 1 must have exact headers: 'Name (String | Required)', 'Email (String | Optional)', 'Phone (String | Optional)' and 'Is Family Invited? (Boolean | Optional | Default = FALSE)' (no missing or extra columns)."
                },
                400,
            )

        try:
            rows_to_import = get_rows_to_import(ws, MAX_IMPORT_ROWS)
        except ValueError as exc:
            return json_response({"error": str(exc)}, 400)

        # Validate & build Guest objects with server-side tokens
        created_guests = []

        for _row_idx, name, email, phone, is_family_invited in rows_to_import:
            guest = Guest(
                token=generate_guest_token(),
                name=name,
                email=email,
                phone=phone,
                is_family_invited=is_family_invited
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
                        "is_family_invited": g.is_family_invited or False,
                        "wishes": g.wishes or "",
                    }
                    for g in created_guests
                ],
            },
            201,
        )
