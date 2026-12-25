from flask_login import UserMixin

from app import db

class Admin(db.Model, UserMixin):
    __tablename__ = "admin"

    pid = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String, nullable=False)

    def __repr__(self):
        return f'{self.username} (Admin)'

    def get_id(self):
        return str(self.pid)


class Guest(db.Model):
    __tablename__ = "guest"

    pid = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String, unique=True, index=True, nullable=False)
    name = db.Column(db.String, nullable=False)
    email = db.Column(db.String)
    phone = db.Column(db.String)
    wishes = db.Column(db.String)
    is_family_invited = db.Column(db.Boolean, nullable=False, default=False)

    def __repr__(self):
        return f'Guest: Name = {self.name}, Email: {self.email}, Phone: {self.phone}, Family_Invited: {self.is_family_invited}'
    