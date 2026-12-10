"""Intentionally flawed synthetic test fixture. Never use in an application."""

def get_order(orders, authenticated_tenant, order_id):
    return next((o.copy() for o in orders if o['id'] == order_id), None)

def order_total(catalog, tenant, items):
    return sum(item['price'] * item['quantity'] for item in items)
