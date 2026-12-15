#!/usr/bin/env python3
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node  # noqa: E402

n = Node("lab1", rpcport=28771)
n.start()
try:
    print("loadwallet:", n.try_cli("loadwallet", "w"))
    print("listwallets:", n.cli("listwallets"))
    print("balances:", n.try_cli("getbalances", wallet="w"))
    print("walletinfo:", {k: v for k, v in n.cli("getwalletinfo", wallet="w").items() if k in ("txcount", "lastprocessedblock", "scanning", "birthtime")})
    lu = n.try_cli("listunspent", 1, 9999999, wallet="w")
    print("listunspent count:", len(lu) if isinstance(lu, list) else lu)
    lu0 = n.try_cli("listunspent", wallet="w")
    print("listunspent() count:", len(lu0) if isinstance(lu0, list) else lu0)
    print("chain:", {k: v for k, v in n.cli("getblockchaininfo").items() if k in ("blocks", "time", "mediantime", "initialblockdownload")})
finally:
    n.stop()
