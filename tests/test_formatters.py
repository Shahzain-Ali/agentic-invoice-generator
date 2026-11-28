"""Turning a flat Google Sheet / Excel row into the invoice schema."""
from datetime import datetime

from backend.utils.formatters import format_google_sheet_row


def test_row_maps_to_invoice_schema():
    row = {
        "client_name": "  Acme Ltd ",
        "address": "1 Main St",
        "email": "billing@acme.example",
        "company_name": "Acme",
        "country": "Pakistan",
        "current_date": "2026-01-10",
        "due_date": "2026-01-24",
        "description": "Chatbot",
        "rate_per_hour": "50",
        "hours": "10",
    }
    result = format_google_sheet_row(row)
    assert result["client_information"]["client_name"] == "Acme Ltd"
    assert result["client_information"]["due_date"] == "2026-01-24"
    assert result["items"] == [{"description": "Chatbot", "rate_per_hour": 50.0, "hours": 10.0}]


def test_excel_serial_dates_are_converted():
    # 46030 is the Excel serial number for 2026-01-08.
    result = format_google_sheet_row({"current_date": 46030, "due_date": 46030})
    assert result["client_information"]["current_date"] == "2026-01-08"


def test_blank_or_bad_dates_fall_back_to_today():
    today = datetime.today().strftime("%Y-%m-%d")
    result = format_google_sheet_row({"current_date": "", "due_date": "next week"})
    assert result["client_information"]["current_date"] == today
    assert result["client_information"]["due_date"] == today


def test_missing_numbers_become_zero():
    result = format_google_sheet_row({})
    assert result["items"][0]["rate_per_hour"] == 0.0
    assert result["items"][0]["hours"] == 0.0
