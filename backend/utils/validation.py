"""Validate invoice data before it reaches the agents.

Checks required client fields, email and date formats, and line items, then
computes each item's price, the subtotal and the grand total.
"""
import json
import re
from datetime import datetime

_EMAIL_RE = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$")
REQUIRED_CLIENT_FIELDS = ("client_name", "address", "country", "due_date")
REQUIRED_ITEM_FIELDS = ("description", "rate_per_hour", "hours")


def validate_invoice_data(data_json: str) -> dict:
    """Validate an invoice JSON string and return it as a dict with totals filled in.

    Raises:
        ValueError: with a readable message when any check fails.
    """
    try:
        data = json.loads(data_json)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON format") from None

    client_info = data.get("client_information", {})
    for field in REQUIRED_CLIENT_FIELDS:
        if field not in client_info:
            raise ValueError(f"Missing required client field: {field}")

    # Email is optional, but must be valid when present.
    email = client_info.get("email", "")
    if email and not _EMAIL_RE.match(email):
        raise ValueError("Invalid email format")

    due_date = client_info.get("due_date")
    current_date = client_info.get("current_date")
    if not due_date or not current_date:
        raise ValueError("Missing due_date or current_date")
    try:
        datetime.strptime(due_date, "%Y-%m-%d")
        datetime.strptime(current_date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format — must be YYYY-MM-DD") from None

    items = data.get("items", [])
    if not isinstance(items, list) or len(items) == 0:
        raise ValueError("Items array must be non-empty")

    subtotal = 0.0
    for item in items:
        if not all(k in item for k in REQUIRED_ITEM_FIELDS):
            raise ValueError("Item missing required fields")
        if not isinstance(item["rate_per_hour"], (int, float)):
            raise ValueError("rate_per_hour must be a number")
        if not isinstance(item["hours"], (int, float)):
            raise ValueError("hours must be a number")
        if item["hours"] <= 0:
            raise ValueError("Hours must be greater than 0")

        item["price"] = round(item["rate_per_hour"] * item["hours"], 2)
        subtotal += item["price"]

    # No tax yet, so the grand total equals the subtotal.
    data["subtotal"] = round(subtotal, 2)
    data["grand_total"] = round(subtotal, 2)
    return data
