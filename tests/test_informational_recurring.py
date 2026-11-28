def test_recurring_list_does_not_create_transactions(client):
    csrf = client.post("/api/auth/register", json={"email": "list@example.com", "password": "correct horse", "display_name": "Ana"}).json()["csrf_token"]
    headers = {"X-CSRF-Token": csrf}
    account = client.post("/api/accounts", headers=headers, json={"name": "Cuenta", "account_type": "checking", "currency": "COP", "opening_balance": "100", "opening_balance_date": "2026-01-01"}).json()
    category = next(item for item in client.get("/api/categories").json() if item["name"] == "Alimentación")
    response = client.post("/api/recurring-payments", headers=headers, json={
        "transaction_type": "expense", "source_account_id": account["id"], "amount": "10",
        "category_id": category["id"], "description": "Suscripción", "frequency": "monthly",
        "day_of_month": 1, "start_date": "2026-01-01",
    })
    assert response.status_code == 201, response.text
    assert len(client.get("/api/recurring-payments").json()) == 1
    assert client.get("/api/transactions").json() == []
    assert client.get("/api/accounts").json()[0]["current_balance"] == "100"
