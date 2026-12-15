"""Every link on a line added by a PR: fetch it (HTTP status) or resolve it in the PR's tree.

usage: python3 -I -B links.py <repo> <base ref> <head ref> <worktree of head>
"""
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO, BASE, HEAD, TREE = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
diff = subprocess.run(["git", "-C", REPO, "diff", "-U0", BASE, HEAD], capture_output=True, text=True).stdout
cur, seen = None, []
for line in diff.splitlines():
    if line.startswith("+++ b/"):
        cur = line[6:]
    elif line.startswith("+") and not line.startswith("+++"):
        for text, url in re.findall(r"\[([^\]]*)\]\(([^)\s]+)\)", line):
            if (cur, url) not in seen:
                seen.append((cur, url))


def slug(h):
    h = h.strip().lower()
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


for f, url in seen:
    if url.startswith("http"):
        req = urllib.request.Request(url.split("#")[0], headers={"User-Agent": "curl/8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                status = r.status
        except Exception as e:  # noqa: BLE001
            status = f"ERROR {e}"
        print(f"{f}: {url} -> HTTP {status}")
        continue
    path, _, frag = url.partition("#")
    target = (TREE / f).parent / path if path else TREE / f
    ok = target.exists()
    note = ""
    if ok and frag:
        heads = [slug(m) for m in re.findall(r"^#+ (.*)$", target.read_text(), re.M)]
        note = f" anchor '{frag}' present: {frag in heads}"
    print(f"{f}: {url} -> {'exists' if ok else 'MISSING'} ({target.relative_to(TREE) if ok else target}){note}")
print("links on added lines:", len(seen))
