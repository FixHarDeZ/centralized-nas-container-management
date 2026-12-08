#!/usr/bin/env python3
"""Bump ai-deck's pinned versions to whatever upstream calls latest.

    make desk-latest          # rewrite the pins, then deploy the stack
    make desk-latest ARGS=-n  # just say what is behind, change nothing

The desk pins every piece of software it installs, and nothing in the
container can update itself: both agents are npm globals owned by root while
the container runs as uid 1000, so `claude`'s own updater cannot write to its
own install — and a self-update would be thrown away by the next deploy
anyway, since that recreates the container. Watchtower is no help either;
this image is built here rather than pulled from a registry.

What is left is editing the pin and rebuilding, and the only tedious part of
that is finding the number. This does that part. The pin stays in git, so a
release that breaks the phone UI is one `git revert` from being undone —
which is why this writes a version rather than `@latest`.

Base images (node, debian, nginx) are pinned by digest and bumped here too.
A new base digest invalidates every layer, so that rebuild is the slow one.

Not covered: ttyd and rtk, which are pinned by sha256 as well as version, so
bumping them means downloading the artefact to hash it. They also change once
a year, unlike the agents.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 20

NPM = "https://registry.npmjs.org/{}/latest"
HUB_TOKEN = "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/{}:pull"
HUB_MANIFEST = "https://registry-1.docker.io/v2/library/{}/manifests/{}"
# The multi-arch index first: its digest is what `docker pull <tag>` records,
# so a pin taken from here matches a locally cached image.
MANIFEST_TYPES = ", ".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])
GITHUB_HEAD = "https://api.github.com/repos/{}/commits/{}"


class Pin:
    """One pinned version: where it is written, and where to look it up."""

    def __init__(self, label, path, pattern, fetch, note="", show=None):
        self.label = label
        self.path = ROOT / path
        # Three groups: everything before the value, the value, everything
        # after. Anchored enough that a near-miss raises instead of writing
        # into the wrong line.
        self.pattern = re.compile(pattern)
        self.fetch = fetch
        self.note = note
        # How a value is printed; long ones (digests) are cut to 12 by default.
        self.show = show or (lambda v: v[:12] if len(v) > 20 else v)

    def current(self) -> str:
        text = self.path.read_text(encoding="utf-8")
        # The same pin may appear once per service (desk + coding worker);
        # they must agree, or a bump would silently leave one behind.
        values = {m[1] for m in self.pattern.findall(text)}
        if len(values) != 1:
            raise SystemExit(
                f"{self.label}: expected one pinned value in {self.path.relative_to(ROOT)}, "
                f"found {sorted(values) or 'none'} — the file's shape changed, fix this script"
            )
        return values.pop()

    def write(self, value: str) -> None:
        text = self.path.read_text(encoding="utf-8")
        new, count = self.pattern.subn(lambda m: m[1] + value + m[3], text)
        if count < 1:
            raise SystemExit(f"{self.label}: rewrite did not apply")
        self.path.write_text(new, encoding="utf-8")


def _get(url: str):
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise SystemExit(f"could not read {url}: {exc}") from exc


def npm(package: str):
    # /latest is the dist-tag the registry itself serves, i.e. exactly what an
    # unpinned `npm install -g <pkg>` would have taken.
    return lambda: _get(NPM.format(package.replace("/", "%2f")))["version"]


def github_head(repo: str, branch: str = "main"):
    # Unauthenticated: 60 requests an hour from one address, which a manual
    # bump never approaches.
    return lambda: _get(GITHUB_HEAD.format(repo, branch))["sha"]


def docker_hub(image: str, tag: str):
    """Digest a Docker Hub official image's tag points at right now."""
    def fetch():
        token = _get(HUB_TOKEN.format(image))["token"]
        request = urllib.request.Request(
            HUB_MANIFEST.format(image, tag), method="HEAD",
            headers={"Authorization": "Bearer " + token, "Accept": MANIFEST_TYPES})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                digest = response.headers.get("Docker-Content-Digest", "")
        except (urllib.error.URLError, TimeoutError) as exc:
            raise SystemExit(f"could not read {image}:{tag} from Docker Hub: {exc}") from exc
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise SystemExit(f"{image}:{tag}: registry sent no digest")
        return digest
    return fetch


AGY_MANIFEST = "https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json"
AGY_URL = re.compile(
    r"https://storage\.googleapis\.com/antigravity-public/antigravity-cli/"
    r"(\d+\.\d+\.\d+-\d+)/linux-x64/cli_linux_x64\.tar\.gz")


def antigravity():
    """Release + sha512 from the manifest Google's install.sh reads.

    One pin holding both lines: the build id and the hash only make sense as
    a pair, and a bump that moved one without the other would fail the build's
    sha512sum check at best. The Dockerfile rebuilds the URL from the release,
    so a manifest pointing anywhere else is refused here.
    """
    def fetch():
        data = _get(AGY_MANIFEST)
        match = AGY_URL.fullmatch(str(data.get("url", "")))
        sha = str(data.get("sha512", ""))
        if not match or not re.fullmatch(r"[0-9a-f]{128}", sha):
            raise SystemExit(f"Antigravity: unexpected manifest {data!r} — fix this script")
        return f"{match[1]}\nARG AGY_SHA512={sha}"
    return fetch


def base_image(label: str, path: str, image: str, tag: str) -> "Pin":
    return Pin(
        label, path,
        r"(FROM " + re.escape(f"{image}:{tag}") + r"@)(sha256:[0-9a-f]{64})(\s)",
        docker_hub(image, tag),
        note=f"{image}:{tag}; a new base = cold apt/npm build",
    )


PINS = [
    Pin(
        "Codex",
        "ai-deck/Dockerfile",
        r"(ARG CODEX_VERSION=)([^\s]+)(\n)",
        npm("@openai/codex"),
    ),
    Pin(
        "Claude Code",
        "ai-deck/docker-compose.yml",
        r'(CLAUDE_VERSION:\s*")([^"]+)(")',
        npm("@anthropic-ai/claude-code"),
    ),
    Pin(
        "MiMoCode",
        # Not in compose with the other two: the image installs it and nothing
        # passes it as a build arg, so the Dockerfile default is the pin.
        "ai-deck/Dockerfile",
        r"(ARG MIMO_CODE_VERSION=)([^\s]+)(\n)",
        npm("@mimo-ai/cli"),
    ),
    Pin(
        "Antigravity CLI",
        "ai-deck/Dockerfile",
        r"(ARG AGY_RELEASE=)(\d+\.\d+\.\d+-\d+\nARG AGY_SHA512=[0-9a-f]{128})(\n)",
        antigravity(),
        show=lambda v: v.split("-", 1)[0],
    ),
    Pin(
        "Office skills",
        "ai-deck/docker-compose.yml",
        r'(SKILLS_REF:\s*")([^"]+)(")',
        github_head("anthropics/skills"),
        note="anthropics/skills@main",
    ),
    base_image("Node base", "ai-deck/Dockerfile", "node", "22-bookworm-slim"),
    base_image("Debian base", "ai-deck/Dockerfile", "debian", "bookworm-slim"),
    base_image("nginx base", "ai-deck/nginx/Dockerfile", "nginx", "alpine"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "-n", "--dry-run", action="store_true",
        help="report what is behind without editing anything",
    )
    args = parser.parse_args()

    behind = []
    for pin in PINS:
        current = pin.current()
        latest = pin.fetch()
        same = current == latest
        mark = "  " if same else "→ "
        shown, target = pin.show(current), pin.show(latest)
        line = f"{mark}{pin.label:<16} {shown}"
        if not same:
            line += f"  →  {target}"
            behind.append((pin, latest))
        print(line + (f"   ({pin.note})" if pin.note else ""))

    if not behind:
        print("\nAlready on the latest of everything.")
        return 0

    if args.dry_run:
        # Zero even when something is behind: reporting is what was asked for,
        # and a non-zero exit here only makes `make` print a failure at someone
        # who got exactly the answer they wanted.
        print(f"\n{len(behind)} behind. Drop -n to write the pins.")
        return 0

    touched = set()
    for pin, latest in behind:
        pin.write(latest)
        touched.add(pin.path.relative_to(ROOT))

    print("\nRewrote: " + ", ".join(sorted(str(p) for p in touched)))
    print("Next:    git diff  →  ./scripts/deploy.sh -s ai-deck -y")
    print("The rebuild takes a few minutes and drops the open tmux session.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
