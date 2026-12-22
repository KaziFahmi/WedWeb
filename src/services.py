from models import Guest
import secrets
import json
from flask import Response
from io import BytesIO
from openpyxl import load_workbook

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
    # Exact header validation (A1:C1, no missing or extra columns)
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

        # Ignore trailing/blank spacer rows where all 3 cells are empty
        if raw_name is None and raw_email is None and raw_phone is None:
            continue

        # Clean the non trailing/blank rows
        name = str(raw_name).strip() if raw_name is not None else ""
        email = str(raw_email).strip() if raw_email is not None else ""
        phone = str(raw_phone).strip() if raw_phone is not None else ""

        # Ignore the rows where name was empty
        if not name:
            continue

        rows_to_import.append((row_idx, name, email or None, phone or None))
    # Enforce min 1 and max max_row entries (excluding label row)
    if len(rows_to_import) > max_row:
        raise ValueError(f"Maximum {max_row} entries allowed per import.")
    if not rows_to_import:
        raise ValueError("No guest rows found to import.")
    
    return rows_to_import