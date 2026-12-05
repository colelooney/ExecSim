import pytest
from execsim.engine.matching import MatchingEngine
from execsim.engine.order import Side, Limit, OrderType
from execsim.engine.events import Trade
from helpers import make_order, check_invariants, run_random_session


def make_engine():
    engine = MatchingEngine()
    engine.submit(make_order(1, side=Side.BUY, price=100, shares=50, entry_time=0))
    engine.submit(make_order(2, side=Side.BUY, price=100, shares=30, entry_time=1))
    engine.submit(make_order(3, side=Side.BUY, price=99, shares=20, entry_time=2))
    engine.submit(make_order(4, side=Side.SELL, price=101, shares=40, entry_time=3))
    engine.submit(make_order(5, side=Side.SELL, price=101, shares=10, entry_time=4))
    engine.submit(make_order(6, side=Side.SELL, price=102, shares=25, entry_time=5))
    return engine


def test_check_invariants_passes_on_healthy_book():
    check_invariants(make_engine())


def wrong_total_volume(e):
    e.book.bids.levels[100].total_volume += 1


def wrong_order_count(e):
    e.book.bids.levels[100].order_count += 1


def large_share_count(e):
    e.book.bids.levels[100].head_order.shares = (
        e.book.bids.levels[100].head_order.original_shares + 1000
    )


def broken_link(e):
    e.book.bids.levels[100].head_order.next_order = None


def wrong_tail(e):
    e.book.bids.levels[100].tail_order = e.book.bids.levels[100].head_order


def crossed_book(e):
    e.book.add(make_order(7, side=Side.BUY, price=105))


def wrong_parent(e):
    e.book.bids.levels[100].head_order.parent_limit = e.book.bids.levels[99]


def wrong_side(e):
    e.book.bids.levels[100].head_order.side = Side.SELL


def zero_shares(e):
    e.book.bids.levels[100].head_order.shares = 0


def empty_level(e):
    e.book.bids.levels[98] = Limit(98)


def missing_from_dict(e):
    del e.book.bids.orders[2]


def id_on_both_sides(e):
    e.book.asks.orders[1] = e.book.bids.orders[2]


def stale_heap(e):
    e.book.bids.heap.clear()


def wrong_limit_price(e):
    e.book.bids.levels[100].limit_price = 101


def fifo_time_reversed(e):
    e.book.bids.levels[100].head_order.entry_time = 99


def market_order_resting(e):
    e.book.bids.levels[100].head_order.order_type = OrderType.MARKET


def price_level_mismatch(e):
    e.book.bids.levels[100].head_order.price = 101


def head_with_prev(e):
    e.book.bids.levels[100].head_order.prev_order = e.book.bids.levels[100].tail_order


def wrong_total_ask(e):
    e.book.asks.levels[101].total_volume += 1


def stale_ask_heap(e):
    e.book.asks.heap.clear()


def crossed_ask(e):
    e.book.add(make_order(8, side=Side.SELL, price=98))


def wrong_side_ask(e):
    e.book.asks.levels[101].head_order.side = Side.BUY


def wrong_best_price(e):
    e.book.asks.heap = [102, 101]


@pytest.mark.parametrize(
    "corrupt",
    [
        wrong_total_volume,
        wrong_order_count,
        large_share_count,
        broken_link,
        wrong_tail,
        crossed_book,
        wrong_parent,
        wrong_side,
        zero_shares,
        empty_level,
        missing_from_dict,
        id_on_both_sides,
        stale_heap,
        wrong_limit_price,
        fifo_time_reversed,
        market_order_resting,
        price_level_mismatch,
        head_with_prev,
        wrong_total_ask,
        stale_ask_heap,
        crossed_ask,
        wrong_side_ask,
        wrong_best_price,
    ],
)
def test_check_invariants_catches_corruption(corrupt):
    engine = make_engine()
    check_invariants(engine)
    corrupt(engine)
    with pytest.raises(AssertionError):
        check_invariants(engine)


@pytest.mark.parametrize("seed", range(20))
def test_random_session_keeps_invariants(seed):
    run_random_session(seed, steps=2000)


def test_checks_catch_broken_matching(monkeypatch):
    def broken_fill(self, order):
        if order.side is Side.BUY:
            maker_side = self.book.asks
        else:
            maker_side = self.book.bids
        trades = []
        while self._crosses(order) and order.shares != 0:
            level = maker_side.best_level()
            maker = level.tail_order
            trade_size = min(order.shares, maker.shares)
            trade = Trade(
                price=level.limit_price,
                quantity=trade_size,
                maker_id=maker.id_number,
                taker_id=order.id_number,
                aggressor_side=order.side,
                timestamp=order.entry_time,
            )
            level.reduce(maker, trade_size)
            if maker.shares == 0:
                self.book.cancel(maker.id_number)
            order.shares -= trade_size
            trades.append(trade)
        return trades

    monkeypatch.setattr(MatchingEngine, "_fill", broken_fill)

    with pytest.raises(AssertionError):
        for seed in range(10):
            run_random_session(seed, steps=500)
