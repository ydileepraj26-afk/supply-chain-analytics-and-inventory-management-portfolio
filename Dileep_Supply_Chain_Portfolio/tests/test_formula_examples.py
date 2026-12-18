def test_reorder_point_example():
    average_daily_demand = 10
    lead_time_days = 7
    safety_stock = 30
    reorder_point = average_daily_demand * lead_time_days + safety_stock
    assert reorder_point == 100

def test_suggested_order_quantity_example():
    reorder_point = 100
    safety_stock = 30
    current_stock = 40
    suggested = max(0, reorder_point + safety_stock - current_stock)
    assert suggested == 90
