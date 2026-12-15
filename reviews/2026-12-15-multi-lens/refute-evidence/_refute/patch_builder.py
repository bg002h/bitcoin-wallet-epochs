"""Refutation pass: add the l1-safety-17 nit (a distinct exception for an exhausted cut) to build_fixed.py."""
import pathlib

p = pathlib.Path(__file__).with_name("build_fixed.py")
s = p.read_text()
E = [
    # epoch.py: new exception class and its use
    ("]\n(dst / \"epoch.py\").write_text(",
     "    ('''def unsigned(x, low, high):\n"
     "    if type(x) is not int or not low <= x <= high:\n"
     "        raise ValueError(\"integer range\")\n"
     "    return x\n"
     "''', '''def unsigned(x, low, high):\n"
     "    if type(x) is not int or not low <= x <= high:\n"
     "        raise ValueError(\"integer range\")\n"
     "    return x\n"
     "\n\n"
     "class Exhausted(ValueError):\n"
     "    \"\"\"A recovery cut equal to N. The caller durably retires stateful use of the key.\"\"\"\n"
     "'''),\n"
     "    ('''            raise ValueError(\"exhausted\")\n"
     "''', '''            raise Exhausted(\"exhausted\")\n"
     "'''),\n"
     "]\n(dst / \"epoch.py\").write_text("),
    # test_epoch.py: import and a test
    ("from epoch import Epoch, MAX_SATS, U32, U64, checksum_ok, descriptors\n'''),",
     "from epoch import Epoch, Exhausted, MAX_SATS, U32, U64, checksum_ok, descriptors\n'''),"),
    ("            other.recover(904_400, **{**BOUNDS, \"same_record\": False})\n\n    def test_small_domains(self):\n",
     "            other.recover(904_400, **{**BOUNDS, \"same_record\": False})\n\n"
     "    def test_exhausted_is_distinct(self):\n"
     "        # A cut that lands on N is reported apart from a refused recovery, so a\n"
     "        # caller can durably retire the key.\n"
     "        full = replace(A, last=3)\n"
     "        with self.assertRaises(Exhausted):\n"
     "            full.recover(H, **BOUNDS)\n"
     "        with self.assertRaises(ValueError) as refused:\n"
     "            full.recover(H, **{**BOUNDS, \"exclusive\": False})\n"
     "        self.assertNotIsInstance(refused.exception, Exhausted)\n\n"
     "    def test_small_domains(self):\n"),
]
for old, new in E:
    assert s.count(old) == 1, (s.count(old), old[:60])
    s = s.replace(old, new)
p.write_text(s)
print("builder patched")
