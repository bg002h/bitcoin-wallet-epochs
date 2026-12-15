"""The checksum code of BIP 380, taken from the BIP's own text and executed as printed.

load(path) reads the mediawiki source of BIP 380, takes the two <pre> blocks
that define INPUT_CHARSET ... descsum_check and descsum_create, executes them
and returns (descsum_check, descsum_create). Nothing from the draft's reference
implementation is used.
"""
import re


def load(path):
    text = open(path, encoding="utf-8").read()
    blocks = re.findall(r"<pre>\n(.*?)</pre>", text, flags=re.S)
    code = [b for b in blocks if "def descsum_check" in b or "def descsum_create" in b]
    assert len(code) == 2, len(code)
    scope = {}
    for block in code:
        exec(compile(block, "bip-0380.mediawiki", "exec"), scope)
    raw_check, create = scope["descsum_check"], scope["descsum_create"]
    assert raw_check("raw(deadbeef)#89f8spxm") and create("raw(deadbeef)") == "raw(deadbeef)#89f8spxm"

    def check(s):
        # The BIP's function indexes s[-9] and concatenates the result of
        # descsum_expand, which is None for a character outside INPUT_CHARSET.
        if len(s) < 9:
            return False
        if any(c not in scope["INPUT_CHARSET"] for c in s[:-9]):
            return False
        return bool(raw_check(s))

    return check, create
