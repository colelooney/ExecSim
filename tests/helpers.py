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
    ids, seen = [], set()
    order = level.tail_order
    while order is not None:
        assert id(order) not in seen, f'Cycle in queue at order {order.id_number}'
        seen.add(id(order))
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

def check_level(level, price, side,orders):
    """Check one price level's queue and return the number of orders in it."""
    forward = walk_forward(level)
    assert forward == walk_backward(level)[::-1], f"level {price}: forward/backward walks disagree"
    assert level.order_count == len(forward), f"level {price}: order_count {level.order_count} != {len(forward)}"
    assert level.head_order is not None, f"level {price}: empty level left in book"

    order = level.head_order
    assert order.prev_order is None, f"level {price}: head has a prev_order"

    assert level.limit_price == price, f"level {level.limit_price}: limit price mismatch with price {price}"
    volume = 0
    prev_time = None
    while order is not None:
        assert order.side is side, f"order {order.id_number}: wrong side"
        assert order.price == price, f"order {order.id_number}: price {order.price} != level {price}"
        assert order.parent_limit is level, f"order {order.id_number}: wrong parent_limit"
        assert 0 < order.shares <= order.original_shares, f"order {order.id_number}: share count not within reasonable bounds"
        assert order.order_type is OrderType.LIMIT, f'order {order.id_number}: market order'
        assert orders.get(order.id_number) is order
        if prev_time is not None:
            assert order.entry_time >= prev_time, f'order {order.id_number}: FIFO fails'
        prev_time = order.entry_time
        volume += order.shares
        last = order
        order = order.next_order

    assert last is level.tail_order, f'level {price}: last order is not tail order'
    assert volume == level.total_volume, f"level {price}: total_volume {level.total_volume} != {volume}"
    return len(forward)


def check_side(bookside):
    side = bookside.side
    pick_best = max if side is Side.BUY else min
    expected_best = pick_best(bookside.levels, default=None)
    assert bookside.best_price() == expected_best, f"{side}: best_price {bookside.best_price()} != {expected_best}"

    order_count = sum(check_level(level, price, side, bookside.orders) for price, level in bookside.levels.items())
    assert len(bookside.orders) == order_count, f"{side}: orders dict has {len(bookside.orders)}, levels hold {order_count}"
    assert {bookside.store_sign * p for p in bookside.levels} <= set(bookside.heap), f'A live price is missing from heap'


def check_invariants(engine):
    assert does_not_cross(engine), "book is crossed"
    check_side(engine.book.bids)
    check_side(engine.book.asks)
    assert set(engine.book.bids.orders).isdisjoint(engine.book.asks.orders), "an order ID appears on both sides"
