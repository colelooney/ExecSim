import pytest
from execsim.engine.events import Trade
from execsim.engine.order import Side
from dataclasses import dataclass, FrozenInstanceError


def test_trade_values():
    trade = Trade(100, 200, 1, 2, Side.BUY, 15)
    assert trade.price == 100
    assert trade.quantity == 200
    assert trade.maker_id == 1
    assert trade.taker_id == 2
    assert trade.aggressor_side is Side.BUY
    assert trade.timestamp is 15


def test_trade_equivalence():
    trade = Trade(100, 200, 1, 2, Side.BUY, 15)
    other = Trade(100, 200, 1, 2, Side.BUY, 15)
    assert trade.__eq__(other) is True


def test_assigning_to_a_field_raises_error():
    trade = Trade(100, 200, 1, 2, Side.BUY, 15)
    with pytest.raises(FrozenInstanceError):
        trade.price = 300
