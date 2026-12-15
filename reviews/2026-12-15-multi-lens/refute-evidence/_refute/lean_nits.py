"""Refutation pass: build the two Lean nit variants of l1-safety-8 and l1-safety-9.

usage: lean_nits.py <repo>/bip-XXXX/Epoch.lean <workdir>
Requires lean on PATH (toolchain v4.36.0).
"""
import pathlib
import subprocess
import sys

src = pathlib.Path(sys.argv[1]).read_text().split("\n")
work = pathlib.Path(sys.argv[2])
print("line 1:", repr(src[0]), "| line 11:", repr(src[10]))
variants = {
    "n8_no_pos": [l for i, l in enumerate(src) if i != 10],
    "n9_no_import": [l for i, l in enumerate(src) if i != 0],
    "both": [l for i, l in enumerate(src) if i not in (0, 10)],
}
for name, lines in variants.items():
    d = work / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "Epoch.lean").write_text("\n".join(lines))
    r = subprocess.run(["lean", "-DwarningAsError=true", "-o", "Epoch.olean", "Epoch.lean"], cwd=d,
                       capture_output=True, text=True)
    out = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    r2 = subprocess.run(["leanchecker", "--verbose", "Epoch"], cwd=d, capture_output=True, text=True,
                        env={**__import__("os").environ, "LEAN_PATH": "."}) if r.returncode == 0 else None
    print("%-14s lean exit %d; %d output lines; leanchecker exit %s; axiom lines: %s" % (
        name, r.returncode, len(out), r2.returncode if r2 else "-", [l for l in out if "axioms" in l]))
