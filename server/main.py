from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import date, timedelta
from pydantic import BaseModel, Field
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    category: str
    unit_cost: float
    quantity_on_hand: int

class RestockRecommendation(BaseModel):
    sku: str
    item_name: str
    category: str
    trend: str
    unit_cost: float
    quantity_on_hand: int
    forecasted_demand: int
    gap: int
    recommended_quantity: int
    line_cost: float

class RestockRecommendationResponse(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    items: List[RestockRecommendation]

class RestockLine(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class RestockOrderLine(BaseModel):
    sku: str
    item_name: str
    category: str
    quantity: int
    unit_cost: float
    line_total: float

class RestockOrder(BaseModel):
    id: str
    order_number: str
    status: str
    created_date: str
    lead_time_days: int
    expected_delivery: str
    total_cost: float
    lines: List[RestockOrderLine]

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

def report_orders(warehouse: Optional[str], category: Optional[str],
                  status: Optional[str], month: Optional[str]) -> list:
    """Orders for the reports endpoints, filtered with the same rules as /api/orders.

    Without this the Reports page ignored the global filter bar and always
    showed the full dataset.
    """
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in report_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends"""
    months = {}

    for order in report_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

# ---------------------------------------------------------------------------
# Restocking
# ---------------------------------------------------------------------------

# Supplier lead time in days, per category. Only the category name matters here;
# the lookup is fixed for the demo and not derived from any data file.
CATEGORY_LEAD_TIME_DAYS = {
    'Actuators': 14,
    'Circuit Boards': 10,
    'Controllers': 21,
    'Power Supplies': 7,
    'Sensors': 12,
}
DEFAULT_LEAD_TIME_DAYS = 14

# Orders submitted through the Restocking tab. Kept in a dedicated list (not
# mixed into the sales `orders` data) and reset whenever the server restarts.
submitted_orders: List[dict] = []

# Trend ranking used as a tiebreaker: items with rising demand come first.
TREND_RANK = {'increasing': 0, 'stable': 1, 'decreasing': 2}

def _find_forecast(sku: str) -> Optional[dict]:
    """Return the demand forecast record for a SKU, or None if unknown."""
    return next((f for f in demand_forecasts if f['item_sku'] == sku), None)

@app.get("/api/restocking/recommendations", response_model=RestockRecommendationResponse)
# Upper bound and allow_inf_nan=False: budget=inf passes ge=0 alone, then int(inf / cost)
# raises OverflowError and returns a 500. The UI slider tops out at 20000.
def get_restock_recommendations(budget: float = Query(..., ge=0, le=1_000_000_000, allow_inf_nan=False)):
    """Recommend restock quantities that fit within the budget.

    Gap = forecasted demand minus quantity on hand. Items with no gap are skipped.
    Items are taken greedily by largest gap first (rising trend breaks ties).
    If an item's full gap does not fit in the remaining budget, the largest
    whole-unit quantity that does fit is recommended instead. Later, cheaper
    items can still fit after a partial fill, so the loop does not stop early.
    """
    candidates = []
    for f in demand_forecasts:
        gap = max(f['forecasted_demand'] - f['quantity_on_hand'], 0)
        if gap > 0:
            candidates.append((f, gap))
    candidates.sort(key=lambda c: (-c[1], TREND_RANK.get(c[0]['trend'], 1)))

    remaining = budget
    items = []
    for f, gap in candidates:
        unit_cost = f['unit_cost']
        # Small epsilon guards against float error, e.g. 3 * 0.1 being 0.30000000000000004.
        affordable = int(remaining / unit_cost + 1e-9)
        qty = min(gap, affordable)
        if qty <= 0:
            continue
        line_cost = round(qty * unit_cost, 2)
        remaining = round(remaining - line_cost, 2)
        items.append(RestockRecommendation(
            sku=f['item_sku'],
            item_name=f['item_name'],
            category=f['category'],
            trend=f['trend'],
            unit_cost=unit_cost,
            quantity_on_hand=f['quantity_on_hand'],
            forecasted_demand=f['forecasted_demand'],
            gap=gap,
            recommended_quantity=qty,
            line_cost=line_cost,
        ))

    total = round(budget - remaining, 2)
    return RestockRecommendationResponse(
        budget=budget,
        total_cost=total,
        remaining_budget=remaining,
        items=items,
    )

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(lines: List[RestockLine]):
    """Submit a restocking order. Prices and lead time are computed on the server."""
    if not lines:
        raise HTTPException(status_code=400, detail="Order must contain at least one line")

    skus = [line.sku for line in lines]
    if len(set(skus)) != len(skus):
        raise HTTPException(status_code=400, detail="Duplicate SKUs in order")

    order_lines = []
    for line in lines:
        forecast = _find_forecast(line.sku)
        if forecast is None:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {line.sku}")
        # Price comes from the server's data, never from the client request.
        order_lines.append(RestockOrderLine(
            sku=forecast['item_sku'],
            item_name=forecast['item_name'],
            category=forecast['category'],
            quantity=line.quantity,
            unit_cost=forecast['unit_cost'],
            line_total=round(line.quantity * forecast['unit_cost'], 2),
        ))

    # Lead time is the longest lead time among the categories in the order,
    # because the whole order arrives together and waits on its slowest item.
    lead_time = max(CATEGORY_LEAD_TIME_DAYS.get(l.category, DEFAULT_LEAD_TIME_DAYS) for l in order_lines)

    today = date.today()
    sequence = len(submitted_orders) + 1
    order = {
        'id': f"rst-{sequence:04d}",
        'order_number': f"RST-{today:%Y%m%d}-{sequence:04d}",
        'status': 'Submitted',
        'created_date': today.isoformat(),
        'lead_time_days': lead_time,
        'expected_delivery': (today + timedelta(days=lead_time)).isoformat(),
        'total_cost': round(sum(l.line_total for l in order_lines), 2),
        'lines': [l.model_dump() for l in order_lines],
    }
    submitted_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """List submitted restocking orders, newest first."""
    return list(reversed(submitted_orders))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
