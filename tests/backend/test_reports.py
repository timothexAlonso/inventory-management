"""
Tests for the reports API endpoints (quarterly and monthly trends).

The reports endpoints accept the same filters as /api/orders, so the totals
they return must agree with the raw order list under each filter.
"""
import pytest


class TestReportsEndpoints:
    """Test suite for /api/reports/* endpoints."""

    def test_quarterly_unfiltered_matches_all_orders(self, client):
        """Quarterly order counts add up to the full order list."""
        orders = client.get("/api/orders").json()
        quarters = client.get("/api/reports/quarterly").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_monthly_unfiltered_matches_all_orders(self, client):
        """Monthly order counts add up to the full order list."""
        orders = client.get("/api/orders").json()
        months = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in months) == len(orders)

    def test_quarterly_warehouse_filter_matches_orders_endpoint(self, client):
        """Filtering by warehouse gives the same order count as /api/orders."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        quarters = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_monthly_warehouse_filter_matches_orders_endpoint(self, client):
        """Monthly totals under a warehouse filter agree with /api/orders."""
        orders = client.get("/api/orders?warehouse=London").json()
        months = client.get("/api/reports/monthly-trends?warehouse=London").json()

        assert sum(m["order_count"] for m in months) == len(orders)

    def test_monthly_month_filter_returns_only_that_month(self, client):
        """A month filter leaves a single month in the trend."""
        months = client.get("/api/reports/monthly-trends?month=2025-03").json()

        assert [m["month"] for m in months] == ["2025-03"]

    def test_quarterly_quarter_filter_returns_only_that_quarter(self, client):
        """A quarter filter (e.g. Q2-2025) leaves only that quarter in the report."""
        quarters = client.get("/api/reports/quarterly?month=Q2-2025").json()

        assert [q["quarter"] for q in quarters] == ["Q2-2025"]

    def test_quarterly_status_filter_matches_orders_endpoint(self, client):
        """Status filter is case-insensitive, like /api/orders."""
        orders = client.get("/api/orders?status=delivered").json()
        quarters = client.get("/api/reports/quarterly?status=delivered").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_monthly_category_filter_matches_orders_endpoint(self, client):
        """Category filter is case-insensitive, like /api/orders."""
        orders = client.get("/api/orders?category=sensors").json()
        months = client.get("/api/reports/monthly-trends?category=sensors").json()

        assert sum(m["order_count"] for m in months) == len(orders)

    def test_unknown_warehouse_returns_empty_list(self, client):
        """A filter that matches nothing gives an empty list, not an error."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")

        assert response.status_code == 200
        assert response.json() == []

    def test_combined_filters_narrow_results(self, client):
        """Combining filters never yields more orders than either filter alone."""
        warehouse_only = client.get("/api/reports/monthly-trends?warehouse=Tokyo").json()
        combined = client.get(
            "/api/reports/monthly-trends?warehouse=Tokyo&status=delivered"
        ).json()

        assert sum(m["order_count"] for m in combined) <= sum(
            m["order_count"] for m in warehouse_only
        )
