# ClawVault state

## Phase 0 — blocked before Codespace create

- Status: BLOCKED
- Blocker: the `gh` token for `ether-btc` has no `codespace` scope. `gh cs list` returned HTTP 403 and asked for `gh auth refresh -h github.com -s codespace`. Device login was started. No Codespace was created, so the Landlock gate has not run and no core-hours were spent.
- CS_NAME: none
- Repo: https://github.com/ether-btc/clawvault
- Bootstrap commit: 54fefa963fcb0fd13cae4d8b7cc40e872247ac4a

### What landed

- Public repo `ether-btc/clawvault`, branch `main`.
- `.devcontainer/devcontainer.json`: Ubuntu 24.04, `--privileged --init`, Docker-in-Docker feature tag 2, Node feature tag `node:2` at version 22, Python feature tag `python:1` at version 3.12.
- Deviation from the pasted plan: upstream's current Node feature README uses `node:2`, not `node:1`. `nodeGypDependencies` and Python `installTools` are off so the image build stays small. Phase 0 only needs Node 22 and Python 3.12.
- `.gitignore` covers `.env`, `*.key`, `*.pem`, `secrets/`, `*.sqlite3`, `__pycache__/`, `node_modules/`, and `tmp/`.
- Existing archived private repo `ether-btc/claw-vault` was left untouched. It is a different name.

### Env

`~/.clawvault-env` is mode 0600 and is not in git. It exports `GITHUB_OWNER`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `OPENCLAW_LLM_PROVIDER=openrouter`, and `OPENCLAW_LLM_API_KEY`. Values came from gopass (`hermes/local/TELEGRAM_BOT_TOKEN`, `hermes/local/OPENROUTER_API_KEY`) and the live cron delivery chat. Values are not recorded here.

### Not done

Landlock LSM check, `docker ps`, OpenShell install, OpenClaw install, Codespace stop.

### Next

After the device login adds the `codespace` scope, run `gh cs list`. If it works, create the 4-core Codespace and run the Landlock gate. If `landlock` is absent or `docker ps` fails, stop immediately, record the output here, and stop the Codespace.
