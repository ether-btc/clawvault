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

### Not done

- Phase 2 OpenShell policy, prover, and the security verification script.

### Phase 1 — core on the Pi

- Status: PHASE_1_READY
- Branch commit adds the paper core. Verified on the Pi with `python3 -m pytest -q`: 15 passed, no `PYTHONPATH` set.
- The coding lane landed the modules. A follow-up records a SQLite row after a successful venue submit, and `pytest.ini` sets `pythonpath = .` so the README command works.
- `simulate_compromise` only scans fixture text. It does not read SSH keys, call the network, or edit the risk file.
- The Codespace stayed stopped during this phase.

### Next

Phase 2 only after the operator says to continue. That phase needs the Codespace gateway started again.
