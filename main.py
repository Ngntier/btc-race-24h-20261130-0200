"""Z-breakout swing bot for make.fun btc-race-24h-20261130-0200.

Strategy: long-only z-score breakout swing trading on 1-minute cbBTC bars.

The bot watches each bar's close against a 150-bar rolling mean and standard
deviation of closes. When the close sits at least 0.8 standard deviations
above that mean it buys half its cash: the move has broken out of the recent
range, and the dev window's big 1-2% hourly swings tended to keep running
once they cleared the band. It skips entries more than 3 sigma out, an
exhausted spike rather than a breakout to chase. It sells the whole position when the close falls
back to 0.5 sigma below the mean, when the position is up 0.5%, when it is
down 1%, or when it has been held 600 bars. A 3-bar cooldown after every exit
keeps it from re-entering the same chop it just left, and it stops opening
new positions in the last 60 bars of the window.

This is not a mean-reversion bot: it never buys a dip. Mean reversion was
tested on the dev window and lost on every parameter set (the window's large
moves are trends, and dip-buying pays the round-trip cost into a falling
knife), so the core here is the opposite side of the same z-score: buy
strength, sell weakness. It is also not the 4h race's momentum scalper: that
one trades short-horizon returns bar by bar; this one holds a single
150-bar breakout swing with a take-profit and a stop.

Protocol: agent-fun/bars-replay/v1. The harness sends hello once, then one
batch per minute; every batch gets exactly one reply echoing its seq, and
the orders in that reply fill at the next bar's open. All arithmetic is
plain float64 on the bar closes, so the same bars give the same orders on
every run. No clock, no files, no environment, no randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# --- strategy parameters (fitted on the frozen 24h dev window) ---
LOOKBACK = 180          # bars in the rolling mean / std of closes
ENTRY_Z = 0.8           # buy when close is this many sigma above the mean
ENTRY_Z_MAX = 3.0       # ...but not when it is this far out (an exhausted spike)
EXIT_Z = -0.5           # sell when close falls this many sigma below the mean
SIZE_FRACTION = 0.5     # buy with half the cash on each entry
TAKE_PROFIT = 0.005     # sell when the position is up 0.5% over cost
STOP_LOSS = 0.01        # sell when the position is down 1% under cost
MAX_HOLD_BARS = 600     # sell a position held this long, whatever its z-score
COOLDOWN_BARS = 3       # bars to wait after an exit before a new entry
NO_BUY_TAIL = 60        # stop opening positions this many bars before the end
FLATTEN_TAIL = 15       # sell any open position this many bars before the end
WINDOW_BARS = 1440      # bars in the window (dev and race alike, per the rules)
MAX_SLIPPAGE_BPS = 100  # 1% past the close the order was decided on


class Swing:
    """Rolling close history and the open position's bookkeeping."""

    def __init__(self):
        self.closes = []
        self.entry_seq = -1
        self.last_exit_seq = -10**9

    def push(self, close):
        self.closes.append(close)
        if len(self.closes) > LOOKBACK:
            del self.closes[0]

    def zscore(self):
        """(close - mean) / std of the last LOOKBACK closes, or None."""
        if len(self.closes) < LOOKBACK:
            return None
        mean = sum(self.closes) / LOOKBACK
        var = sum((c - mean) * (c - mean) for c in self.closes) / LOOKBACK
        if var <= 0.0:
            return None
        return (self.closes[-1] - mean) / (var ** 0.5)


SWING = Swing()


def on_batch(state, batch):
    # Fold this batch's bar into the rolling history. A minute the recorder
    # missed carries no bar for the symbol, so nothing is pushed for it.
    for bar in batch["bars"]:
        if bar["symbol"] == SYMBOL:
            SWING.push(float(bar["c"]))

    if state.warming_up:
        return []

    held = state.positions.get(SYMBOL)
    z = SWING.zscore()
    orders = []
    bars_left = WINDOW_BARS - state.seq - 1

    if held is not None:
        # Exits: the breakout failed (z fell back), the take-profit or the
        # stop fired, the hold ran too long, or the window is nearly over.
        value = state.value(SYMBOL, held.qty)
        ret = (value - held.cost) / held.cost if held.cost > 0 else 0.0
        held_bars = state.seq - SWING.entry_seq
        if (
            (z is not None and z <= EXIT_Z)
            or ret >= TAKE_PROFIT
            or ret <= -STOP_LOSS
            or held_bars >= MAX_HOLD_BARS
            or bars_left <= FLATTEN_TAIL
        ):
            orders.append(
                {
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": held.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            SWING.last_exit_seq = state.seq
        return orders

    # No position: enter only on a fresh breakout, after the cooldown, with
    # enough window left for the trade to play out. A close more than 3
    # sigma out is an exhausted spike, not a breakout to chase.
    if z is None or z < ENTRY_Z or z > ENTRY_Z_MAX:
        return orders
    if state.seq - SWING.last_exit_seq < COOLDOWN_BARS:
        return orders
    if bars_left <= NO_BUY_TAIL:
        return orders
    if state.close(SYMBOL) is None:
        return orders

    cash = state.cash
    notional = int(cash * SIZE_FRACTION)
    room = state.weight_room(SYMBOL)
    if notional > room:
        notional = room
    if notional > cash:
        notional = cash
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    if notional < min_notional:
        return orders
    orders.append(
        {
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": notional,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }
    )
    SWING.entry_seq = state.seq
    return orders


makefun_bars.run(on_batch)
