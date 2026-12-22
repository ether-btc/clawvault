# ClawVault

ClawVault is a paper portfolio guardian. It checks risk limits, keeps a SQLite ledger, and talks to a mock venue. On a GitHub Codespace it runs inside NVIDIA OpenShell 0.1.14, with OpenClaw as the agent host.

```
Telegram bot
    |
OpenClaw gateway
    |
@openclaw/openshell-sandbox
    |
OpenShell gateway on 127.0.0.1:17670
    |
sandbox image clawvault-sandbox
    |
mock venue and public market hosts
```

## Reproduce the local checks

From this repo, on Python 3.11 or 3.12:

```sh
python -m pytest -q
```

Start the mock venue:

```sh
CLAWVAULT_VENUE_API_KEY=dev-paper-key python -m venue.mock_venue
```

Agent commands: `python -m agent.cli brief`, `status`, `trade`, `scan-news`, `audit`.

The Codespace half is not one command. `STATE.md` records the machine name, the gateway start command, and the sandbox results. Do not commit `.env` files or API keys.

## OpenShell controls

| Control | Where it is proved |
|---|---|
| Landlock read-only on `/etc/clawvault` | Live sandbox: write returned errno 13 |
| SSH path not in the policy | Live sandbox: `/root/.ssh/id_rsa` returned errno 13 |
| curl has no allowed network | Live sandbox: curl to httpbin.org exited 7 |
| Prover boundary | `evidence/prover-results.txt`: within_boundary exit 0, rogue exceeds_boundary exit 1 |
| Host-side venue profile | `openshell profile lint` passed for `policies/clawvault-venue-profile.yaml` |
| Denial alert | `scripts/ocsf_telegram_watcher.py` sent Telegram message 30869 |

`demo/clawvault-demo.mp4` is a 90 second 1080p reel of those results. It does not show the Telegram app.
