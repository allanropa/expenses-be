from datetime import date
from decimal import Decimal

from app.domain.loans import amortization_schedule, monthly_rate_from_effective_annual


def test_effective_annual_rate_and_fixed_schedule_reconcile():
    monthly = monthly_rate_from_effective_annual(Decimal("0.1268250301"))
    assert abs(monthly - Decimal("0.01")) < Decimal("0.0000001")
    monthly, schedule = amortization_schedule(Decimal("1000000"), "COP", Decimal("0.1268250301"), 12, date(2026, 2, 15))
    assert len(schedule) == 12
    assert sum(item.principal for item in schedule) == Decimal("1000000")
    assert schedule[0].total == schedule[1].total
    assert schedule[-1].due_date == date(2027, 1, 15)


def register(client):
    return client.post(
        "/api/auth/register",
        json={"email": "loan@example.com", "password": "correct horse", "display_name": "Loan User"},
    ).json()["csrf_token"]


def test_received_loan_can_skip_income_and_accept_extra_principal_payment(client):
    csrf = register(client)
    account = client.post(
        "/api/accounts",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Cuenta", "account_type": "checking", "currency": "COP", "opening_balance": "2000000", "opening_balance_date": "2026-01-01"},
    ).json()
    loan = client.post(
        "/api/loans",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Préstamo personal",
            "principal_amount": "1000000",
            "currency": "COP",
            "annual_effective_rate": "0.1268250301",
            "term_months": 12,
            "start_date": "2026-01-01",
            "first_payment_date": "2026-02-01",
            "source_account_id": account["id"],
            "record_as_income": False,
        },
    )
    assert loan.status_code == 201, loan.text
    assert loan.json()["outstanding_principal"] == "1000000"
    assert client.get(f"/api/accounts/{account['id']}").json()["current_balance"] == "3000000"
    payment = client.post(
        f"/api/loans/{loan.json()['id']}/payments",
        headers={"X-CSRF-Token": csrf},
        json={"source_account_id": account["id"], "payment_date": "2026-02-01", "extra_principal": "100000"},
    )
    assert payment.status_code == 201, payment.text
    assert Decimal(payment.json()["extra_principal"]) == Decimal("100000")
    assert Decimal(client.get(f"/api/loans/{loan.json()['id']}").json()["outstanding_principal"]) < Decimal("1000000")
    transactions = client.get("/api/transactions").json()
    payment_txs = [t for t in transactions if t["transaction_type"] == "payment"]
    assert len(payment_txs) == 1
    assert Decimal(payment_txs[0]["amount"]) > 0
    assert "capital" in payment_txs[0]["description"]
    balance = client.get(f"/api/accounts/{account['id']}").json()["current_balance"]
    changed = client.patch(
        f"/api/transactions/{payment_txs[0]['id']}",
        headers={"X-CSRF-Token": csrf},
        json={"transaction_date": "2026-03-03"},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["transaction_date"] == "2026-03-03"
    assert client.get(f"/api/accounts/{account['id']}").json()["current_balance"] == balance
    movements = client.get(f"/api/accounts/{account['id']}/movements").json()
    assert any(item["effective_date"] == "2026-03-03" for item in movements)
    assert client.get(f"/api/loans/{loan.json()['id']}/payments").json()[0]["date"] == "2026-02-01"
    assert client.patch(
        f"/api/transactions/{payment_txs[0]['id']}",
        headers={"X-CSRF-Token": csrf},
        json={"transaction_date": None},
    ).status_code == 422


def test_loan_payment_with_extra_charge(client):
    csrf = register(client)
    headers = {"X-CSRF-Token": csrf}
    account = client.post(
        "/api/accounts",
        headers=headers,
        json={"name": "Cuenta", "account_type": "checking", "currency": "COP",
              "opening_balance": "2000000", "opening_balance_date": "2026-01-01"},
    ).json()
    category = client.get("/api/categories").json()[0]
    loan = client.post(
        "/api/loans",
        headers=headers,
        json={"name": "Préstamo", "principal_amount": "1000000", "currency": "COP",
              "annual_effective_rate": "0.12", "term_months": 12, "start_date": "2026-01-01",
              "first_payment_date": "2026-02-01", "source_account_id": account["id"]},
    )
    assert loan.status_code == 201, loan.text
    payment = client.post(
        f"/api/loans/{loan.json()['id']}/payments",
        headers=headers,
        json={"source_account_id": account["id"], "payment_date": "2026-02-01",
              "extra_charges": [{"amount": "1000", "category_id": category["id"], "description": "Insurance"}]},
    )
    assert payment.status_code == 201, payment.text
    transactions = client.get("/api/transactions").json()
    assert any(t["payment_component_type"] == "loan_extra_charge" and t["description"] == "Insurance"
               for t in transactions)


def test_schedule_fields_are_immutable_and_closing_removes_unpaid_installments(client):
    csrf = register(client)
    loan = client.post(
        "/api/loans",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Préstamo fijo",
            "principal_amount": "1000000",
            "currency": "COP",
            "annual_effective_rate": "0.12",
            "term_months": 12,
            "start_date": "2026-01-01",
            "first_payment_date": "2026-02-01",
        },
    )
    assert loan.status_code == 201, loan.text
    loan_id = loan.json()["id"]
    update = client.patch(
        f"/api/loans/{loan_id}",
        headers={"X-CSRF-Token": csrf},
        json={"term_months": 24},
    )
    assert update.status_code == 422
    closed = client.post(f"/api/loans/{loan_id}/close", headers={"X-CSRF-Token": csrf})
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "archived"
    assert closed.json()["installments"] == []
