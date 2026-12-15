"""Refutation pass: mutation gate for the proposed code-level fix set.

usage: mutants_fixed.py <fixed>/bip-XXXX <workdir>
Each mutant removes or weakens exactly one rule of epoch.py; the UNMODIFIED proposed
test_epoch.py and vectors.json must then fail. Prints one line per mutant.
"""
import pathlib
import shutil
import subprocess
import sys

src = pathlib.Path(sys.argv[1])
work = pathlib.Path(sys.argv[2])
code = (src / "epoch.py").read_text()

M = [
    ("none (unmodified)", None, None),
    ("decode: length is the only check",
     '''        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj
''', '''        obj = object.__new__(cls)
        for name, value in zip(cls.__dataclass_fields__, fields):
            object.__setattr__(obj, name, value)
        return obj
'''),
    ("decode: magic and version not checked", "if magic != MAGIC or reserved:", "if reserved:"),
    ("decode: reserved byte not checked", "if magic != MAGIC or reserved:", "if magic != MAGIC:"),
    ("decode: check bytes not compared", '''        if obj.encode() != raw:
            raise ValueError("checksum")
''', ""),
    ("recovery mode 2..255 accepted", "unsigned(self.recovery, 0, 1)", "unsigned(self.recovery, 0, 255)"),
    ("zero period accepted", "unsigned(self.period, 1, U32)", "unsigned(self.period, 0, U32)"),
    ("zero depth accepted", "unsigned(self.depth, 1, 65535)", "unsigned(self.depth, 0, 65535)"),
    ("debit limit not checked", "unsigned(self.max_debit, 0, MAX_SATS)", "unsigned(self.max_debit, 0, U64)"),
    ("debit limit off by one", "MAX_SATS = 2_100_000_000_000_000", "MAX_SATS = 2_100_000_000_000_001"),
    ("zero initial or rate accepted", "unsigned(v, 1, min(U32, self.last + 1))", "unsigned(v, 0, min(U32, self.last + 1))"),
    ("initial or rate above N accepted", "unsigned(v, 1, min(U32, self.last + 1))", "unsigned(v, 1, U32)"),
    ("descriptors: identical pair accepted", '''    if receive == change:
        raise ValueError("same descriptor")
''', ""),
    ("descriptors: space accepted", "any(c < 33 or c > 126 for c in b)", "any(c < 32 or c > 126 for c in b)"),
    ("descriptors: checksum not verified", '''if "?" in text or not checksum_ok(text):''', '''if "?" in text:'''),
    ("descriptors: annotation delimiter accepted", '''if "?" in text or not checksum_ok(text):''', '''if not checksum_ok(text):'''),
    ("descriptors: order ignored", "for text in (receive, change):\n        b = text.encode", "for text in sorted((receive, change)):\n        b = text.encode"),
    ("recover: same_record not required", "or same_record is not True or upper_height is None", "or upper_height is None"),
    ("recover: exclusive not required", "exclusive is not True or scheme_permits", "scheme_permits"),
    ("ceiling: no saturation at N", "return min(self.last + 1, self.initial + self.rate * periods)", "return self.initial + self.rate * periods"),
    ("recover: exhausted cut raised as a plain ValueError", 'raise Exhausted("exhausted")', 'raise ValueError("exhausted")'),
    ("debit: cap exclusive", "if self.max_debit and amount > self.max_debit:", "if self.max_debit and amount >= self.max_debit:"),
]
survivors = 0
for i, (name, old, new) in enumerate(M):
    d = work / ("m%02d" % i)
    d.mkdir(parents=True, exist_ok=True)
    c = code
    if old is not None:
        if c.count(old) != 1 and "--skip-missing" in sys.argv:
            print("%-42s not applicable to this tree" % name)
            continue
        assert c.count(old) == 1, (name, c.count(old))
        c = c.replace(old, new)
    (d / "epoch.py").write_text(c)
    for f in ("test_epoch.py", "vectors.json"):
        shutil.copy(src / f, d / f)
    r = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True)
    tail = [l for l in r.stderr.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    failed = sorted({l.split()[1] for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))})
    status = "passes" if r.returncode == 0 else "KILLED by " + ", ".join(failed)
    if old is not None and r.returncode == 0:
        survivors += 1
    print("%-42s %s  [%s]" % (name, status, " | ".join(tail)))
print("mutants: %d, surviving: %d" % (len(M) - 1, survivors))
