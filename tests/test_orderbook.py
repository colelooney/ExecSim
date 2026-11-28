import pytest
from helpers import make_order
from execsim.engine.order import Side
from execsim.engine.book import BookSide, OrderBook


def test_spread_returns_correct_value_for_two_orders():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=99)
    b = make_order(2, side=Side.SELL, price=101)
    book.add(a)
    book.add(b)
    assert book.spread() == 2


def test_spread_selects_best_two_orders():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=99)
    b = make_order(2, side=Side.BUY, price=98)
    c = make_order(3, side=Side.SELL, price=101)
    d = make_order(4, side=Side.SELL, price=102)
    book.add(a)
    book.add(b)
    book.add(c)
    book.add(d)
    assert book.spread() == 2


def test_same_price_stores_both_without_matching():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100)
    b = make_order(2, side=Side.SELL, price=100)
    book.add(a)
    book.add(b)
    assert 1 in book.bids.orders
    assert 2 in book.asks.orders


def test_cancel_bid_removes_order_and_updates_best_bid():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100)
    b = make_order(2, side=Side.BUY, price=99)
    book.add(a)
    book.add(b)
    book.cancel(1)
    assert 1 not in book.bids.orders
    assert book.best_bid() == 99


def test_cancel_ask_removes_order_and_updates_best_ask():
    book = OrderBook()
    a = make_order(1, side=Side.SELL, price=98)
    b = make_order(2, side=Side.SELL, price=99)
    book.add(a)
    book.add(b)
    book.cancel(1)
    assert 1 not in book.asks.orders
    assert book.best_ask() == 99


def test_cancel_only_order_on_side_returns_best_price_none():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100)
    b = make_order(2, side=Side.SELL, price=100)
    book.add(a)
    book.add(b)
    book.cancel(1)
    book.cancel(2)
    assert book.best_bid() is None
    assert book.best_ask() is None


def test_add_only_affects_one_side():
    book = OrderBook()
    a = make_order(1, side=Side.BUY)
    book.add(a)
    assert a.price in book.bids.levels
    assert a.price not in book.asks.levels
    b = make_order(2, side=Side.SELL, price=200)
    book.add(b)
    assert b.price in book.asks.levels
    assert b.price not in book.bids.levels


def test_best_bid_on_empty_book():
    book = OrderBook()
    bookAsk = OrderBook()
    a = make_order(1, side=Side.SELL)
    bookAsk.add(a)
    assert book.best_bid() is None
    assert bookAsk.best_bid() is None


def test_best_ask_on_empty_book():
    book = OrderBook()
    bookBid = OrderBook()
    a = make_order(1, side=Side.BUY)
    bookBid.add(a)
    assert book.best_ask() is None
    assert bookBid.best_ask() is None


def test_spread_returns_none_if_either_side_empty():
    book = OrderBook()
    assert book.spread() is None
    a = make_order(1, side=Side.SELL)
    b = make_order(2, side=Side.BUY)
    book.add(a)
    assert book.spread() is None
    book.cancel(1)
    book.add(b)
    assert book.spread() is None


def test_cancel_nonexistent_id_raises_value_error():
    book = OrderBook()
    a = make_order(1, side=Side.BUY)
    book.add(a)
    with pytest.raises(ValueError):
        book.cancel(2)
    assert 1 in book.bids.orders
    assert book.bids.levels[100].total_volume == 100


def test_add_duplicate_id_across_sides_raises_value_error():
    book = OrderBook()
    a = make_order(1, side=Side.BUY)
    b = make_order(1, side=Side.SELL)
    book.add(a)
    with pytest.raises(ValueError):
        book.add(b)
    assert 1 in book.bids.orders
    assert 1 not in book.asks.orders


def test_add_duplicate_id_on_same_sides_raises_value_error():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100)
    b = make_order(1, side=Side.BUY, price=200)
    book.add(a)
    with pytest.raises(ValueError):
        book.add(b)
    assert 1 in book.bids.orders
    assert 200 not in book.bids.levels
    assert 100 in book.bids.levels
    assert book.bids.orders[1] is a


def test_snapshot_on_empty_book_returns_empty_lists():
    book = OrderBook()
    assert book.snapshot(1)["bids"] == []
    assert book.snapshot(1)["asks"] == []


def test_snapshot_returns_sorted_list_by_price():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100, shares=100)
    b = make_order(2, side=Side.BUY, price=200, shares=200)
    c = make_order(3, side=Side.BUY, price=300, shares=300)
    book.add(a)
    book.add(b)
    book.add(c)
    assert book.snapshot(3)["bids"] == [(300, 300, 1), (200, 200, 1), (100, 100, 1)]
    a = make_order(4, side=Side.SELL, price=100, shares=100)
    b = make_order(5, side=Side.SELL, price=200, shares=200)
    c = make_order(6, side=Side.SELL, price=300, shares=300)
    book.add(a)
    book.add(b)
    book.add(c)
    assert book.snapshot(3)["asks"] == [(100, 100, 1), (200, 200, 1), (300, 300, 1)]


def test_snapshot_with_two_orders_in_same_level_groups():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100, shares=100)
    b = make_order(2, side=Side.BUY, price=100, shares=200)
    c = make_order(3, side=Side.SELL, price=100, shares=100)
    d = make_order(4, side=Side.SELL, price=100, shares=200)
    book.add(a)
    book.add(b)
    book.add(c)
    book.add(d)
    assert book.snapshot(1)["bids"] == [(100, 300, 2)]
    assert book.snapshot(1)["asks"] == [(100, 300, 2)]


def test_small_snapshot_only_returns_subset():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100, shares=100)
    b = make_order(2, side=Side.BUY, price=200, shares=100)
    c = make_order(3, side=Side.SELL, price=100, shares=100)
    d = make_order(4, side=Side.SELL, price=200, shares=100)
    book.add(a)
    book.add(b)
    book.add(c)
    book.add(d)
    assert book.snapshot(1)["bids"] == [(200, 100, 1)]
    assert book.snapshot(1)["asks"] == [(100, 100, 1)]


def test_snapshot_with_depth_larger_than_n_levels_returns_max_length():
    book = OrderBook()
    a = make_order(1, side=Side.BUY, price=100, shares=100)
    b = make_order(2, side=Side.BUY, price=200, shares=100)
    c = make_order(3, side=Side.SELL, price=100, shares=100)
    d = make_order(4, side=Side.SELL, price=200, shares=100)
    book.add(a)
    book.add(b)
    book.add(c)
    book.add(d)
    assert book.snapshot(3)["bids"] == [(200, 100, 1), (100, 100, 1)]
    assert book.snapshot(3)["asks"] == [(100, 100, 1), (200, 100, 1)]


def test_snapshot_reflects_reduce():
    book = OrderBook()
    a = make_order(1, side=Side.BUY)
    book.add(a)
    book.bids.levels[100].reduce(a, 50)
    assert book.snapshot(1)["bids"] == [(100, 50, 1)]


def test_snapshot_is_read_only():
    book = OrderBook()
    a = make_order(1)
    b = make_order(2, price=200)
    c = make_order(3, side=Side.SELL)
    d = make_order(4, side=Side.SELL, price=200)
    book.add(a)
    book.add(b)
    book.add(c)
    book.add(d)
    before = book.snapshot(2)
    bid, ask = book.best_bid(), book.best_ask()

    assert book.snapshot(2) == before
    assert book.best_bid() == bid
    assert book.best_ask() == ask
