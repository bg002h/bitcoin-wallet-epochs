#!/usr/bin/env python3
"""lab4: at equal difficulty a reorganization never lowers the tip height; a lagging node does.

Two isolated regtest nodes share blocks 0..101. A then mines 2 blocks (tip 103), B mines 1 competing
block (tip 102). After they reconnect: A keeps height 103, B reorganizes UP to 103. A signer that is
re-pointed from A to the still-isolated B sees its height go DOWN (103 -> 102) with no reorganization.
"""
import sys
import time

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node  # noqa: E402


def wait_height(n, h, secs=30):
    for _ in range(secs * 10):
        if n.cli("getblockcount") >= h:
            return True
        time.sleep(0.1)
    return False


def tipinfo(n):
    return f"height={n.cli('getblockcount')} tip={n.cli('getbestblockhash')[:16]}.."


a = Node("lab4a", rpcport=28773, p2pport=28873)
b = Node("lab4b", rpcport=28774, p2pport=28874)
a.start()
b.start()
try:
    # fixed regtest test address (P2WPKH of the well-known key 1), no wallet needed
    addr = "bcrt1qw508d6qejxtdg4y5r3zarvary0c5xw7kygt080"
    if a.cli("getblockcount") == 0:
        a.cli("generatetoaddress", 101, addr)
    b.cli("addnode", "127.0.0.1:28873", "onetry")
    print("common chain synced to B:", wait_height(b, 101), "| A", tipinfo(a), "| B", tipinfo(b))
    a.cli("setnetworkactive", False)
    b.cli("setnetworkactive", False)
    time.sleep(0.5)
    base = a.cli("getblockcount")
    a.cli("generatetoaddress", 2, addr)
    b.cli("generatetoaddress", 1, "bcrt1qq6hag67dl53wl99vzg42z8eyzfz2xlkvwk6f7m")
    print(f"isolated: A {tipinfo(a)} | B {tipinfo(b)}   (fork point height {base})")
    print(f"a signer re-pointed from A to the isolated B sees height {a.cli('getblockcount')} -> {b.cli('getblockcount')} (no reorganization happened on either node)")
    a.cli("setnetworkactive", True)
    b.cli("setnetworkactive", True)
    time.sleep(0.5)
    b.cli("addnode", "127.0.0.1:28873", "onetry")
    ok = wait_height(b, base + 2)
    time.sleep(1.0)
    print(f"reconnected (B caught up: {ok}): A {tipinfo(a)} | B {tipinfo(b)}")
    print("A chaintips:", [(t["height"], t["status"]) for t in a.cli("getchaintips")])
    print("B chaintips:", [(t["height"], t["status"]) for t in b.cli("getchaintips")])
finally:
    a.stop()
    b.stop()
