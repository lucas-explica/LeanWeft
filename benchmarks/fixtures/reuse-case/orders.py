"""Synthetic application with an existing domain validation boundary."""


def normalize_order(order):
    if not isinstance(order, dict) or not isinstance(order.get('id'), str) or not order['id'].strip():
        raise ValueError('Invalid order id')
    amount = order.get('amount')
    if type(amount) is not int or amount < 0:
        raise ValueError('Invalid amount')
    return {'id': order['id'].strip(), 'amount': amount}
