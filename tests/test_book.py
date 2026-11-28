from execsim.engine.order import Side
from execsim.engine.book import BookSide
from helpers import make_order, walk_forward, walk_backward, make_side, prices
import pytest


def test_add_two_prices_and_check_best_price_at_both_sides():
    bids = BookSide(side=Side.BUY)
    asks = BookSide(side=Side.SELL)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    b = make_order(2, side=Side.BUY, shares=100, price=200)
    bids.add(a)
    bids.add(b)
    c = make_order(3, side=Side.SELL, shares=100, price=100)
    d = make_order(4, side=Side.SELL, shares=100, price=200)
    asks.add(c)
    asks.add(d)

    assert bids.best_price() == 200
    assert asks.best_price() == 100


def test_add_three_orders_and_cancel():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    b = make_order(2, side=Side.BUY, shares=100, price=100)
    c = make_order(3, side=Side.BUY, shares=100, price=100)
    for order in (a, b, c):
        bids.add(order)
    bids.cancel(2)  # order number of b
    level = bids.levels[100]
    assert walk_forward(level) == [1, 3]
    assert walk_backward(level) == [3, 1]


def test_cancel_only_order_at_best_price():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    bids.add(a)
    bids.cancel(1)

    assert bids.best_price() == None
    assert 100 not in bids.levels


def test_cancel_order_at_best_price():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    b = make_order(2, side=Side.BUY, shares=100, price=50)
    bids.add(a)
    bids.add(b)
    bids.cancel(1)

    assert bids.best_price() == 50
    assert 100 not in bids.levels
    assert 50 in bids.levels


def test_readd_price_after_level_deleted():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    bids.add(a)
    bids.cancel(1)
    bids.add(a)
    bids.cancel(1)
    assert bids.best_price() is None


def test_unknown_id_on_cancel_raises_value_error():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    bids.add(a)
    with pytest.raises(ValueError):
        bids.cancel(2)
    assert 100 in bids.levels
    assert bids.best_price() == 100


def test_duplicate_id_on_add_raises_value_error():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=100)
    b = make_order(1, side=Side.BUY, shares=100, price=100)
    bids.add(a)
    with pytest.raises(ValueError):
        bids.add(b)
    assert bids.levels[100].order_count == 1
    assert bids.levels[100].total_volume == 100


def test_add_wrong_side_order_raises_value_error():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.SELL, shares=100, price=100)
    with pytest.raises(ValueError):
        bids.add(a)
    assert bids.levels == {}
    assert bids.best_price() is None


def test_add_limit_order_with_price_none():
    bids = BookSide(side=Side.BUY)
    a = make_order(1, side=Side.BUY, shares=100, price=None)
    with pytest.raises(ValueError):
        bids.add(a)
    assert bids.levels == {}
    assert bids.best_price() is None


def test_best_level_with_empty_side_returns_none():
    bids = BookSide(side=Side.BUY)
    assert bids.best_level() is None


def test_best_level_returns_best_level():
    bids = BookSide(side=Side.BUY)
    a = make_order(1)
    bids.add(a)
    assert bids.best_level() is a.parent_limit


def test_cancel_best_level_removes():
    bids = BookSide(side=Side.BUY)
    a = make_order(1)
    bids.add(a)
    bids.cancel(1)
    assert bids.best_level() is None


def test_top_levels_on_empty_side_returns_empty_list():
    assert BookSide(Side.BUY).top_levels(3) == []


def test_top_levels_bids_highest_first():
    bids = make_side(Side.BUY, 100, 300, 200)
    assert prices(bids, 3) == [300, 200, 100]


def test_top_levels_asks_lowest_first():
    asks = make_side(Side.SELL, 300, 100, 200)
    assert prices(asks, 3) == [100, 200, 300]


def test_top_levels_depth_smaller_than_levels_returns_only_top():
    bids = make_side(Side.BUY, 100, 200, 300)
    assert prices(bids, 2) == [300, 200]


def test_top_levels_depth_larger_than_levels_returns_all():
    asks = make_side(Side.SELL, 100, 200)
    assert prices(asks, 10) == [100, 200]


def test_top_levels_depth_zero_returns_empty_list():
    bids = make_side(Side.BUY, 100, 200)
    assert bids.top_levels(0) == []


def test_top_levels_returns_limits_with_totals():
    bids = BookSide(Side.BUY)
    bids.add(make_order(1, side=Side.BUY, price=100, shares=100))
    bids.add(make_order(2, side=Side.BUY, price=100, shares=200))
    levels = bids.top_levels(1)
    assert len(levels) == 1
    assert levels[0].limit_price == 100
    assert levels[0].total_volume == 300
    assert levels[0].order_count == 2


def test_top_levels_skips_cancelled_best_level():
    bids = make_side(Side.BUY, 100, 200, 300)  # order IDs 1, 2, 3
    bids.cancel(3)  # removes the 300 level
    assert prices(bids, 3) == [200, 100]


def test_top_levels_skips_stale_level_deeper_in_heap():
    bids = make_side(Side.BUY, 100, 200, 300, 400)  # IDs 1-4
    bids.cancel(2)  # removes 200, not the best
    assert prices(bids, 4) == [400, 300, 100]


def test_top_levels_recreated_level_appears_once():
    bids = make_side(Side.BUY, 100, 200)  # IDs 1, 2
    bids.cancel(2)
    bids.add(make_order(3, side=Side.BUY, price=200))
    assert prices(bids, 5) == [200, 100]


def test_top_levels_does_not_change_the_side():
    bids = make_side(Side.BUY, 100, 200, 300)
    best = bids.best_price()
    levels_before = dict(bids.levels)
    bids.top_levels(2)
    assert bids.best_price() == best
    assert bids.levels == levels_before
