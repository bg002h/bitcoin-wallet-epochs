"""Fetch every link of bip-XXXX.md, README.md and DISCUSSION.md and check what it points at.

usage: python3 -I -B links.py <repo> <download dir>

For each distinct URL: one GET with curl (redirects followed), the final status
code, and one more check where the link names a place inside the page:
  github.com/.../blob/<ref>/<path>#La-Lb   the raw file at that ref has at least b lines
  github.com/.../blob/<ref>/<path>#anchor  the raw Markdown file has a heading with that anchor
  delvingbitcoin.org/t/<slug>/<id>[/<n>]   the raw text of post n (or 1) of that topic exists;
                                           the forum answers 200 for any post number
  any other URL with #fragment             the fetched page contains id="fragment" (or name=)
Relative links must exist in the repository; "#anchor" must match a heading of
the same file. Exit 1 if any link fails.
"""
import os
import re
import subprocess
import sys

REPO, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FILES = ["bip-XXXX.md", "README.md", "DISCUSSION.md"]
AGENT = "curl/8 (link check)"


def slug(heading):
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def get(url, name):
    path = os.path.join(OUT, name)
    r = subprocess.run(["curl", "-s", "-L", "--max-time", "60", "-A", AGENT, "-o", path, "-w", "%{http_code}", url],
                       capture_output=True, text=True)
    return r.stdout.strip(), path


links, failures, rows = {}, [], []
for name in FILES:
    text = open(os.path.join(REPO, name), encoding="utf-8").read()
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        links.setdefault(target, []).append(name)
    bare = set(re.findall(r"https?://[^\s)>\]]+", text)) - set(links)
    for target in bare:
        links.setdefault(target.rstrip(".,"), []).append(name)

n = 0
for target in sorted(links):
    where = sorted(set(links[target]))
    note = ""
    if not target.startswith("http"):
        base = where[0]
        if target.startswith("#"):
            text = open(os.path.join(REPO, base), encoding="utf-8").read()
            anchors = {slug(h) for h in re.findall(r"^#+ (.*)$", text, flags=re.M)}
            ok = target[1:] in anchors
            note = "heading in " + base
        else:
            ok = os.path.exists(os.path.join(REPO, target.split("#")[0]))
            note = "file in the repository"
        status = "local"
    else:
        n += 1
        url, _, fragment = target.partition("#")
        status, path = get(url, "%03d.body" % n)
        ok = status == "200"
        m = re.match(r"https://github\.com/([^/]+/[^/]+)/blob/([^/]+)/(.+)$", url)
        if ok and m and fragment:
            raw = "https://raw.githubusercontent.com/%s/%s/%s" % m.groups()
            rstatus, rpath = get(raw, "%03d.raw" % n)
            body = open(rpath, encoding="utf-8", errors="replace").read()
            lines = body.split("\n")
            span = re.match(r"L(\d+)-L(\d+)$", fragment)
            if span:
                a, b = int(span.group(1)), int(span.group(2))
                ok = rstatus == "200" and a <= b <= len(lines)
                note = "raw file has %d lines; line %d: %s" % (len(lines), a, lines[a - 1].strip()[:50] if ok else "?")
            else:
                anchors = {slug(h) for h in re.findall(r"^#+ (.*)$", body, flags=re.M)}
                ok = rstatus == "200" and fragment in anchors
                note = "heading anchor in the raw file"
        post = re.match(r"https://delvingbitcoin\.org/t/[^/]+/(\d+)(?:/(\d+))?$", url)
        if ok and post:
            rstatus, rpath = get("https://delvingbitcoin.org/raw/%s/%s" % (post.group(1), post.group(2) or "1"),
                                 "%03d.raw" % n)
            body = open(rpath, encoding="utf-8", errors="replace").read()
            ok = rstatus == "200" and len(body.strip()) > 0
            note = "raw post has %d bytes" % len(body.encode()) if ok else "no such post"
        elif ok and fragment and not m:
            body = open(path, encoding="utf-8", errors="replace").read()
            ok = ('id="%s"' % fragment) in body or ('name="%s"' % fragment) in body
            note = "id in the page"
    rows.append((status, "ok" if ok else "FAIL", target, ",".join(where), note))
    if not ok:
        failures.append(target)

for status, verdict, target, where, note in rows:
    print("%-5s %-4s %s  [%s]%s" % (status, verdict, target, where, "  " + note if note else ""))
print("links: %d distinct, %d fetched, %d failed" % (len(rows), n, len(failures)))
sys.exit(1 if failures else 0)
