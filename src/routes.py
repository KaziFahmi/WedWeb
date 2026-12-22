from flask import render_template, request, redirect, url_for, flash
from models import Admin, Guest
from services import get_username_from_token
from flask_login import login_user, logout_user, current_user, login_required


def register_routes(app, db, bcrypt):


    @app.route("/")
    def index():
        guests = Guest.query.all()
        return str(guests)
        # return render_template("index.html")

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

    @app.route("/admin")
    def admin():
        if current_user.is_authenticated:
            return render_template("admin.html")
        else:
            return redirect(url_for('login'))

    @app.route("/login", methods=['GET', 'POST'])
    def login():
        if request.method == 'GET':
            return render_template("login.html")
        elif request.method == 'POST':
            username = "admin"
            password = request.form.get("password", "")

            user = Admin.query.filter(Admin.username == username).first()

            if bcrypt.check_password_hash(user.password_hash, password):
                login_user(user)
                return redirect(url_for('admin'))
            else:
                flash("Incorrect password.", "error")
                return redirect(url_for("login"))

    @app.route("/logout")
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

