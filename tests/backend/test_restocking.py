"""Tests for the restocking endpoints."""
import pytest

import main


@pytest.fixture(autouse=True)
def clean_restock_orders():
    """Restock orders live in module-level memory; reset around each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockRecommendations:
    def test_zero_budget_returns_no_items(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["max_budget"] > 0

    def test_total_never_exceeds_budget(self, client):
        for budget in (50, 500, 5000, 100000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["remaining"] == pytest.approx(budget - data["total_cost"], abs=0.01)

    def test_decreasing_trend_excluded(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert all(i["trend"] != "decreasing" for i in data["items"])
        assert "MTR-304" not in [i["sku"] for i in data["items"]]

    def test_increasing_items_ranked_first(self, client):
        items = client.get("/api/restocking/recommendations?budget=100000").json()["items"]
        trends = [i["trend"] for i in items]
        assert trends == sorted(trends, key=lambda t: 0 if t == "increasing" else 1)

    def test_full_max_budget_covers_everything(self, client):
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()
        assert data["remaining"] == pytest.approx(0, abs=0.01)

    def test_negative_budget_rejected(self, client):
        assert client.get("/api/restocking/recommendations?budget=-1").status_code == 400

    @pytest.mark.parametrize("budget", ["inf", "-inf", "nan"])
    def test_non_finite_budget_rejected(self, client, budget):
        assert client.get(f"/api/restocking/recommendations?budget={budget}").status_code == 400

    def test_submitted_order_reduces_recommendations(self, client):
        before = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        full = client.get(f"/api/restocking/recommendations?budget={before}").json()
        payload = {"budget": full["budget"],
                   "items": [{"sku": i["sku"], "quantity": i["quantity"]} for i in full["items"]]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 201
        after = client.get(f"/api/restocking/recommendations?budget={before}").json()
        assert after["items"] == []
        assert after["max_budget"] == 0

    def test_partial_order_reduces_quantity(self, client):
        sku = "WDG-001"  # forecast gap is 150 units
        client.post("/api/restocking/orders",
                    json={"budget": 1000, "items": [{"sku": sku, "quantity": 40}]})
        items = client.get("/api/restocking/recommendations?budget=100000").json()["items"]
        assert next(i["quantity"] for i in items if i["sku"] == sku) == 110


class TestRestockOrders:
    def test_place_order_returns_lead_time(self, client):
        payload = {"budget": 1000, "items": [
            {"sku": "WDG-001", "quantity": 10}, {"sku": "BRG-102", "quantity": 2}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201
        order = response.json()
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == 10  # max of 5 and 10
        assert order["total_cost"] == pytest.approx(10 * 24.99 + 2 * 89.50)

    def test_over_budget_rejected(self, client):
        payload = {"budget": 10, "items": [{"sku": "WDG-001", "quantity": 10}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_unknown_sku_rejected(self, client):
        payload = {"budget": 1000, "items": [{"sku": "NOPE-1", "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_non_positive_quantity_rejected(self, client):
        payload = {"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 0}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_empty_order_rejected(self, client):
        assert client.post("/api/restocking/orders", json={"budget": 100, "items": []}).status_code == 400

    def test_orders_listed_newest_first(self, client):
        for qty in (1, 2):
            client.post("/api/restocking/orders",
                        json={"budget": 1000, "items": [{"sku": "WDG-001", "quantity": qty}]})
        orders = client.get("/api/restocking/orders").json()
        assert [o["items"][0]["quantity"] for o in orders] == [2, 1]

    def test_submitted_orders_not_in_main_orders(self, client):
        before = len(client.get("/api/orders").json())
        client.post("/api/restocking/orders",
                    json={"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 1}]})
        assert len(client.get("/api/orders").json()) == before
