"""Agent-written pages open sandboxed, and sandboxed pages cannot write back.

archify Explainers and diagrams land in out/ as HTML and open from the drawer
on the desk's own origin. nginx is the only thing standing between that page's
script and /chat/, /api/ and /ws, so these read the config the container
actually loads.
"""
import re
from pathlib import Path

CONF = (Path(__file__).resolve().parents[1] / "nginx" / "nginx.conf").read_text()


def block(head: str) -> str:
    start = CONF.index(head)
    return CONF[start:CONF.index("}", start)]


def test_markup_from_files_gets_an_opaque_origin_sandbox():
    policy = re.search(r'map \$sent_http_content_type \$files_sandbox \{(.*?)\}', CONF, re.S)
    assert policy, "files sandbox map missing"
    rule = re.search(r'"~\*\(html\|svg\|xml\)"\s+"([^"]+)"', policy.group(1))
    assert rule, "html/svg/xml must map to a policy"
    tokens = rule.group(1).split()
    assert tokens[0] == "sandbox"
    assert "allow-scripts" in tokens          # archify's viewer is script
    assert "allow-same-origin" not in tokens  # the whole point
    assert "allow-top-navigation" not in tokens
    for d in ("in", "out"):
        loc = block(f"location ^~ /files/{d}/ {{")
        assert "add_header Content-Security-Policy $files_sandbox always;" in loc, d
        assert 'add_header X-Content-Type-Options "nosniff" always;' in loc, d


def test_foreign_origin_writes_and_sockets_are_refused():
    rules = re.search(r'\$foreign_request \{(.*?)\}', CONF, re.S).group(1)
    patterns = [(re.compile(m.group(1)), m.group(2) == "1")
                for m in re.finditer(r'"~([^"]+)"\s+([01]);', rules)]

    def refused(origin, site, method, upgrade=""):
        key = f"{origin}|{site}|{method}|{upgrade}"
        for pattern, value in patterns:  # nginx: first regex match wins
            if pattern.search(key):
                return value
        return False

    # The sandboxed page: origin "null" on every request it makes.
    assert refused("null", "cross-site", "POST")
    assert refused("null", "cross-site", "GET", "websocket")
    assert refused("null", "", "POST")  # browsers without Sec-Fetch-*
    # Another site, or another stack on this host (same-site, other port).
    assert refused("https://evil.example", "cross-site", "POST")
    assert refused("https://host:15071", "same-site", "GET", "websocket")
    assert refused("", "same-site", "DELETE")
    # What the desk's own page and its tools send.
    assert not refused("https://host:15072", "same-origin", "POST")
    assert not refused("https://host:15072", "same-origin", "GET", "websocket")
    assert not refused("", "", "PUT")              # curl, desk-sync
    assert not refused("", "none", "GET")          # typed URL, home screen
    assert not refused("", "cross-site", "GET")    # a link from elsewhere
    assert re.search(r'server \{\s*listen 80;\s*if \(\$foreign_request\) \{ return 403; \}', CONF)
