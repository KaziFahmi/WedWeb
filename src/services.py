from models import Guest
import secrets
import json
from flask import Response

def get_username_from_token(token):
    fallback = "John Doe"
    if not token:
        return fallback
    guest = Guest.query.filter_by(token=token).first()
    return guest.name if guest is not None else fallback

def generate_guest_token():
    return secrets.token_urlsafe(16)

def json_response(payload: dict, status: int = 200) -> Response:
    return Response(
        json.dumps(payload),
        status=status,
        mimetype="application/json",
    )