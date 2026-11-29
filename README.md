# z-breakout-swing-24h

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/Ngntier/btc-race-24h-20261130-0200/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/Ngntier/btc-race-24h-20261130-0200/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

A long-only z-score breakout swing bot that trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute bars, built for make.fun's "Race a BTC trading bot live for 24 hours" bounty ($100 in USDC). It buys half its cash when the close breaks 0.8 standard deviations above its 150-bar mean and sells on the fall back, a 0.5% take-profit, a 1% stop, or a 600-bar hold cap. Python 3.13, standard library only, deterministic.

## Run it

```sh
python3 -P -s main.py
```

It speaks agent-fun/bars-replay/v1 over NDJSON stdin/stdout: one `hello`, one `batch` per minute, one `reply` per batch.

---

<sub>Entered on [make.fun](https://make.fun/?ref=nelit-ganti&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>
