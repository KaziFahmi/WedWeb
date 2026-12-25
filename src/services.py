from models import Guest
import secrets
import json
from flask import Response
from io import BytesIO
from openpyxl import load_workbook
import os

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

def get_workbook_from_file(file):
    if file is None or not file.filename:
        raise ValueError("No Excel file uploaded.")

    if not file.filename.lower().endswith(".xlsx"):
        raise ValueError("Only .xlsx files are supported.")

    try:
        wb = load_workbook(filename=BytesIO(file.read()), data_only=True)
    except Exception as exc:
        raise ValueError("Could not read the .xlsx file.") from exc

    ws = wb.active
    return ws

def validate_header(ws, expected_headers):
    # Exact header validation (A1:D1, no missing or extra columns)
    max_col = ws.max_column or 0
    headers = [
        (str(ws.cell(row=1, column=col).value).strip() if ws.cell(row=1, column=col).value is not None else "")
        for col in range(1, max_col + 1)
    ]
    # Trim trailing completely empty columns only if needed, or strictly reject extra non-empty headers
    while headers and headers[-1] == "":
        headers.pop()

    return False if headers != expected_headers else True

def get_rows_to_import(ws, max_row):
    # returns a valid, importable batch of 1-max_row rows
    rows_to_import = []
    for row_idx in range(2, (ws.max_row or 1) + 1):
        raw_name = ws.cell(row=row_idx, column=1).value
        raw_email = ws.cell(row=row_idx, column=2).value
        raw_phone = ws.cell(row=row_idx, column=3).value
        raw_is_family_invited = ws.cell(row=row_idx, column=4).value

        # Ignore trailing/blank spacer rows where all 3 cells are empty
        if raw_name is None and raw_email is None and raw_phone is None and raw_is_family_invited is None:
            continue

        # Clean the non trailing/blank rows
        name = str(raw_name).strip() if raw_name is not None else ""
        email = str(raw_email).strip() if raw_email is not None else ""
        phone = str(raw_phone).strip() if raw_phone is not None else ""
        is_family_invited = _parse_bool_param(raw_is_family_invited)

        # Ignore the rows where name was empty
        if not name:
            continue

        rows_to_import.append((row_idx, name, email or None, phone or None, is_family_invited or False))
    # Enforce min 1 and max max_row entries (excluding label row)
    if len(rows_to_import) > max_row:
        raise ValueError(f"Maximum {max_row} entries allowed per import.")
    if not rows_to_import:
        raise ValueError("No guest rows found to import.")
    
    return rows_to_import

def _parse_bool_param(value: bool | int | float | str | None) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}

def _invitation_context(**extra):
    groom_full = (os.getenv("GROOM_FULL_NAME") or "Groom").strip()
    groom_given = (os.getenv("GROOM_GIVEN_NAME") or groom_full).strip()
    groom_initial = (os.getenv("GROOM_INITIAL") or (groom_full[:1] if groom_full else "G")).strip()
    groom_father = (os.getenv("GROOM_FATHER_NAME") or "Father").strip()
    groom_mother = (os.getenv("GROOM_MOTHER_NAME") or "Mother").strip()

    bride_full = (os.getenv("BRIDE_FULL_NAME") or "Bride").strip()
    bride_given = (os.getenv("BRIDE_GIVEN_NAME") or bride_full).strip()
    bride_initial = (os.getenv("BRIDE_INITIAL") or (bride_full[:1] if bride_full else "B")).strip()
    bride_father = (os.getenv("BRIDE_FATHER_NAME") or "Father").strip()
    bride_mother = (os.getenv("BRIDE_MOTHER_NAME") or "Mother").strip()

    groom_contact_name = (os.getenv("GROOM_CONTACT_NAME") or "Groom Contact").strip()
    groom_contact_relation = (os.getenv("GROOM_CONTACT_RELATION") or "Family").strip()
    groom_contact_phone = (os.getenv("GROOM_CONTACT_PHONE") or "").strip()

    bride_contact_name = (os.getenv("BRIDE_CONTACT_NAME") or "Bride Contact").strip()
    bride_contact_relation = (os.getenv("BRIDE_CONTACT_RELATION") or "Family").strip()
    bride_contact_phone = (os.getenv("BRIDE_CONTACT_PHONE") or "").strip()

    event_display_date = (os.getenv("EVENT_DISPLAY_DATE") or "Event Date").strip()
    event_display_time = (os.getenv("EVENT_DISPLAY_TIME") or "Event Time").strip()
    event_footer_date = (os.getenv("EVENT_FOOTER_DATE") or event_display_date).strip()
    event_countdown_target = (os.getenv("EVENT_COUNTDOWN_TARGET") or "").strip()

    schedule_slots = [
        {
            "time": (os.getenv("EVENT_SLOT_1_TIME") or "07:00 PM").strip(),
            "title": (os.getenv("EVENT_SLOT_1_TITLE") or "Welcome Ceremony").strip(),
        },
        {
            "time": (os.getenv("EVENT_SLOT_2_TIME") or "08:00 PM").strip(),
            "title": (os.getenv("EVENT_SLOT_2_TITLE") or "Dinner").strip(),
        },
        {
            "time": (os.getenv("EVENT_SLOT_3_TIME") or "09:00 PM").strip(),
            "title": (os.getenv("EVENT_SLOT_3_TITLE") or "Celebration").strip(),
        },
    ]

    venue_name = (os.getenv("VENUE_NAME") or "Venue").strip()
    venue_address = (os.getenv("VENUE_ADDRESS") or "Address").strip()
    venue_maps_url = (os.getenv("VENUE_MAPS_URL") or "").strip()

    context = {
        "groom_full_name": groom_full,
        "groom_given_name": groom_given,
        "groom_initial": groom_initial,
        "groom_father_name": groom_father,
        "groom_mother_name": groom_mother,
        "bride_full_name": bride_full,
        "bride_given_name": bride_given,
        "bride_initial": bride_initial,
        "bride_father_name": bride_father,
        "bride_mother_name": bride_mother,
        "groom_contact_name": groom_contact_name,
        "groom_contact_relation": groom_contact_relation,
        "groom_contact_phone": groom_contact_phone,
        "groom_contact_tel": "".join(ch for ch in groom_contact_phone if ch.isdigit() or ch == "+"),
        "bride_contact_name": bride_contact_name,
        "bride_contact_relation": bride_contact_relation,
        "bride_contact_phone": bride_contact_phone,
        "bride_contact_tel": "".join(ch for ch in bride_contact_phone if ch.isdigit() or ch == "+"),
        "event_display_date": event_display_date,
        "event_display_time": event_display_time,
        "event_footer_date": event_footer_date,
        "event_countdown_target": event_countdown_target,
        "schedule_slots": schedule_slots,
        "venue_name": venue_name,
        "venue_address": venue_address,
        "venue_maps_url": venue_maps_url,
    }
    context.update(extra)
    return context
