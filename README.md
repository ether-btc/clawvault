# ClawVault

ClawVault is a paper-trading agent core: risk limits, a SQLite ledger, market data, news scanning, and a mock venue.
It is Python 3.11+ stdlib only; there are no third-party runtime dependencies.

Run the tests from the repository root:

```sh
python -m pytest -q
```

Start the mock venue (defaults to 127.0.0.1:18443, override with `CLAWVAULT_VENUE_HOST` and `CLAWVAULT_VENUE_PORT`):

```sh
CLAWVAULT_VENUE_API_KEY=dev-paper-key python -m venue.mock_venue
```

Use `python -m agent.cli brief|status|trade|scan-news|audit` for the agent commands.
Risk limits live in `config/risk-limits.yaml`; orders that break them exit with code 2.
