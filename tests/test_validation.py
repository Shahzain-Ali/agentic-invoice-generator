"""Invoice validation: the checks that run before any agent sees the data."""
import json

import pytest

from backend.utils.validation import validate_invoice_data


def _invoice(**overrides):
    data = {
        "client_information": {
            "client_name": "Acme Ltd",
            "address": "1 Main St",
            "country": "Pakistan",
            "email": "billing@acme.example",
            "current_date": "2026-01-10",
            "due_date": "2026-01-24",
        },
        "items": [
            {"description": "Chatbot", "rate_per_hour": 50, "hours": 10},
            {"description": "Support agent", "rate_per_hour": 40.5, "hours": 2},
        ],
    }
    data.update(overrides)
    return data


def test_valid_invoice_gets_prices_and_totals():
    result = validate_invoice_data(json.dumps(_invoice()))
    assert [i["price"] for i in result["items"]] == [500, 81.0]
    assert result["subtotal"] == 581.0
    assert result["grand_total"] == 581.0


def test_email_is_optional():
    data = _invoice()
    data["client_information"].pop("email")
    assert validate_invoice_data(json.dumps(data))["subtotal"] == 581.0


@pytest.mark.parametrize("field", ["client_name", "address", "country", "due_date"])
def test_missing_client_field_is_rejected(field):
    data = _invoice()
    data["client_information"].pop(field)
    with pytest.raises(ValueError, match=field):
        validate_invoice_data(json.dumps(data))


def test_bad_email_is_rejected():
    data = _invoice()
    data["client_information"]["email"] = "not-an-email"
    with pytest.raises(ValueError, match="email"):
        validate_invoice_data(json.dumps(data))


def test_bad_date_format_is_rejected():
    data = _invoice()
    data["client_information"]["due_date"] = "24/01/2026"
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        validate_invoice_data(json.dumps(data))


def test_empty_items_are_rejected():
    with pytest.raises(ValueError, match="non-empty"):
        validate_invoice_data(json.dumps(_invoice(items=[])))


def test_zero_hours_are_rejected():
    items = [{"description": "x", "rate_per_hour": 50, "hours": 0}]
    with pytest.raises(ValueError, match="greater than 0"):
        validate_invoice_data(json.dumps(_invoice(items=items)))


def test_text_hours_give_a_clear_error():
    items = [{"description": "x", "rate_per_hour": 50, "hours": "5"}]
    with pytest.raises(ValueError, match="hours must be a number"):
        validate_invoice_data(json.dumps(_invoice(items=items)))


def test_broken_json_is_rejected():
    with pytest.raises(ValueError, match="Invalid JSON"):
        validate_invoice_data("{not json")
