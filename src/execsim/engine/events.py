from dataclasses import dataclass
from execsim.engine.order import Side


@dataclass(frozen=True)
class Trade:
    price: int
    quantity: int
    maker_id: int
    taker_id: int
    aggressor_side: Side
    timestamp: int
