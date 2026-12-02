def register_and_login(client, email="a@example.com", password="secret123"):
    client.post("/register", json={"email":email, "password": password})
    response = client.post("/login", data={"username": email, "password": password})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def make_expense(amount=100.0, category="food", date="2026-11-10"):
    return {"amount": amount, "category": category, "date": date, "comment": "test"}

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_register_returns_user_without_password(client):
    response = client.post(
        "/register", json={"email": "a@example.com", "password": "secret123"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "a@example.com"
    assert "password" not in body
    assert "hashed_password" not in body

def test_register_duplicate_email(client):
    payload = {"email": "a@example.com", "password": "secret123"}
    client.post("/register", json=payload)
    response = client.post("/register", json=payload)
    assert response.status_code == 409

def test_login_wrong_password(client):
    client.post("/register", json={"email": "a@example.com", "password": "secret123"})
    response = client.post(
        "/login", data={"username": "a@example.com", "password": "wrong"}
    )
    assert response.status_code == 401

def test_expenses_require_auth(client):
    assert client.get("/expenses").status_code == 401
    assert client.post("/expenses", json=make_expense()).status_code == 401

def test_create_and_list_expense(client):
    headers = register_and_login(client)
    created = client.post("/expenses", json=make_expense(), headers=headers)
    assert created.status_code == 201
    assert created.json()["id"] == 1

    listed = client.get("/expenses", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

def test_validation_error(client):
    headers = register_and_login(client)
    response = client.post(
        "/expenses", json={**make_expense(), "amount": "abc"}, headers=headers
    )
    assert response.status_code == 422

def test_update_and_delete_expense(client):
    headers = register_and_login(client)
    client.post("/expenses", json=make_expense(), headers=headers)

    updated = client.put(
        "/expenses/1", json=make_expense(amount=250.0), headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["amount"] == 250.0

    assert client.delete("/expenses/1", headers=headers).status_code == 204
    assert client.get("/expenses/1", headers=headers).status_code == 404

def test_user_cannot_access_other_users_expense(client):
    headers_a = register_and_login(client, "a@example.com")
    headers_b = register_and_login(client, "b@example.com")

    client.post("/expenses", json=make_expense(), headers=headers_a)

    assert client.get("/expenses", headers=headers_b).json() == []
    assert client.get("/expenses/1", headers=headers_b).status_code == 404
    assert client.delete("/expenses/1", headers=headers_b).status_code == 404

def test_filter_by_category(client):
    headers = register_and_login(client)
    client.post("/expenses", json=make_expense(category="food"), headers=headers)
    client.post("/expenses", json=make_expense(category="transport"), headers=headers)

    response = client.get("/expenses", params={"category": "food"}, headers=headers)
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "food"

def test_stats(client):
    headers = register_and_login(client)
    client.post("/expenses", json=make_expense(100, "food", "2026-11-10"), headers=headers)
    client.post("/expenses", json=make_expense(50, "food", "2026-11-20"), headers=headers)
    client.post("/expenses", json=make_expense(30, "transport", "2026-12-01"), headers=headers)

    body = client.get("/expenses/stats", headers=headers).json()
    assert body["total"] == 180
    by_category = {item["category"]: item for item in body["by_category"]}
    assert by_category["food"]["total"] == 150
    assert by_category["food"]["count"] == 2
    assert [m["month"] for m in body["by_month"]] == ["2026-11", "2026-12"]