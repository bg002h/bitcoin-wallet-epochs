"""Refutation pass, M14: does the repository's own suite notice a decoder that checks only the length?

usage: m14_mutant.py <repo>/bip-XXXX <workdir> [<vectors.json to use instead>] [<test_epoch.py to use instead>]
Copies epoch.py, test_epoch.py and vectors.json into <workdir>/ref and <workdir>/mut, replaces the body of
Epoch.decode in mut by a length-only decoder, and runs the suite in both.
"""
import pathlib
import shutil
import subprocess
import sys

src = pathlib.Path(sys.argv[1])
work = pathlib.Path(sys.argv[2])
vec = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else src / "vectors.json"
test = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else src / "test_epoch.py"

OLD = '''        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj
'''
NEW = '''        obj = object.__new__(cls)  # MUTANT: length is the only check
        for name, value in zip(cls.__dataclass_fields__, fields):
            object.__setattr__(obj, name, value)
        return obj
'''
for name in ("ref", "mut"):
    d = work / name
    d.mkdir(parents=True, exist_ok=True)
    code = (src / "epoch.py").read_text()
    if name == "mut":
        assert code.count(OLD) == 1
        code = code.replace(OLD, NEW)
    (d / "epoch.py").write_text(code)
    shutil.copy(test, d / "test_epoch.py")
    shutil.copy(vec, d / "vectors.json")
    r = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True)
    tail = [line for line in r.stderr.splitlines() if line.startswith(("Ran ", "OK", "FAILED"))]
    print("%-3s exit=%d  %s" % (name, r.returncode, " | ".join(tail)))
