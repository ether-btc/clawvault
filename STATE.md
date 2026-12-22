# ClawVault state

## Phase 0 — preflight passed, gateway not running

- Status: PHASE_0_PARTIAL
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

The gateway process does not stay up. Startup errors, in order:

1. TLS is required unless `--disable-tls` is set. Loopback was started with `--disable-tls`.
2. No user auth is configured. The binary's own local-dev opt-in was written: `[openshell.gateway.auth] allow_unauthenticated_users = true`, bind `127.0.0.1:17670` only.
3. It then exits because `openshell-driver-docker` is not in the v0.1.14 release assets. The driver source is `ai-openshell/desktop` `crates/openshell-driver-docker`, and that repo has no GitHub release. The gateway was not left running. `openshell workspace create` was not run.

### OpenClaw

- OpenClaw 2026.12.18 (`1cb8445`), npm install, onboarding skipped.
- The installer rejected Node 22 and required Node 26. `nvm` installed Node v26.15.1 (checksum matched). The devcontainer feature still provides Node 22.
- Plugin `@openclaw/openshell-sandbox` 2026.12.18 installed. `openclaw plugins list` shows id `openshell`, status enabled, trust `trusted-official`.

### Not done

- Docker compute driver binary, so no running gateway and no `clawvault` workspace.
- Phase 1 application code.

### Next

Phase 1 can start on the Pi without the gateway. Before Phase 2, install `openshell-driver-docker` at the 0.1.14 protocol inside this Codespace, then start the loopback gateway again. Do not begin Phase 1 until the operator says to continue.
