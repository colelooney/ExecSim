from execsim.engine.book import OrderBook, Side
from execsim.engine.events import Trade
from execsim.engine.order import Order, OrderType


class MatchingEngine:
    """
    Matching Engine to match trades on both sides of the book

    Methods:
    submit(order): Matches new orders and leaves remainder in book, returns list of trades made
    cancel(order_id): removes order from the book
    _crosses(order): internal method to check if order crosses the spread
    _fill(order): internal method to go through opposite sides best levels until incoming order is filled

    """

    def __init__(self):
        self.book = OrderBook()

    def submit(self, order):
        if order.order_type is OrderType.LIMIT and order.price is None:
            raise ValueError("Limit orders must have set price")
        trades = self._fill(order)
        if order.shares != 0 and order.order_type is OrderType.LIMIT:
            self.book.add(order)
        return trades

    def cancel(self, order_id):
        self.book.cancel(order_id)

    def _crosses(self, order):
        price = order.price
        if order.side is Side.BUY:
            if order.order_type is OrderType.LIMIT:
                if self.book.best_ask() is None:
                    return False
                elif self.book.best_ask() <= price:
                    return True
                else:
                    return False
            elif order.order_type is OrderType.MARKET:
                if self.book.best_ask() is not None:
                    return True
                else:
                    return False
        if order.side is Side.SELL:
            if order.order_type is OrderType.LIMIT:
                if self.book.best_bid() is None:
                    return False
                elif self.book.best_bid() >= price:
                    return True
                else:
                    return False
            elif order.order_type is OrderType.MARKET:
                if self.book.best_bid() is not None:
                    return True
                else:
                    return False

    def _fill(self, order):
        if order.side is Side.BUY:
            maker_side = self.book.asks
        else:
            maker_side = self.book.bids
        trades = []
        while self._crosses(order) and order.shares != 0:
            level = maker_side.best_level()
            maker = level.head_order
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
