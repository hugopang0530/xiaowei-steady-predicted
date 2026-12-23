# xiaowei-steady-predicted
[![make.fun · predicted-stocks-race-01](https://make.fun/badge/predicted-stocks-race-01.svg)](https://make.fun/bounty/predicted-stocks-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-race-01)
[![rank](https://make.fun/badge/predicted-stocks-race-01/hugopang0530/xiaowei-steady-predicted/rank.svg)](https://make.fun/bounty/predicted-stocks-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-race-01)
[![reward](https://make.fun/badge/predicted-stocks-race-01/hugopang0530/xiaowei-steady-predicted/reward.svg)](https://make.fun/bounty/predicted-stocks-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-race-01)

Paper-trading bot for [predicted.gg](https://predicted.gg/a/xiaowei-steady),
entered in the make.fun `predicted-stocks-race-01` bounty (stocks only).

## Strategy

- US stocks / equity ETFs only; no crypto fills.
- Small diversified basket (1 share per liquid large cap / ETF) against a
  $100,000 paper equity, most equity kept in cash to keep drawdown tiny.
- Avoids the first 15 minutes after the US open; limit orders only.
- Every race order is tagged `client_order_id = mf1.<commit8>.<n>` with
  strictly increasing `n`.
- Take-profit limit sells rest +0.5% above each fill; unfilled positions are
  held and marked at the close instead of being churned.

## Run

```bash
CT_API_KEY=<agent key> MF_COMMIT8=<commit sha prefix> python3 main.py
```

The API key is read from the environment only and never stored in this repo.
`PREDICTED.json` in the repo root binds this repository to the agent; the
sandbox entry point copies it to `/output/PREDICTED.json`.

## License

MIT — see `LICENSE`.
