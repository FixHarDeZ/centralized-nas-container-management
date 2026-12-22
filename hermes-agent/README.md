# hermes-agent

Autonomous AI agent for Telegram and Discord, powered by [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent). Runs on Synology NAS via Docker Compose.

LINE messaging is handled by the separate `line-secretary` stack.

## Services

| Container | Role | Port |
|---|---|---|
| `hermes-gateway` | Gateway to Telegram + Discord (outbound polling) | — |
| `hermes-dashboard` | Web UI for monitoring + config | `5063` |

Dashboard has built-in basic auth (username/password configured via vault).

## Setup

### 1. Environment variables

Secrets are managed via `secrets/vault.sops.yaml` (sops+age encrypted). Run `make secrets` to generate `.env`.

Required vault keys under `stacks.hermes_agent`:
- `openrouter_api_key` — OpenRouter LLM access
- `telegram.bot_token` — Telegram bot token
- `telegram.allowed_users` — Comma-separated allowed user IDs
- `dashboard.basic_auth_user` — Dashboard login username
- `dashboard.password_hash` — scrypt hash of dashboard password
- `dashboard.basic_auth_password` — Plaintext password (for reference only)

### 2. Telegram bot

1. Message @BotFather on Telegram → `/newbot`
2. Copy the token → set as `TELEGRAM_BOT_TOKEN`
3. Find your user ID (message @userinfobot) → set as `TELEGRAM_ALLOWED_USERS`

### 3. Discord bot (optional)

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications) → New Application
2. Bot tab → Reset Token → copy → set as `DISCORD_BOT_TOKEN`
3. OAuth2 tab → URL Generator → scope: `bot`, permissions: `Send Messages`, `Read Message History` → invite to your server

### 4. Deploy

```
scripts/deploy.sh -s hermes-agent
```

Build takes ~5 minutes on first run (clones hermes-agent + installs deps).

### 5. First-boot config

Hermes generates a default `config.yaml` on first run. To customise model or channel settings:

```
docker exec -it hermes-gateway vi /opt/data/config.yaml
docker compose -f hermes-agent/docker-compose.yml restart hermes-gateway
```

### 6. Verify

```
docker logs hermes-gateway
```

Should show Telegram/Discord connected. Open dashboard at `http://<NAS_HOST>:5063`

## Dashboard Auth

Since v2026.7.1, hermes requires auth providers when binding to non-loopback addresses. The stack uses a wrapper script (`scripts/inject-dashboard-auth.sh`) that reads `DASHBOARD_PASSWORD_HASH` from env vars and injects `dashboard.basic_auth` into `config.yaml` before startup.

Login credentials are stored in `secrets/vault.sops.yaml`.

## Updating hermes-agent

To pull a newer version, update `HERMES_REF` in `docker-compose.yml`:

```
docker compose -f hermes-agent/docker-compose.yml build --no-cache
docker compose -f hermes-agent/docker-compose.yml up -d
```

## Repo-owned skills (Shopee clips)

`hermes-agent/skills/` is the source of truth for the `shopee-clip` (router), `flow-driver` (🤖 Flow over
CDP) and `gameplay-clips` (🎬 footage: games + brand product films) skills. Push, then run `make hermes-skills`: it pulls Hermes' clone
inside the container and runs `skills/sync.sh`, which copies the tracked files, pins the skills, and saves
any in-place edit (agent or curator) to `/opt/data/clips/skill-drift/` before overwriting it. The skills are not
locked: the lock's terminal heuristic blocked legit pipeline commands. Runtime data lives
in `/opt/data/clips/` (`jobs/`, `logs/`, `flow-state/`). Details: `skills/README.md`.

## Model fallbacks (volume-installed, not in the image)

`fallback_providers` in the live `/opt/data/config.yaml`: mimo (primary) → Claude Haiku through the catalog plugin
`claude-subscription-directsdk-experimental` (auth = `CLAUDE_CODE_OAUTH_TOKEN`) → Google AI plan through the catalog
plugin `antigravity-subscription-directsdk` (model `gemini-4-neon`). The second one drives Google's `agy` CLI, installed
by hand on the volume at `/opt/data/.local/bin/agy` (same pinned tarball + sha512 as `ai-deck/Dockerfile`) and signed in
once as the gateway user (`hermes`, HOME `/opt/data`; token `~/.gemini/antigravity-cli/antigravity-oauth-token`).
Plugins live in `/opt/data/plugins/`; a new provider plugin is picked up on first use without a gateway restart.
Check the chain with `hermes fallback check --live`, and confirm a real answer by `model=` in `agent.log`.
Caveats: Google restricts third-party use of personal Antigravity OAuth, and the token carries `cloud-platform` scope.
The plugin is pinned at 1.0.35 (upstream deprecated the provider in 1.0.36). Compose sets
`ANTIGRAVITY_DISABLE_CUSTOM_AGENT=1`: with its default `--agent hermes-inference-backend`, agy 1.6.x answers every
call with 429 `RESOURCE_EXHAUSTED` (8 retries, ~130 s) while quota is left, and agy >= 1.5.17 bills custom agents at 4x.
A 429 with `agy usage` showing quota = reproduce with and without `--agent` before blaming quota.
The volume clone also carries a local patch (`plugins/patches/`, 2026-12-21): no `--effort` when the id already ends
in its level (`gemini-4-neon-low`). Passing both made agy fail a turn now and then with `--effort is not supported for
model`, and Hermes then fell back to mimo. Re-apply it after any reinstall of the plugin. It does not fix the
fallback: the real cause is that Neon is sometimes missing from agy's model list (`not recognized as a known model`).
