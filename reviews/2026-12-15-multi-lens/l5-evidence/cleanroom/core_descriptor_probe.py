"""Ask a local, offline regtest bitcoind what its BIP 380 parser does with the descriptor cases of finding l5-2/l5-3.

Starts bitcoind in regtest with no listening and no outbound connections in a private datadir, runs
`getdescriptorinfo` on each case, and stops it with `bitcoin-cli stop`.

usage: python3 -B core_descriptor_probe.py <datadir> <rpcport> <bip-0393.mediawiki>
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

datadir, port = sys.argv[1], sys.argv[2]
with open(sys.argv[3], "r", encoding="utf-8") as fh:
    bip393 = fh.read()
annotated = re.findall(r"<tt>([^<]*\?[^<]*#[a-z0-9]{8})</tt>", bip393)

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58check(payload):
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + s


# Secret key 1 (its public key is the generator point used in vectors.json), regtest/testnet WIF, compressed.
WIF_ONE = b58check(b"\xef" + (1).to_bytes(32, "big") + b"\x01")
G1 = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
G2 = "02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"
cases = [
    ("plain, valid checksum (vectors.json receive)", "wpkh(" + G1 + ")#ucxz0gak"),
    ("BIP 393 annotated, valid checksum", annotated[1]),
    ("no checksum", "wpkh(" + G1 + ")"),
    ("wrong checksum", "wpkh(" + G1 + ")#ucxz0gaq"),
    ("private key (WIF of secret 1), valid checksum", wse.descsum_create("wpkh(" + WIF_ONE + ")")),
    ("space after a comma, no checksum", "wsh(multi(1," + G1 + ", " + G2 + "))"),
]

os.makedirs(datadir, exist_ok=True)
common = ["-regtest", "-datadir=" + datadir, "-rpcport=" + port]
start = subprocess.run(["bitcoind"] + common + ["-listen=0", "-connect=0", "-dnsseed=0", "-fixedseeds=0",
                                                "-disablewallet", "-rpcbind=127.0.0.1", "-rpcallowip=127.0.0.1",
                                                "-daemonwait"], capture_output=True, text=True, timeout=120)
print("bitcoind start exit:", start.returncode, (start.stdout + start.stderr).strip()[:120])
try:
    v = subprocess.run(["bitcoin-cli"] + common + ["getnetworkinfo"], capture_output=True, text=True, timeout=60)
    info = json.loads(v.stdout)
    print("node:", info["subversion"], "version", info["version"], "connections", info["connections"])
    print("| case | getdescriptorinfo |")
    print("|---|---|")
    for name, d in cases:
        p = subprocess.run(["bitcoin-cli"] + common + ["getdescriptorinfo", d], capture_output=True, text=True, timeout=60)
        if p.returncode == 0:
            j = json.loads(p.stdout)
            res = "accepted: hasprivatekeys=%s, checksum=%s" % (str(j.get("hasprivatekeys")).lower(), j.get("checksum"))
        else:
            res = "REJECTED: " + " ".join(p.stderr.split())[:150]
        print("| %s | %s |" % (name, res))
finally:
    stop = subprocess.run(["bitcoin-cli"] + common + ["stop"], capture_output=True, text=True, timeout=60)
    print("stop:", stop.stdout.strip() or stop.stderr.strip())
    pidfile = os.path.join(datadir, "regtest", "bitcoind.pid")
    for _ in range(60):
        if not os.path.exists(pidfile):
            break
        time.sleep(0.5)
    print("pid file gone:", not os.path.exists(pidfile))
