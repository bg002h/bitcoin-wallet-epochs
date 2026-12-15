#!/usr/bin/env python3
"""lab8: coinbase maturity boundary. A coinbase output confirmed at height h is spendable in a block at
height H+1 exactly when H + 1 - h >= 100."""
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node, tma  # noqa: E402

W = "w"
n = Node("lab1b", rpcport=28771)
n.start()
try:
    n.try_cli("loadwallet", W)
    info = n.cli("getblockchaininfo")
    n.cli("setmocktime", info["time"])
    addr = n.cli("getnewaddress", "", "bech32", wallet=W)
    H = info["blocks"]
    for h in (H + 1 - 100, H + 1 - 99):
        blk = n.cli("getblock", n.cli("getblockhash", h), 2)
        cb = blk["tx"][0]
        raw = n.cli("createrawtransaction", [{"txid": cb["txid"], "vout": 0}], [{addr: f"{cb['vout'][0]['value'] - 0.00001:.8f}"}], 0)
        s = n.cli("signrawtransactionwithwallet", raw, wallet=W)
        print(f"tip H={H}: coinbase of height h={h}, H+1-h={H + 1 - h} -> {tma(n, [s['hex']])}")
finally:
    n.stop()
