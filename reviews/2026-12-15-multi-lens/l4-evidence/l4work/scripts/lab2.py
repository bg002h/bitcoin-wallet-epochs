#!/usr/bin/env python3
"""lab2: descriptor facts for the l4 review, checked with the BIP 380 reference checksum code
(copied from the BIP text), Bitcoin Core `getdescriptorinfo` / `deriveaddresses`, and the draft's
own reference codec (bip-XXXX/epoch.py).
"""
import hashlib
import hmac
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node  # noqa: E402

sys.path.insert(0, "<local>/l4/bip-XXXX")
import epoch  # noqa: E402  (the reference codec under review)

# ---- BIP 380 reference checksum code, verbatim from bip-0380.mediawiki ----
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
    if s[-9] != '#':
        return False
    if not all(x in CHECKSUM_CHARSET for x in s[-8:]):
        return False
    symbols = descsum_expand(s[:-9]) + [CHECKSUM_CHARSET.find(x) for x in s[-8:]]
    return descsum_polymod(symbols) == 1


def descsum_create(s):
    symbols = descsum_expand(s) + [0, 0, 0, 0, 0, 0, 0, 0]
    checksum = descsum_polymod(symbols) ^ 1
    return s + '#' + ''.join(CHECKSUM_CHARSET[(checksum >> (5 * (7 - i))) & 31] for i in range(8))


# ---- minimal BIP 32 public derivation (to build a child xpub) ----
P = 2**256 - 2**32 - 977
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def padd(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0:
        return None
    if a == b:
        lam = 3 * a[0] * a[0] * pow(2 * a[1], -1, P) % P
    else:
        lam = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (lam * lam - a[0] - b[0]) % P
    return x, (lam * (a[0] - x) - a[1]) % P


def pmul(k, pt):
    r = None
    while k:
        if k & 1:
            r = padd(r, pt)
        pt = padd(pt, pt)
        k >>= 1
    return r


def ser(pt):
    return bytes([2 + (pt[1] & 1)]) + pt[0].to_bytes(32, "big")


def parse_pub(b):
    x = int.from_bytes(b[1:], "big")
    y = pow((x * x * x + 7) % P, (P + 1) // 4, P)
    if (y & 1) != (b[0] & 1):
        y = P - y
    return x, y


def b58decode_check(s):
    v = 0
    for c in s:
        v = v * 58 + B58.index(c)
    raw = v.to_bytes(82, "big")
    data, chk = raw[:-4], raw[-4:]
    assert hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4] == chk
    return data


def b58encode_check(data):
    raw = data + hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    v = int.from_bytes(raw, "big")
    out = ""
    while v:
        v, r = divmod(v, 58)
        out = B58[r] + out
    return out


def ckd_pub(xpub, i):
    d = b58decode_check(xpub)
    ver, depth, chain, key = d[:4], d[4], d[13:45], d[45:78]
    il_ir = hmac.new(chain, key + i.to_bytes(4, "big"), hashlib.sha512).digest()
    child = padd(pmul(int.from_bytes(il_ir[:32], "big"), (GX, GY)), parse_pub(key))
    fp = hashlib.new("ripemd160", hashlib.sha256(key).digest()).digest()[:4]
    return b58encode_check(ver + bytes([depth + 1]) + fp + i.to_bytes(4, "big") + il_ir[32:] + ser(child))


REGTEST_GENESIS = bytes.fromhex("0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206")
V_RECV = "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak"
V_CHG = "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"


def record_for(recv, chg):
    """Does the draft's reference codec accept this pair, and what identifier results?"""
    try:
        pol = epoch.descriptors(recv, chg)
    except ValueError as e:
        return f"epoch.py REJECTS pair: {e}"
    e = epoch.Epoch(genesis=REGTEST_GENESIS, policy=pol, epoch=0, start=900000, period=144, initial=4, rate=1,
                    last=65535, max_debit=250000, depth=6, recovery=0)
    epoch.Epoch.decode(e.encode())
    return f"epoch.py ACCEPTS pair: policy={pol.hex()[:16]}.. id={e.identifier().hex()[:16]}.. (record decodes)"


def core(n, d):
    r = n.try_cli("getdescriptorinfo", d)
    if "rpc_error" in r:
        return "Core: REJECT (" + r["rpc_error"].replace("error code: -5\nerror message:\n", "")[:90] + ")"
    extra = ""
    if "multipath_expansion" in r:
        extra = "".join(f"\n      multipath_expansion[{i}]={x}" for i, x in enumerate(r["multipath_expansion"]))
    return f"Core: OK canonical={r['descriptor']}{extra}"


def addrs(n, d, rng=None):
    r = n.try_cli("deriveaddresses", d) if rng is None else n.try_cli("deriveaddresses", d, rng)
    return r


def run(n):
    print("== T1: the draft's sample descriptors (BIP 382 wpkh over a raw compressed key) ==")
    for d in (V_RECV, V_CHG):
        body = d[:-9]
        print(f"  {d}\n    BIP 380 descsum_check={descsum_check(d)} descsum_create(body)==vector: {descsum_create(body) == d}\n    {core(n, d)}")
    print(f"  addresses: receive={addrs(n, V_RECV)} change={addrs(n, V_CHG)}")

    print("\n== T2: space (0x20) is in the BIP 380 INPUT_CHARSET; the draft excludes it ==")
    k1 = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
    k2 = "02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"
    for body in (f"wpkh( {k1})", f"wpkh({k1} )", f"wsh(multi(2,{k1}, {k2}))", f"wsh(multi(2, {k1},{k2}))", f"wpkh({k1}) "):
        d = descsum_create(body)
        try:
            epoch.descriptors(d, V_CHG)
            ep = "epoch.py accepts"
        except ValueError as e:
            ep = f"epoch.py rejects ({e})"
        print(f"  {body[:28] + '..' + body[-14:]!r:50s} checksum_ok={descsum_check(d)} {core(n, d)[:60]} | {ep}")

    print("\n== T3: one valid spelling of a checksum; hardened marker h vs ' changes bytes, not scripts ==")
    print(f"  raw(deadbeef)#89f8spxm -> descsum_check={descsum_check('raw(deadbeef)#89f8spxm')} {core(n, 'raw(deadbeef)#89f8spxm')[:40]}")
    print(f"  raw(deadbeef)#89F8SPXM -> descsum_check={descsum_check('raw(deadbeef)#89F8SPXM')} {core(n, 'raw(deadbeef)#89F8SPXM')[:70]}")
    r = n.try_cli("createwallet", "dw")
    if "rpc_error" in r:
        n.try_cli("loadwallet", "dw")
    descs = n.cli("listdescriptors", wallet="dw")["descriptors"]
    recv_h = [x["desc"] for x in descs if x["desc"].startswith("wpkh(") and not x["internal"]][0]
    chg_h = [x["desc"] for x in descs if x["desc"].startswith("wpkh(") and x["internal"]][0]
    body_h = recv_h[:-9]
    origin_end = body_h.index("]")
    origin_start = body_h.index("[")
    body_q = body_h[:origin_start] + body_h[origin_start:origin_end].replace("h", "'") + body_h[origin_end:]
    recv_q = descsum_create(body_q)
    print(f"  wallet receive (as exported by Core): {recv_h}")
    print(f"  same with ' markers:                  {recv_q}")
    print(f"    {core(n, recv_q)}")
    a_h, a_q = addrs(n, recv_h, [0, 2]), addrs(n, recv_q, [0, 2])
    print(f"    derived addresses 0..2 identical: {a_h == a_q}  {a_h}")
    print(f"    as (receive, change):  {record_for(recv_h, recv_q)}")
    print(f"    honest pair for comparison: {record_for(recv_h, chg_h)}")
    print(f"    same wallet, receive re-spelled with ': {record_for(recv_q, chg_h)}")

    print("\n== T4: key-origin alias on the draft's own sample key ==")
    alias = descsum_create(f"wpkh([d34db33f/84h/1h/0h]{k1})")
    print(f"  {alias}\n    {core(n, alias)}\n    address={addrs(n, alias)} (sample receive address={addrs(n, V_RECV)})")
    print(f"    as (receive=sample, change=alias): {record_for(V_RECV, alias)}")

    print("\n== T5: child-xpub alias (the case BIP 388 warns about) ==")
    tpub = body_h[origin_end + 1:body_h.index("/", origin_end)]
    child0 = ckd_pub(tpub, 0)
    r5 = descsum_create(f"wpkh({tpub}/0/*)")
    c5 = descsum_create(f"wpkh({child0}/*)")
    a_r, a_c = addrs(n, r5, [0, 2]), addrs(n, c5, [0, 2])
    print(f"  receive: {r5}\n  change:  {c5}\n    {core(n, c5)[:40]}\n    derived addresses 0..2 identical: {a_r == a_c}  {a_r}")
    print(f"    {record_for(r5, c5)}")

    print("\n== T6: one BIP 389 multipath descriptor already yields the ordered receive/change pair ==")
    mp = descsum_create(body_h.replace("/0/*", "/<0;1>/*"))
    print(f"  {mp}\n    {core(n, mp)}")

    print("\n== T8: BIP 389 alone does not guarantee disjoint receive/change (same xpub, swapped tuples, sortedmulti) ==")
    key_o = body_h[len("wpkh("):body_h.index("/0/*")]
    mp8 = descsum_create(f"wsh(sortedmulti(2,{key_o}/<0;1>/*,{key_o}/<1;0>/*))")
    r8 = n.try_cli("getdescriptorinfo", mp8)
    if "rpc_error" in r8:
        print(f"  {mp8}\n    Core: REJECT {r8['rpc_error'][:120]}")
    else:
        e0, e1 = r8["multipath_expansion"]
        a0, a1 = addrs(n, e0, [0, 2]), addrs(n, e1, [0, 2])
        print(f"  {mp8}\n    Core: OK\n      multipath_expansion[0]={e0}\n      multipath_expansion[1]={e1}")
        print(f"    derived addresses 0..2 identical: {a0 == a1}  {a0}")
        print(f"    {record_for(e0, e1)}")

    print("\n== T9: extended-key version bytes are network-specific (mainnet xpub on a regtest node) ==")
    xp = descsum_create("wpkh([deadbeef/84h/0h/0h]xpub6ERApfZwUNrhLCkDtcHTcxd75RbzS1ed54G1LkBUHQVHQKqhMkhgbmJbZRkrgZw4koxb5JaHWkY4ALHY2grBGRjaDMzQLcgJvLJuZZvRcEL/0/*)")
    print(f"  {xp}\n    descsum_check={descsum_check(xp)} {core(n, xp)[:120]}")
    print(f"    with the regtest genesis in the record: {record_for(xp, V_CHG)}")

    print("\n== T7: BIP 393 annotated descriptor (test vector from the BIP) ==")
    ann = "wpkh(0260b2003c386519fc9eadf2b5cf124dd8eea4c4e68d5e154050a9346ea98ce600)?bh=150000#8kehtsrj"
    print(f"  {ann}\n    descsum_check={descsum_check(ann)} {core(n, ann)[:110]}\n    as receive with the sample change: {record_for(ann, V_CHG)}")


def main():
    n = Node("lab2", rpcport=28772)
    n.start()
    try:
        run(n)
    finally:
        n.stop()


if __name__ == "__main__":
    main()
