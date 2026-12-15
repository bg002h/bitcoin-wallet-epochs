"""Refutation pass, M15 (l5-2, l6-3c, l5-3, l4-20): what the reference descriptors() accepts.
BIP 380 descsum_check below is transcribed from bip-0380.mediawiki (section Checksum).
usage: m15_desc.py <repo>/bip-XXXX <bip-0393.mediawiki> <bip-0380.mediawiki>"""
import re
import sys

sys.path.insert(0, sys.argv[1])
from epoch import descriptors  # noqa: E402

INPUT_CHARSET = "0123456789()[],'/*abcdefgh@:$%{}IJKLMNOPQRSTUVWXYZ&+-.;<=>?!^_|~ijklmnopqrstuvwxyzABCDEFGH`#\"\\ "
CHECKSUM_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
GENERATOR = [0xf5dee51989, 0xa9fdca3312, 0x1bab10e32d, 0x3706b1677a, 0x644d626ffd]


def descsum_polymod(symbols):
    chk = 1
    for value in symbols:
        top = chk >> 35
        chk = (chk & 0x7ffffffff) << 5 ^ value
        for i in range(5):
            chk ^= GENERATOR[i] if ((top >> i) & 1) else 0
    return chk


def descsum_expand(s):
    groups = []
    symbols = []
    for c in s:
        if c not in INPUT_CHARSET:
            return None
        v = INPUT_CHARSET.find(c)
        symbols.append(v & 31)
        groups.append(v >> 5)
        if len(groups) == 3:
            symbols.append(groups[0] * 9 + groups[1] * 3 + groups[2])
            groups = []
    if len(groups) == 1:
        symbols.append(groups[0])
    elif len(groups) == 2:
        symbols.append(groups[0] * 3 + groups[1])
    return symbols


def descsum_check(s):
    if len(s) < 9 or s[-9] != "#":
        return False
    if not all(x in CHECKSUM_CHARSET for x in s[-8:]):
        return False
    symbols = descsum_expand(s[:-9])
    if symbols is None:
        return False
    symbols = symbols + [CHECKSUM_CHARSET.find(x) for x in s[-8:]]
    return descsum_polymod(symbols) == 1


def descsum_create(s):
    symbols = descsum_expand(s) + [0, 0, 0, 0, 0, 0, 0, 0]
    checksum = descsum_polymod(symbols) ^ 1
    return s + "#" + "".join(CHECKSUM_CHARSET[(checksum >> (5 * (7 - i))) & 31] for i in range(8))


if __name__ == "__main__":
    b380 = open(sys.argv[3], encoding="utf-8").read()
    # the transcription must agree with BIP 380's own published checksum examples
    ex = re.findall(r"<tt>(raw\(deadbeef\)#[a-z0-9A-Z]{8})</tt>", b380)
    print("BIP 380 examples with 8-char checksum found in the text:", ex[:3], "->", [descsum_check(e) for e in ex[:3]])
    R = "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak"
    C = "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"
    print("vector descriptors pass descsum_check:", descsum_check(R), descsum_check(C))
    ann = re.findall(r"<tt>([^<]*\?[^<]*#[a-z0-9]{8})</tt>", open(sys.argv[2], encoding="utf-8").read())
    xprv = descsum_create("wpkh(xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi/0/*)")
    cases = [("BIP 393 test vector (annotated)", a) for a in ann] + [
        ("BIP 32 test-vector-1 xprv (private key)", xprv),
        ("no checksum", R[:-9]),
        ("wrong checksum", R[:-1] + "q"),
        ("not a descriptor", "a"),
    ]
    for label, d in cases:
        try:
            p = descriptors(d, C).hex()[:16]
            res = "reference ACCEPTS, policy " + p
        except ValueError as e:
            res = "reference rejects: %s" % e
        print("%-42s descsum_check=%-5s contains '?'=%-5s %s" % (label, descsum_check(d), "?" in d, res))
