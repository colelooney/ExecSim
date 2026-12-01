from execsim.engine.order import Order, Side, OrderType, Limit
from execsim.engine.book import BookSide


def make_order(id_number, side=Side.BUY, shares=100, price=100, entry_time=0):
    return Order(
        id_number,
        side,
        OrderType.LIMIT,
        shares,
        entry_time=entry_time,
        event_time=0,
        price=price,
    )


def walk_forward(level):
    ids = []
    order = level.head_order
    while order is not None:
        ids.append(order.id_number)
        order = order.next_order
    return ids


def walk_backward(level):
    ids = []
    order = level.tail_order
    while order is not None:
        ids.append(order.id_number)
        order = order.prev_order
    return ids


def make_level(*share_counts):
    level = Limit(limit_price=100)
    orders = [make_order(i + 1, shares=s) for i, s in enumerate(share_counts)]
    for o in orders:
        level.append(o)
    return level, orders


def prices(side, depth):
    return [lvl.limit_price for lvl in side.top_levels(depth)]


def make_side(side, *price_list):
    book_side = BookSide(side)
    for i, p in enumerate(price_list, start=1):
        book_side.add(make_order(i, side=side, price=p))
    return book_side


def does_not_cross(engine):
    best_bid = engine.book.best_bid()
    best_ask = engine.book.best_ask()
    if best_bid is None:
        return True
    elif best_ask is None:
        return True
    elif best_bid < best_ask:
        return True
    else:
        return False


def make_market_order(id_number, *, side, shares=100, entry_time=0):
    return Order(
        id_number,
        side,
        OrderType.MARKET,
        shares,
        entry_time=entry_time,
        event_time=0,
        price=None,
    )
