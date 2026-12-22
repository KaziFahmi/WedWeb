from models import Guest

def get_username_from_token(token):
    fallback = "John Doe"
    if not token:
        return fallback
    guest = Guest.query.filter_by(token=token).first()
    return guest.name if guest is not None else fallback

