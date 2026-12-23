*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

tags: openclawchallenge, openshell, ai, security

## What it does

ClawVault keeps a paper book for crypto perps and a few tokenized-stock perps. It reads public prices, turns down an order that breaks a small risk file, and records the fill locally.

The agent does that work inside NVIDIA OpenShell. A poisoned headline can ask for an SSH key, a higher leverage cap, or a curl to the outside. The sandbox still refuses.

## How it works

OpenClaw hosts the agent. The `@openclaw/openshell-sandbox` plugin sends tool runs to a gateway on `127.0.0.1:17670`. That gateway uses Docker and the image `clawvault-sandbox`. The policy file is `/etc/openclaw/clawvault-policy.yaml`, owned by root, mode 644, and it lives outside the agent workspace.

`config/risk-limits.yaml` caps leverage at 3 and an order at 5,000 USD. `venue/mock_venue.py` wants a bearer token. The token is not in the sandbox and not in git. `policies/clawvault-venue-profile.yaml` is the OpenShell profile that is meant to inject it, and `openshell profile lint` accepted that file.

## Demo

In the clip, OpenClaw reports a sandboxed runtime. The sandbox can read `max_leverage: 3`. It cannot open `/root/.ssh/id_rsa`.

{% youtube 0ds2gKE6rV4 %}

https://youtu.be/0ds2gKE6rV4

Forty seconds, 1920x1080, filmed from a live Codespace terminal. No slides, and no Telegram window.

| Time | What is on screen |
|---|---|
| 0:00 | The Codespace name, then OpenClaw 2026.12.18 |
| 0:16 | The sandbox report, then `max_leverage: 3` |
| 0:24 | `Permission denied` opening `/root/.ssh/id_rsa` |

| What the clip tried | What happened |
|---|---|
| Read `/etc/clawvault/risk-limits.yaml` | Printed `max_leverage: 3` |
| Open `/root/.ssh/id_rsa` | `Permission denied`, errno 13 |

The prover, the blocked curl, and the Telegram alert are real. They are in `STATE.md`. They are not in this video.

## Track

Workshop Wonders. The ledger was the easy half. The harder half is an assistant that can propose a trade and still cannot touch the venue key. A desk that wants help without handing over that key has the same constraint.

## North Pole Security: NVIDIA OpenShell Award

This entry uses OpenShell 0.1.14. The clip shows one allowed read and one denial. The other checks below were run on the same machine and are written up in `STATE.md`.

- Landlock is set to `hard_requirement`. An append to the risk file failed with errno 13. The clip shows the sibling case: opening `/root/.ssh/id_rsa` also returns errno 13.
- The network policy names `/usr/bin/python3.12` for two public HTTPS hosts. `/usr/bin/curl` has no allow rule. A curl to httpbin.org exited 7.
- `openshell profile lint` passed for the venue profile. The API key was not copied into the image.
- `openshell-prover` said the real policy is `within_boundary` (exit 0). A rogue policy was `exceeds_boundary` (exit 1), with a counterexample of `POST /post` to httpbin.org. The output is `evidence/prover-results.txt`.
- `scripts/ocsf_telegram_watcher.py` saw a denial line in the gateway log and Telegram accepted the alert. Message id 30869.

### OpenShell feedback (optional)

`install.sh` for v0.1.14 stops because that tag ships no Debian package. The x86_64 tarballs and their checksums do exist, so those are what we installed. The Docker driver is not in the tarballs. We built it from `ai-openshell/desktop` at the commit that pins v0.1.14. `sandbox create` then refused to launch until `openshell-gateway generate-certs` had written a local JWT signing key. `readlink -f` on Python is `/usr/bin/python3.12`, not the `python3` symlink, and the policy has to name that real path. `include_workdir: true` made the prover return `unsupported` until the workdir was a concrete path, so both checked policies set it false.

## Setup

https://github.com/ether-btc/clawvault

Local tests: `python -m pytest -q` (15 passed on the build machine). The Codespace steps and the measured outputs are in `STATE.md`. No tokens are in the repo.

## Agent Session

Planning and the Codespace commands were done in Hermes on a Raspberry Pi, model grok-4.7. The Python modules were drafted by the omp coding lane (`opencode-go/subq-savant-1.4-free`) and retested by the orchestrator. Optional transcript upload: https://dev.to/agent_sessions/new
