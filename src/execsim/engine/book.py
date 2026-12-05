from execsim.engine.order import Side, Limit
import heapq


class BookSide:
    """
    Methods:
    add(order): add an order to the order book side
    cancel(order_id): look up an order an remove
    best_price() pop prices no longer in levels then return top
    best_level(): limit at its best price
    top_levels(depth): return list of levels of length depth sorted by decreasing best prices
    """

    def __init__(self, side):
        self.side = Side(side)
        self.levels = {}  # maps price to limit holding the queue
        self.orders = {}  # maps order id to its order
        self.heap = []  # find best price quickly
        self.store_sign = -1 if self.side == Side.BUY else 1

    def add(self, order):
        if order.side is not self.side:
            raise ValueError("Order side must match book side")
        if order.id_number in self.orders:
            raise ValueError("Order id number must be unique")
        if order.price is None:
            raise ValueError("Order price must have value")
        if order.price in self.levels:
            self.levels[order.price].append(order)
        else:
            self.levels[order.price] = Limit(order.price)
            self.levels[order.price].append(order)
            heapq.heappush(
                self.heap, self.store_sign * order.price
            )  # only push new price to heap
        self.orders[order.id_number] = order

    def cancel(self, order_id):
        if order_id not in self.orders:
            raise ValueError("Order id must be in book")
        order = self.orders[order_id]
        self.levels[order.price].remove(order)
        del self.orders[order_id]
        if self.levels[order.price].order_count == 0:
            del self.levels[order.price]

    def best_price(self):
        while self.heap != [] and self.store_sign * self.heap[0] not in self.levels:
            heapq.heappop(self.heap)
        if self.heap == []:
            return None
        return self.store_sign * self.heap[0]

    def best_level(self):
        price = self.best_price()
        return None if price is None else self.levels[price]

    def top_levels(self, depth):
        prices = sorted(self.levels, reverse=(self.side == Side.BUY))[:depth]
        return [self.levels[p] for p in prices]


class OrderBook:
    """
    Holds Bids and Asks BookSides. Stores reports only.

    Methods:
    add(order): add an order to either side of the order book
    cancel(order_id): cancel an order from either side of the order book
    best_bid(): find the best bid level (highest price)
    best_ask(): find the best ask level (lowest price)
    spread(): Returns the difference between best ask and best bid
    mid(): Returns integer mid price of the book
    snapshot(depth): returns dictionary holding depth best levels for both bid and ask, each entry (price, volume, order count)
    """

    def __init__(self):
        self.bids = BookSide(Side.BUY)
        self.asks = BookSide(Side.SELL)

    def add(self, order):
        if order.id_number in self.bids.orders or order.id_number in self.asks.orders:
            raise ValueError("Trade ID numbers must be unique")
        if order.side is Side.BUY:
            self.bids.add(order)
        else:
            self.asks.add(order)

    def cancel(self, order_id):
        if order_id in self.bids.orders:
            self.bids.cancel(order_id)
        elif order_id in self.asks.orders:
            self.asks.cancel(order_id)
        else:
            raise ValueError("Order ID must be in OrderBook")

    def best_bid(self):
        return self.bids.best_price()

    def best_ask(self):
        return self.asks.best_price()

    def spread(self):
        ask = self.asks.best_price()
        bid = self.bids.best_price()
        if ask is None or bid is None:
            return None
        else:
            return ask - bid
    def mid_price(self):
        ask = self.asks.best_price()
        bid = self.bids.best_price()
        if ask is None or bid is None:
            return None
        else:
            return (ask+bid)//2

    def snapshot(self, depth=5):
        ask_len = min(depth, len(self.asks.levels))
        bid_len = min(depth, len(self.bids.levels))
        bids = [
            (l.limit_price, l.total_volume, l.order_count)
            for l in self.bids.top_levels(bid_len)
        ]
        asks = [
            (l.limit_price, l.total_volume, l.order_count)
            for l in self.asks.top_levels(ask_len)
        ]
        return {"bids": bids, "asks": asks}
