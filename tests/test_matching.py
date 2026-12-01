import pytest
from execsim.engine.matching import MatchingEngine
from execsim.engine.book import Side
from execsim.engine.events import Trade
from helpers import make_order, does_not_cross, make_market_order


def test_non_crossing_order_rests_with_no_trades():
    a = make_order(1, side=Side.BUY, price=100)
    b = make_order(2, side=Side.SELL, price=102)
    c = make_order(3, side=Side.BUY, price=101)

    engine = MatchingEngine()
    tradesa = engine.submit(a)
    tradesb = engine.submit(b)
    tradesc = engine.submit(c)
    assert 1 in engine.book.bids.orders
    assert 2 in engine.book.asks.orders
    assert 3 in engine.book.bids.orders
    assert engine.book.best_bid() == 101
    assert engine.book.best_ask() == 102
    assert tradesa == []
    assert tradesb == []
    assert tradesc == []
    assert does_not_cross(engine)


def test_exact_order_fill_removes_both_and_has_single_trade():
    maker = make_order(1, side=Side.BUY, price=100)
    taker = make_order(2, side=Side.SELL, price=100, entry_time=1)
    engine = MatchingEngine()
    tradesa = engine.submit(maker)
    tradesb = engine.submit(taker)
    assert 1 not in engine.book.bids.orders
    assert 2 not in engine.book.asks.orders
    assert tradesa == []
    assert tradesb == [Trade(100, 100, 1, 2, Side.SELL, 1)]
    assert does_not_cross(engine)


def test_partial_fill_of_resting_order():
    maker = make_order(1, side=Side.BUY, price=100)
    taker = make_order(2, side=Side.SELL, price=100, shares=50, entry_time=1)
    engine = MatchingEngine()
    tradesa = engine.submit(maker)
    tradesb = engine.submit(taker)
    assert 1 in engine.book.bids.orders
    assert 2 not in engine.book.asks.orders
    assert engine.book.bids.levels[100].total_volume == 50
    assert tradesb == [Trade(100, 50, 1, 2, Side.SELL, 1)]
    assert tradesa == []
    assert does_not_cross(engine)


def test_partial_fill_of_incoming_order():
    maker = make_order(1, side=Side.BUY, price=100, shares=50)
    taker = make_order(2, side=Side.SELL, price=100, shares=100, entry_time=1)
    engine = MatchingEngine()
    engine.submit(maker)
    trades = engine.submit(taker)

    assert trades == [
        Trade(
            price=100,
            quantity=50,
            maker_id=1,
            taker_id=2,
            aggressor_side=Side.SELL,
            timestamp=1,
        )
    ]
    assert 1 not in engine.book.bids.orders
    assert 2 in engine.book.asks.orders
    assert does_not_cross(engine)


def test_multi_level_sweep():
    maker0 = make_order(0, side=Side.BUY, price=100, shares=100, entry_time=0)
    maker1 = make_order(1, side=Side.BUY, price=101, shares=200, entry_time=1)
    maker2 = make_order(2, side=Side.BUY, price=102, shares=300, entry_time=2)
    taker = make_order(3, side=Side.SELL, price=100, shares=600, entry_time=4)
    engine = MatchingEngine()
    engine.submit(maker0)
    engine.submit(maker1)
    engine.submit(maker2)
    trades = engine.submit(taker)
    assert trades == [
        Trade(
            price=102,
            quantity=300,
            maker_id=2,
            taker_id=3,
            aggressor_side=Side.SELL,
            timestamp=4,
        ),
        Trade(
            price=101,
            quantity=200,
            maker_id=1,
            taker_id=3,
            aggressor_side=Side.SELL,
            timestamp=4,
        ),
        Trade(
            price=100,
            quantity=100,
            maker_id=0,
            taker_id=3,
            aggressor_side=Side.SELL,
            timestamp=4,
        ),
    ]
    assert does_not_cross(engine)


def test_fifo_at_one_price():
    maker0 = make_order(0, side=Side.BUY, price=100, shares=100, entry_time=0)
    maker1 = make_order(1, side=Side.BUY, price=100, shares=100, entry_time=1)
    taker = make_order(2, side=Side.SELL, price=100, shares=150, entry_time=2)
    engine = MatchingEngine()
    engine.submit(maker0)
    engine.submit(maker1)
    trades = engine.submit(taker)
    assert trades == [
        Trade(
            price=100,
            quantity=100,
            maker_id=0,
            taker_id=2,
            aggressor_side=Side.SELL,
            timestamp=2,
        ),
        Trade(
            price=100,
            quantity=50,
            maker_id=1,
            taker_id=2,
            aggressor_side=Side.SELL,
            timestamp=2,
        ),
    ]
    assert engine.book.bids.levels[100].total_volume == 50
    assert engine.book.bids.levels[100].order_count == 1
    assert 0 not in engine.book.bids.orders
    assert 1 in engine.book.bids.orders
    assert does_not_cross(engine)


def test_market_order_across_levels():
    engine = MatchingEngine()
    engine.submit(make_order(1, side=Side.SELL, price=100, shares=50, entry_time=0))
    engine.submit(make_order(2, side=Side.SELL, price=101, shares=50, entry_time=1))
    engine.submit(make_order(3, side=Side.SELL, price=102, shares=50, entry_time=2))

    trades = engine.submit(
        make_market_order(4, side=Side.BUY, shares=120, entry_time=5)
    )

    assert trades == [
        Trade(
            price=100,
            quantity=50,
            maker_id=1,
            taker_id=4,
            aggressor_side=Side.BUY,
            timestamp=5,
        ),
        Trade(
            price=101,
            quantity=50,
            maker_id=2,
            taker_id=4,
            aggressor_side=Side.BUY,
            timestamp=5,
        ),
        Trade(
            price=102,
            quantity=20,
            maker_id=3,
            taker_id=4,
            aggressor_side=Side.BUY,
            timestamp=5,
        ),
    ]
    assert 1 not in engine.book.asks.orders
    assert 2 not in engine.book.asks.orders
    assert 3 in engine.book.asks.orders
    assert engine.book.asks.levels[102].total_volume == 30
    assert 4 not in engine.book.bids.orders
    assert does_not_cross(engine)


def test_market_sell_hits_highest_bid_first():
    engine = MatchingEngine()
    engine.submit(make_order(1, side=Side.BUY, price=100, shares=50, entry_time=0))
    engine.submit(make_order(2, side=Side.BUY, price=101, shares=50, entry_time=0))

    trades = engine.submit(
        make_market_order(3, side=Side.SELL, shares=60, entry_time=2)
    )

    assert trades == [
        Trade(
            price=101,
            quantity=50,
            maker_id=1,
            taker_id=3,
            aggressor_side=Side.SELL,
            timestamp=2,
        ),
        Trade(
            price=100,
            quantity=10,
            maker_id=2,
            taker_id=3,
            aggressor_side=Side.SELL,
            timestamp=2,
        ),
    ]
    assert 1 not in engine.book.bids.orders
    assert 2 in engine.book.bids.orders
    assert 3 not in engine.book.asks.orders
    assert engine.book.bids.levels[100].total_volume == 40
    assert does_not_cross(engine)


def test_market_order_partially_fills_one_resting_order():
    engine = MatchingEngine()
    engine.submit(make_order(1, side=Side.SELL, price=100, shares=100, entry_time=0))
    trades = engine.submit(make_market_order(2, side=Side.BUY, shares=50, entry_time=1))

    assert engine.book.asks.levels[100].total_volume == 50
    assert trades == [
        Trade(
            price=100,
            quantity=50,
            maker_id=1,
            taker_id=2,
            aggressor_side=Side.BUY,
            timestamp=1,
        )
    ]
    assert 1 in engine.book.asks.orders


def test_market_order_larger_than_liquidity_drops_remainder():
    engine = MatchingEngine()
    engine.submit(make_order(1, side=Side.SELL, price=100, shares=50, entry_time=0))
    taker = make_market_order(2, side=Side.BUY, shares=80, entry_time=1)

    trades = engine.submit(taker)

    assert [t.quantity for t in trades] == [50]
    assert taker.shares == 30
    assert taker.original_shares == 80
    assert 2 not in engine.book.bids.orders
    assert 2 not in engine.book.asks.orders
    assert engine.book.best_ask() is None
    assert engine.book.best_bid() is None


def test_market_order_on_empty_side_returns_no_trades_and_rests_nothing():
    engine = MatchingEngine()
    taker = make_market_order(1, side=Side.BUY, shares=100, entry_time=0)
    trades = engine.submit(taker)
    assert trades == []
    assert 1 not in engine.book.bids.orders
    assert engine.book.best_bid() is None


def test_cancel_dropped_market_order_raises_value_error():
    engine = MatchingEngine()
    engine.submit(make_market_order(1, side=Side.BUY, shares=100))
    with pytest.raises(ValueError):
        engine.cancel(1)


def test_limit_order_with_no_price_raises_and_leaves_book_unchanged():
    engine = MatchingEngine()
    with pytest.raises(ValueError):
        engine.submit(make_order(1, side=Side.BUY, price=None))
    assert engine.book.bids.orders == {}
    assert engine.book.bids.levels == {}
