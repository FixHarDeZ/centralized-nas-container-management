# ai-deck — Claude Code as a document desk, reached from a phone browser.
#
# One image, one process: ttyd serving a tmux session. The nginx sidecar
# (docker-compose.yml) owns the port, the basic auth and the static UI; this
# container is never published on the host.
#
# Pinned on purpose: bump CLAUDE_VERSION / SKILLS_REF by hand and redeploy.
# The image is built locally so watchtower never touches it (see compose
# labels) — nothing here changes unless someone edits these ARGs.

# Node 22 LTS — copied out of the official image rather than installed from
# NodeSource, same trick hermes-agent uses.
# Base images pinned by digest (tag kept for reading): the NAS only ever
# built from whatever it happened to have cached. `make desk-latest` bumps them.
FROM node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070 AS node_source

FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e AS desk_runtime

ARG CODEX_VERSION=0.175.0
ARG CLAUDE_VERSION=2.1.272
ARG SKILLS_REF=34040c9c568585f6929bedeaad110ad08f079624
ARG TTYD_VERSION=1.7.7
ARG TTYD_SHA256=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55
ARG MIMO_CODE_VERSION=0.1.18
ARG RTK_VERSION=0.49.0
ARG RTK_SHA256=7278231dfd7e6a730a4ab7f847b195bcf02289c2d57622b0dab75a6411100c8f
# Antigravity CLI (`agy`): <version>-<build id> as it appears in the release
# URL, plus the sha512 Google's own installer checks. `make desk-latest`
# bumps both from the installer's manifest.
ARG AGY_RELEASE=1.5.27-6126849739325440
ARG AGY_SHA512=10e4b681c388e020d56f25e07c1838d5dee2a23a57b2cd36bc354c02a58d212b6cbc3b0b7e713c8acd697ac1e74317abbd60aeebb6351ae21c3a158c7ecef8be

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TZ=Asia/Bangkok

# The office skills call soffice (pptx/docx/xlsx → pdf → png so Claude can
# look at what it produced), qpdf/pdftoppm for the pdf skill, and Thai fonts
# so a Thai deck renders with real glyphs instead of tofu in the preview.
# *-nogui variants skip the X/GTK stack — headless is all we ever run.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl git tmux procps less unzip zip jq ripgrep \
        python3 python3-pip python3-venv python-is-python3 \
        libreoffice-core-nogui libreoffice-impress-nogui \
        libreoffice-writer-nogui libreoffice-calc-nogui \
        poppler-utils qpdf \
        fonts-liberation fonts-dejavu-core fonts-thai-tlwg fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

COPY --chmod=0755 --from=node_source /usr/local/bin/node /usr/local/bin/
COPY --from=node_source /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -sf /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && \
    ln -sf /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# ttyd — static release binary, checksum-verified.
RUN set -eu; \
    curl -fsSL --retry 3 -o /usr/local/bin/ttyd \
        "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/ttyd.x86_64"; \
    echo "${TTYD_SHA256}  /usr/local/bin/ttyd" | sha256sum -c -; \
    chmod 0755 /usr/local/bin/ttyd

# rtk — same token-trimming Bash hook the workstation uses (rtk hook claude
# rewrites Claude's Bash calls to `rtk <cmd>` and filters the output).
# Static musl build; wired in via claude-settings.json + entrypoint.sh.
RUN set -eu; \
    curl -fsSL --retry 3 -o /tmp/rtk.tgz \
        "https://github.com/rtk-ai/rtk/releases/download/v${RTK_VERSION}/rtk-x86_64-unknown-linux-musl.tar.gz"; \
    echo "${RTK_SHA256}  /tmp/rtk.tgz" | sha256sum -c -; \
    tar -xzf /tmp/rtk.tgz -C /usr/local/bin rtk; \
    chmod 0755 /usr/local/bin/rtk; rm /tmp/rtk.tgz; \
    rtk --version

# Antigravity CLI — Google's agent harness on the user's Google AI plan.
# The release tarball the official install.sh downloads, without the script:
# that one installs whatever is newest into ~/.local/bin, which is the home
# volume here, and then edits shell rc files. Root-owned in /usr/local/bin,
# and its background self-updater is switched off below
# (AGY_CLI_DISABLE_AUTO_UPDATE, the CLI logs "Auto-update disabled via
# environment variable") — the pin holds the way it does for the npm agents.
RUN set -eu; \
    curl -fsSL --retry 3 -o /tmp/agy.tgz \
        "https://storage.googleapis.com/antigravity-public/antigravity-cli/${AGY_RELEASE}/linux-x64/cli_linux_x64.tar.gz"; \
    echo "${AGY_SHA512}  /tmp/agy.tgz" | sha512sum -c -; \
    tar -xzf /tmp/agy.tgz -C /tmp antigravity; \
    install -m 0755 /tmp/antigravity /usr/local/bin/agy; \
    rm -f /tmp/agy.tgz /tmp/antigravity

# Claude Code + the node side of the office skills (pptxgenjs for decks,
# docx for documents, react-icons/sharp for icon rasterising). Global so the
# skills' bare require() finds them without an npm install per job.
# MiMoCode (XiaomiMiMo/MiMo-Code) is the `mimo` harness: the same kind of
# tool loop as Claude Code, pointed at our mimo endpoint (mimocode.jsonc).
# npm rather than the curl|bash installer upstream also offers: this one
# takes a version pin, and everything in this image is pinned on purpose.
RUN npm install -g --no-fund --no-audit \
        "@anthropic-ai/claude-code@${CLAUDE_VERSION}" \
        "@openai/codex@${CODEX_VERSION}" \
    "@mimo-ai/cli@${MIMO_CODE_VERSION}" \
        pptxgenjs docx react-icons react react-dom sharp \
    && npm cache clean --force

# Python side of the skills. --break-system-packages because this is a
# single-purpose image with no distro-python consumer to protect.
RUN pip3 install --no-cache-dir --break-system-packages \
        python-pptx python-docx openpyxl pandas pillow \
        pypdf pdfplumber reportlab pdf2image defusedxml lxml \
        "markitdown[pptx,docx,xlsx,pdf]"

# Official Anthropic skills, pinned. Only the office ones get linked into the
# home volume at start (entrypoint.sh) — the rest stay on disk unused.
RUN git clone --depth 1 https://github.com/anthropics/skills.git /opt/skills \
    && cd /opt/skills && git fetch --depth 1 origin "${SKILLS_REF}" \
    && git checkout -q "${SKILLS_REF}" && rm -rf .git

# Non-root uid 1000: Claude Code refuses --dangerously-skip-permissions as
# root. gid 100 = DSM's `users` group — the share's Synology ACL is what
# grants access (mode bits are 777 and mean nothing), and the ACL entry we
# rely on is group:users, so the process must carry that gid.
RUN useradd -u 1000 -g 100 -m -d /home/claude -s /bin/bash claude \
    && mkdir -p /work && chown claude:users /work

# archify (HTML diagrams and Explainer pages, /opt/user-skills/archify): from
# v3 its `finalize` for a native diagram ends in a real-browser gate, so
# without a Chrome the agent can never deliver one. It drives the binary
# headless over a DevTools pipe — no display server. Its own lookup finds
# `chromium` on PATH. The desk runs as uid 1000 and the DSM kernel gives no
# unprivileged user namespaces, so Chrome's sandbox cannot start: the env
# below is archify's own opt-out (it adds --no-sandbox only as root
# otherwise, which is why a build-time run as root proves nothing).
# Late in the file on purpose: a layer this far down leaves node, ttyd, the
# npm globals, the agy tarball and pip cached when it changes.
# shm_size in docker-compose.yml is the other half: archify does not pass
# --disable-dev-shm-usage and docker's 64 MB /dev/shm kills Chrome quietly.
RUN apt-get update && apt-get install -y --no-install-recommends chromium \
    && rm -rf /var/lib/apt/lists/*
ENV ARCHIFY_CHROME_NO_SANDBOX=1

# --chmod everywhere: the tar|ssh upload lands files as 0700 and COPY keeps
# that; a 0700 root-owned tmux.conf is silently ignored by tmux as uid 1000.
COPY --chmod=0644 tmux.conf /etc/tmux.conf
# Baked in, not bind-mounted from ./work: directories under /volume2/docker
# carry the DSM share ACL and uid 1000 cannot read through them.
COPY --chmod=0644 work/CLAUDE.md /opt/ai-deck/work/CLAUDE.md
COPY --chmod=0644 claude-settings.json /opt/ai-deck/claude-settings.json
COPY --chmod=0755 statusline.sh /opt/ai-deck/statusline.sh
COPY --chmod=0755 done-hook.sh /opt/ai-deck/done-hook.sh
COPY --chmod=0644 upload.py /opt/ai-deck/upload.py
COPY --chmod=0644 codex_backend.py /opt/ai-deck/codex_backend.py
COPY --chmod=0644 mimo_backend.py /opt/ai-deck/mimo_backend.py
COPY --chmod=0644 agent_options.py claude_metadata.py /opt/ai-deck/
COPY --chmod=0644 usage_status.py login_link.py antigravity.py agy_settings.py agy_backend.py /opt/ai-deck/
COPY --chmod=0755 agy-statusline.sh /opt/ai-deck/agy-statusline.sh
COPY --chmod=0644 chat.py /opt/ai-deck/chat.py
COPY --chmod=0644 healthcheck.py /opt/ai-deck/healthcheck.py
COPY --chmod=0644 workspace_api.py workspaces.py chat_attachments.py deploy_bridge.py coding_terminal.py /opt/ai-deck/
# `ask <question>` — one-shot questions on the OpenAI wire, stdlib only. The
# name is `ask` and not `mimo` because MiMoCode's own binary is `mimo`.
# In the image, not the home volume: docker seeds a named volume once, so a
# file placed under /home/claude never reaches an already-deployed desk.
COPY --chmod=0755 ask.py /usr/local/bin/ask
COPY --chmod=0644 mimocode.jsonc /opt/ai-deck/mimocode.jsonc
COPY --chmod=0644 profile.sh /etc/profile.d/ai-deck.sh
COPY --chmod=0755 entrypoint.sh /usr/local/bin/entrypoint.sh
# The workstation's own skills (see skills.list, `make desk-skills`). Baked
# for the same reason work/CLAUDE.md is: a ./skills bind from /volume2/docker
# is 0700 to uid 1000 through the share ACL, and chmod on the NAS does not
# stick. Last COPY on purpose — changing a skill rebuilds this layer and the
# sanity check, not the apt/npm ones above. 0755 because archify ships
# executables its own instructions tell the agent to run.
COPY --chmod=0755 skills/ /opt/user-skills/

# Global npm modules are not on require()'s path by default — the skills do a
# bare require('pptxgenjs') from /work, so expose them.
ENV NODE_PATH=/usr/local/lib/node_modules

# COPY --chmod=0644 can also create non-traversable parent directories in
# BuildKit. uid 1000 needs directory execute bits as well as readable files.
RUN chmod 0755 /opt/ai-deck /opt/ai-deck/work
# Build-time sanity: the pieces the skills lean on must actually be here.
RUN soffice --version | head -1 \
    && claude --version \
    && codex --version \
    && mimo --version \
    && agy --version \
    && chromium --version \
    && node -e "require('pptxgenjs'); require('docx')" \
    && python3 -c "import pptx, docx, openpyxl, markitdown, pypdf"

USER claude
WORKDIR /work
ENV HOME=/home/claude \
    TERM=xterm-256color \
    DISABLE_AUTOUPDATER=1 \
    AGY_CLI_DISABLE_AUTO_UPDATE=1

EXPOSE 7681 7682 7683
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

# The optional coding service shares agent layers, but no document storage.
FROM desk_runtime AS coding
USER root
RUN apt-get update && apt-get install -y --no-install-recommends gh openssh-client make gcc g++ python3-dev \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /workspaces && chown 1000:100 /workspaces
COPY --chmod=0644 coding-tmux.conf /etc/coding-tmux.conf
COPY --chmod=0755 coding-entrypoint.sh /usr/local/bin/coding-entrypoint.sh
USER claude
WORKDIR /workspaces
ENV CODE_WORKER=1 WORKSPACE_ROOT=/workspaces CHAT_CWD=/workspaces WORK_DIR=/workspaces
ENTRYPOINT ["/usr/local/bin/coding-entrypoint.sh"]

# Keep the existing default build as the document desk.
FROM desk_runtime AS documents
