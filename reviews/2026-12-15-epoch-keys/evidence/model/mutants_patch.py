"""Can the new tests fail? One textual mutant of the patched epoch.py at a time.

Design note design-bip-epoch-keys-1215. Not part of the target repository.
Usage: python3 -I -B mutants_patch.py <dir with the patched epoch.py, test_epoch.py, vectors.json> <scratch dir>
"""
import os
import re
import shutil
import subprocess
import sys

SRC, OUT = sys.argv[1], sys.argv[2]

MUTANTS = [
    ("qualifies ignores who drew the domain",
     "lineage.own is True\n            and type(domain)", "True\n            and type(domain)"),
    ("qualifies ignores the domain of the key",
     "and domain == lineage.domain", "and True"),
    ("qualifies ignores the epoch of the key",
     "and epoch == lineage.epoch", "and True"),
    ("qualifies ignores lost cursors",
     "and cursors_intact is True", "and True"),
    ("qualifies does not wait for the epoch to begin",
     "and rotation_epoch(height, span) >= epoch)", "and rotation_epoch(height, span) >= 0)"),
    ("qualifies accepts an unknown height",
     "and type(height) is int and 0 <= height <= U32\n            and rotation_epoch(height, span) >= epoch)",
     "and (height is None or rotation_epoch(height, span) >= epoch))"),
    ("first_open_epoch does not skip the current epoch",
     "+ margin, span) + 1\n", "+ margin, span)\n"),
    ("first_open_epoch ignores the margin",
     "- unsigned(margin, 0, U32)) + margin, span) + 1", "- unsigned(margin, 0, U32)), span) + 1"),
    ("rotate may run ahead of the clock",
     "    if after <= lineage.epoch:\n        raise ValueError(\"no later epoch to open yet\")\n    return replace(lineage, epoch=after)",
     "    return replace(lineage, epoch=max(after, lineage.epoch + 1))"),
    ("rotate works on a domain the signer did not draw",
     "if not isinstance(lineage, Lineage) or lineage.own is not True:", "if not isinstance(lineage, Lineage):"),
    ("check_rotation ignores the start height",
     "or self.start != self.epoch * unsigned(span, 1, U32)):", "):"),
    ("check_rotation ignores the epoch",
     "self.epoch != lineage.epoch\n", "False\n"),
]


def main():
    text = open(os.path.join(SRC, "epoch.py")).read()
    killed = 0
    for n, (name, old, new) in enumerate(MUTANTS):
        if text.count(old) != 1:
            print(f"mutant {n}: pattern found {text.count(old)} times: {name}")
            continue
        d = os.path.join(OUT, f"m{n}")
        os.makedirs(d, exist_ok=True)
        for f in ("test_epoch.py", "vectors.json"):
            shutil.copy(os.path.join(SRC, f), d)
        open(os.path.join(d, "epoch.py"), "w").write(text.replace(old, new))
        p = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True)
        failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", p.stderr, re.M)))
        killed += bool(failed)
        print(f"mutant {n:2d} {'KILLED' if failed else 'SURVIVED'}: {name}: {', '.join(failed) or '-'}")
    print(f"{killed} of {len(MUTANTS)} mutants killed")


if __name__ == "__main__":
    main()
