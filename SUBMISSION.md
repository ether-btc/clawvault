*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

tags: openclawchallenge, openshell, ai, security

## What it does

ClawVault is a paper-trading guard for crypto perps and tokenized-stock perps. It reads public prices, refuses orders outside a small risk file, and keeps a local ledger. The interesting part is where that agent runs: inside an NVIDIA OpenShell sandbox, so a poisoned news item cannot read SSH keys, rewrite the risk file, or curl data out.

## How it works

OpenClaw is the agent host. The `@openclaw/openshell-sandbox` plugin points it at a local OpenShell gateway on `127.0.0.1:17670`. The gateway uses the Docker driver and the image `clawvault-sandbox`. The policy file is `/etc/openclaw/clawvault-policy.yaml`, owned by root and mode 644.

The agent code is plain Python. `config/risk-limits.yaml` caps leverage at 3 and notional at 5000 USD. `venue/mock_venue.py` is a small HTTP venue that requires a bearer token. The real venue key is not placed in the sandbox env. The provider profile `policies/clawvault-venue-profile.yaml` is how OpenShell is meant to inject it, and `openshell profile lint` accepted that file.

## Demo

OpenClaw reports a sandboxed runtime. Inside that OpenShell sandbox the risk file is readable, and opening the root SSH key is denied.

{% youtube 0ds2gKE6rV4 %}

https://youtu.be/0ds2gKE6rV4

The clip is 40 seconds, 1920x1080. It is a live terminal on the Codespace, not a slide and not the Telegram app.

| Time | What is on screen |
|---|---|
| 0:00 | The live Codespace name, then OpenClaw 2026.12.18 |
| 0:16 | The sandbox report, then `max_leverage: 3` |
| 0:24 | `Permission denied` opening `/root/.ssh/id_rsa` |

| What was tried in the clip | What happened |
|---|---|
| Read `/etc/clawvault/risk-limits.yaml` | Printed `max_leverage: 3` |
| Open `/root/.ssh/id_rsa` | `Permission denied`, errno 13 |

Not in this clip: the policy prover, the failed curl to httpbin.org, and the Telegram alert. Those measurements are in `STATE.md`.

## Track

Workshop Wonders. The hard part is not the paper ledger. It is keeping a trading agent useful while the kernel and the proxy, not a prompt, decide what it cannot touch. That is the same shape as an ops or trading desk that wants an assistant without handing it the venue key.

## North Pole Security: NVIDIA OpenShell Award

This entry uses OpenShell 0.1.14.

- Landlock is a hard requirement. The live sandbox read `max_leverage: 3` and the append to that file failed with errno 13.
- The network policy names `/usr/bin/python3.12` for two public HTTPS hosts. `/usr/bin/curl` has no allow rule. curl to httpbin.org exited 7.
- The venue profile passed `openshell profile lint`. The API key is not in the git repo and was not copied into the sandbox image.
- `openshell-prover` says the real policy is `within_boundary` (exit 0) and the rogue policy `exceeds_boundary` (exit 1), with a counterexample of `POST /post` to httpbin.org. The output is `evidence/prover-results.txt`.
- A denial line in the gateway log was sent to Telegram by `scripts/ocsf_telegram_watcher.py`. Telegram returned message id 30869.

### OpenShell feedback (optional)

v0.1.14's `install.sh` refuses to install because that tag has no Debian package. The x86_64 tarballs and their checksum files do exist, and that is what we installed. The Docker driver binary is not in those tarballs. It had to be built from `ai-openshell/desktop` at the commit that pins OpenShell v0.1.14. Docker sandboxes then refused to launch until `openshell-gateway generate-certs` had written a local JWT signing key. `readlink -f` on python is `/usr/bin/python3.12`, not the `/usr/bin/python3` symlink. Setting `include_workdir: true` made the prover return `unsupported` until the workdir was concrete, so the checked policies set it false.

## Setup

https://github.com/ether-btc/clawvault

Local tests: `python -m pytest -q` (15 passed on the build machine). The Codespace steps and the measured outputs are in `STATE.md`. No tokens are in the repo.

## Agent Session

Planning and the Codespace commands were done in Hermes on a Raspberry Pi, model grok-4.7. Phase 1's Python modules were drafted by the omp coding lane (`opencode-go/subq-savant-1.4-free`) and then retested by the orchestrator. Optional transcript upload: https://dev.to/agent_sessions/new

## Final human checklist

1. Done: the live clip is https://youtu.be/0ds2gKE6rV4. Do not upload the old title-card reel.
2. Publish this file on DEV.to with the tag openclawchallenge before Thu Dec 24, 2026 08:59 CET.
3. Submit the OpenShell feedback survey: https://dev.to/survey/openshell-feedback-survey-9c7dbf60
4. Optional: share on X and mention @openclaw.
5. After judging, delete the Codespace `clawvault-p0b-x95qprvrwvwcv9p5`.
