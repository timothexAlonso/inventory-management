"""
Tests for restocking API endpoints.
"""
import pytest

from main import demand_forecasts, CATEGORY_LEAD_TIME_DAYS, DEFAULT_LEAD_TIME_DAYS


def _forecast(sku):
    """Look up a demand forecast record by SKU."""
    return next(f for f in demand_forecasts if f["item_sku"] == sku)


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_zero_budget_returns_no_items(self, client):
        """A zero budget cannot buy anything."""
        response = client.get("/api/restocking/recommendations", params={"budget": 0})
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_negative_budget_rejected(self, client):
        """Negative budgets fail validation."""
        response = client.get("/api/restocking/recommendations", params={"budget": -1})
        assert response.status_code == 422

    def test_total_never_exceeds_budget(self, client):
        """Total cost must stay within the budget for a range of budgets."""
        for budget in [50, 999.99, 5000, 20000]:
            data = client.get(
                "/api/restocking/recommendations", params={"budget": budget}
            ).json()
            assert data["total_cost"] <= budget + 0.005
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01

    def test_items_ordered_by_gap_descending(self, client):
        """Largest demand gap is recommended first."""
        data = client.get(
            "/api/restocking/recommendations", params={"budget": 1000000}
        ).json()
        gaps = [item["gap"] for item in data["items"]]
        assert gaps == sorted(gaps, reverse=True)

    def test_items_without_gap_are_excluded(self, client):
        """Items already at or above forecast demand are not recommended."""
        data = client.get(
            "/api/restocking/recommendations", params={"budget": 1000000}
        ).json()
        skus = {item["sku"] for item in data["items"]}
        # BRG-102 has on-hand (160) above forecast (152), so no gap.
        assert "BRG-102" not in skus

    def test_partial_fill_recommends_largest_affordable_quantity(self, client):
        """When the full gap does not fit, the largest whole-unit quantity is used."""
        # FLT-405 gap is 450 at 9.80 each = 4410. A budget of 1000 covers 102 units.
        data = client.get(
            "/api/restocking/recommendations", params={"budget": 1000}
        ).json()
        flt = next(i for i in data["items"] if i["sku"] == "FLT-405")
        assert flt["gap"] == 450
        assert flt["recommended_quantity"] == 102
        assert abs(flt["line_cost"] - 102 * 9.80) < 0.01

    def test_line_cost_matches_quantity_times_unit_cost(self, client):
        """Each line cost equals recommended quantity times unit cost."""
        data = client.get(
            "/api/restocking/recommendations", params={"budget": 5000}
        ).json()
        for item in data["items"]:
            assert abs(item["line_cost"] - item["recommended_quantity"] * item["unit_cost"]) < 0.01

    def test_restock_recommendations_are_sku_linked_to_forecast(self, client):
        """Recommended unit costs come from the demand forecast data."""
        data = client.get(
            "/api/restocking/recommendations", params={"budget": 1000000}
        ).json()
        for item in data["items"]:
            assert item["unit_cost"] == _forecast(item["sku"])["unit_cost"]


class TestRestockOrders:
    """Test suite for POST and GET /api/restocking/orders."""

    def test_create_order_prices_on_server(self, client, reset_submitted_orders):
        """Totals are computed from server-side unit costs."""
        response = client.post(
            "/api/restocking/orders",
            json=[{"sku": "WDG-001", "quantity": 10}, {"sku": "SNR-420", "quantity": 5}],
        )
        assert response.status_code == 201

        order = response.json()
        expected_total = 10 * _forecast("WDG-001")["unit_cost"] + 5 * _forecast("SNR-420")["unit_cost"]
        assert abs(order["total_cost"] - round(expected_total, 2)) < 0.01
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")

    def test_lead_time_is_longest_category_in_order(self, client, reset_submitted_orders):
        """Order lead time is the slowest category among its items."""
        # Controllers (21 days) and Power Supplies (7 days) are both in this order.
        response = client.post(
            "/api/restocking/orders",
            json=[{"sku": "PSU-501", "quantity": 1}, {"sku": "CTL-330", "quantity": 1}],
        )
        order = response.json()
        assert order["lead_time_days"] == CATEGORY_LEAD_TIME_DAYS["Controllers"]
        assert order["lead_time_days"] == 21

    def test_expected_delivery_is_created_plus_lead_time(self, client, reset_submitted_orders):
        """Expected delivery date equals created date plus lead time days."""
        from datetime import date, timedelta

        order = client.post(
            "/api/restocking/orders", json=[{"sku": "WDG-001", "quantity": 1}]
        ).json()
        created = date.fromisoformat(order["created_date"])
        expected = date.fromisoformat(order["expected_delivery"])
        assert expected == created + timedelta(days=order["lead_time_days"])

    def test_empty_order_rejected(self, client, reset_submitted_orders):
        """An order with no lines is a bad request."""
        response = client.post("/api/restocking/orders", json=[])
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client, reset_submitted_orders):
        """SKUs not in the demand forecast are rejected."""
        response = client.post(
            "/api/restocking/orders", json=[{"sku": "NOPE-999", "quantity": 1}]
        )
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    def test_non_positive_quantity_rejected(self, client, reset_submitted_orders):
        """Zero or negative quantities fail validation."""
        response = client.post(
            "/api/restocking/orders", json=[{"sku": "WDG-001", "quantity": 0}]
        )
        assert response.status_code == 422

    def test_duplicate_sku_rejected(self, client, reset_submitted_orders):
        """The same SKU may not appear twice in one order."""
        response = client.post(
            "/api/restocking/orders",
            json=[{"sku": "WDG-001", "quantity": 1}, {"sku": "WDG-001", "quantity": 2}],
        )
        assert response.status_code == 400

    def test_get_orders_returns_submitted_newest_first(self, client, reset_submitted_orders):
        """Submitted orders are listed newest first."""
        first = client.post(
            "/api/restocking/orders", json=[{"sku": "WDG-001", "quantity": 1}]
        ).json()
        second = client.post(
            "/api/restocking/orders", json=[{"sku": "SNR-420", "quantity": 1}]
        ).json()

        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]

    def test_get_orders_empty_before_any_submission(self, client, reset_submitted_orders):
        """No submissions yields an empty list."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []
