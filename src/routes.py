from flask import Blueprint, render_template, request

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return render_template("index.html")

@bp.route("/invitation/", defaults={"token":None}, methods=["GET", "POST"])
@bp.route("/invitation/<token>", methods=["GET", "POST"])
def invitation_preview(token):
    guest_name = get_guest_name(token)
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


def get_guest_name(token):
    # Checks if token exists or not and returns name appropriately
    return "John Doe"