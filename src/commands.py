import click
from sqlalchemy import inspect


def register_commands(app, db, bcrypt):
    @app.cli.command("seed-admin")
    def seed_admin():
        from models import Admin

        inspector = inspect(db.engine)
        if not inspector.has_table("admin"):
            click.echo("Admin table does not exist yet; run 'flask db upgrade' first.")
            return

        username = "admin"
        default_password = "1234"

        if Admin.query.filter_by(username=username).first() is None:
            db.session.add(
                Admin(
                    username=username,
                    password_hash=bcrypt.generate_password_hash(default_password).decode("utf-8"),
                )
            )
            db.session.commit()
            click.echo(f"Seeded admin user '{username}'.")
