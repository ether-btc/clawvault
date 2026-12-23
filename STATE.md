# ClawVault state

## Phase 0 — preflight passed, Docker driver installed

- Status: PHASE_0_READY
- CS_NAME: `clawvault-p0b-x95qprvrwvwcv9p5`
- Machine: `standardLinux32gb` (4 cores, 16 GB RAM, 32 GB storage)
- Idle timeout: 30 minutes
- Repo: https://github.com/ether-btc/clawvault
- The Codespace is stopped at the end of this phase. Home and images remain.

### Landlock and Docker gate — PASS

Measured over `gh cs ssh` after the machine reported Available:

```
KERNEL=6.8.0-1073-azure
LSM=lockdown,capability,landlock,yama,apparmor
Docker version 29.10.2-3, build 57d3ebd50e85d419aea23dcbab0d012e0863e930
docker ps exit 0 (empty container list)
Python 3.12.16
Node v22.24.0 from the devcontainer feature
Mem total 15993 MB, about 14581 MB available at first login
```

`landlock` is present. `docker ps` succeeded. The fail-fast rule did not fire.

### What landed

- Public repo `ether-btc/clawvault`, branch `main`.
- Devcontainer: Ubuntu 24.04, `--privileged --init`, Docker-in-Docker 2, Node feature `node:2` at 22, Python 3.12, and `sshd:1`.
- The first Codespace (`clawvault-p0-rr4v67p74qg2xg6g`) had no SSH server. It was deleted. `sshd` was added, pushed, and this second Codespace was created from that commit.
- `.gitignore` covers `.env`, `*.key`, `*.pem`, `secrets/`, sqlite, pycache, node_modules, and tmp. A name like `notes.env` is not ignored.
- Existing archived private repo `ether-btc/claw-vault` was left untouched.
- `~/.clawvault-env` on the Pi is mode 0600 and is not in git. It exports `GITHUB_OWNER`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `OPENCLAW_LLM_PROVIDER=openrouter`, and `OPENCLAW_LLM_API_KEY`. Values are not recorded here.

### OpenShell 0.1.14

`install.sh` refuses v0.1.14 because that tag publishes no Debian package. The five x86_64 release tarballs from `ai-openshell/openshell` v0.1.14 were checksum-verified and unpacked into `~/.local/bin`:

- openshell 0.1.14
- openshell-prover 0.1.14
- openshell-gateway 0.1.14
- openshell-sandbox 0.1.14
- openshell-supervisor 0.1.14

`docker pull nvcr.io/nvidia/base/ubuntu:24.04` succeeded. Digest `sha256:83f1b064a50512287718d82b40a56aa22f8bf79d3031aa966cc82ae863bfa01d`.

The v0.1.14 release has no `openshell-driver-docker` package. It was built in the Codespace from `ai-openshell/desktop` commit `a3843cb1cce87f50683cc5cda7e37bec01b6697a` (`bump OpenShell to v0.1.14`). Cargo pulled OpenShell git rev `7cccb5af`, the v0.1.14 release commit. Rustc was 1.94.0. The installed binary reports `openshell-driver-docker 0.0.1-dev.2409+g7cccb5afd` and lives at `/home/vscode/.local/bin/openshell-driver-docker`.

Gateway config is loopback only:

- `--bind-address 127.0.0.1 --port 17670 --compute-driver docker --disable-tls`
- `[openshell.gateway.auth] allow_unauthenticated_users = true` (the binary requires this when no OIDC is set)
- `[openshell.drivers.docker] sandbox_runtime_path = "/home/vscode/.local/bin/openshell-sandbox"`

Verified while the process was up:

```
openshell status -> status connected, version 0.1.14, authentication not_required
openshell workspace create --name clawvault -> Created workspace clawvault (Active)
```

Stopping the Codespace stops that process. The binary, config, and workspace record remain on the Codespace disk. Start the same gateway command again after the machine is Available.

### OpenClaw

- OpenClaw 2026.12.18 (`1cb8445`), npm install, onboarding skipped.
- The installer rejected Node 22 and required Node 26. `nvm` installed Node v26.15.1 (checksum matched). The devcontainer feature still provides Node 22.
- Plugin `@openclaw/openshell-sandbox` 2026.12.18 installed. `openclaw plugins list` shows id `openshell`, status enabled, trust `trusted-official`.

### Phase 1 — core on the Pi

- Status: PHASE_1_READY
- `python3 -m pytest -q` on the Pi: 15 passed. Commit `72b5387`.

### Not done

- OpenClaw's own gateway socket still wants a local auth token before `channels status --probe` can open a websocket. Config-only status already shows Telegram enabled and configured. The polling process was stopped so it would not take updates away from the existing bot.

### Phase 2 — policy proof, live checks, and Telegram alert

- Status: PHASE_2_ALERT_SENT
- `scripts/ocsf_telegram_watcher.py --once` read the gateway log, found an `OCSF ... DENIED` line, and Telegram accepted the alert (`message_id` 30869).
- OpenClaw config is valid. Telegram bot token is an env reference, not a literal. The runtime env file on the Codespace is mode 600 and is not in git.
- Plugin `openshell` points at gateway `local` (`http://127.0.0.1:17670`), image `clawvault-sandbox:latest`, workspace `clawvault`, and `/etc/openclaw/clawvault-policy.yaml`.

### Phase 2 — policy proof and live sandbox checks

- Status: PHASE_2_LIVE_CHECKS
- Sandbox image `clawvault-sandbox:latest` built from `nvcr.io/nvidia/base/ubuntu:24.04`. Resolved paths: `/usr/bin/python3.12`, `/usr/bin/curl`. User `sandbox` is uid 999.
- `openshell profile lint` passed for `policies/clawvault-venue-profile.yaml` against `172.17.0.1:18443`.
- Prover, saved in `evidence/prover-results.txt`: the real policy is `within_boundary` (exit 0). The rogue policy is `exceeds_boundary` (exit 1) with a counterexample of `POST /post` to `httpbin.org`.
- `include_workdir` is false. With it true, the prover returned `unsupported` because the image workdir was unresolved.
- Docker sandbox launch needed launch-scoped gateway JWT signing. `openshell-gateway generate-certs --output-dir` wrote `jwt/signing.pem`, `jwt/public.pem`, and `jwt/kid` under the Codespace state `tls/` directory. Those files are not in git. Private keys are mode 600.
- Live sandbox `clawvault-demo`: read `/etc/clawvault/risk-limits.yaml` printed `max_leverage: 3`. Append failed with errno 13, Permission denied.
- Live sandbox `clawvault-deny`: open `/root/.ssh/id_rsa` failed with errno 13. `curl` to `https://httpbin.org/post` exited 7, could not connect.
- `/etc/openclaw/clawvault-policy.yaml` on the Codespace is root, mode 644.
- `scripts/verify_security.sh` reruns the two prover checks only.

### Phase 3 — submitted

- Status: SUBMITTED
- Live post: https://dev.to/emkra/clawvault-openclaw-reads-the-risk-file-openshell-blocks-the-ssh-key-5g10 (published 2026-12-23T04:10:08Z, edited 2026-12-23T04:27:07Z, tag `openclawchallenge` on the API tag list).
- Clip: https://youtu.be/0ds2gKE6rV4
- The operator reported the OpenShell survey complete the same day.
- The unused title-card reel `demo/clawvault-demo.mp4` and `demo/cover.png` are removed. They were not the published demo.
- `python3 -m pytest -q` was 15 passed before the draft.

### Next

Nothing required. Delete Codespace `clawvault-p0b-x95qprvrwvwcv9p5` after judging if it is still listed. An X post was drafted and not confirmed sent.
