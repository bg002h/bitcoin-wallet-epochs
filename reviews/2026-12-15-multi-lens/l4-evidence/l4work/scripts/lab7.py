#!/usr/bin/env python3
"""lab7: a zero-fee version-3 (TRUC) parent with a fee-paying child.

The parent alone is refused by relay policy; parent+child are accepted as a package and mined in the
next block. A signer that reads "eligible for the next block" as "acceptable to a mempool on its own"
refuses the parent; a signer that reads it as consensus validity signs it.
"""
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node, tma  # noqa: E402

W = "w"


def v3(rawhex):
    assert rawhex.startswith("02000000")
    return "03000000" + rawhex[8:]


n = Node("lab1b", rpcport=28771)
n.start()
try:
    n.try_cli("loadwallet", W)
    info = n.cli("getblockchaininfo")
    t = info["time"]
    n.cli("setmocktime", t)
    addr = n.cli("getnewaddress", "", "bech32", wallet=W)
    u = sorted(n.cli("listunspent", 1, 9999999, wallet=W), key=lambda x: -x["amount"])[0]
    a2 = n.cli("getnewaddress", "", "bech32", wallet=W)
    praw = v3(n.cli("createrawtransaction", [{"txid": u["txid"], "vout": u["vout"], "sequence": 0xFFFFFFFD}], [{a2: f"{u['amount']:.8f}"}], 0))
    parent = n.cli("signrawtransactionwithwallet", praw, wallet=W)["hex"]
    pd = n.cli("decoderawtransaction", parent)
    spk = pd["vout"][0]["scriptPubKey"]["hex"]
    craw = v3(n.cli("createrawtransaction", [{"txid": pd["txid"], "vout": 0, "sequence": 0xFFFFFFFD}], [{addr: f"{u['amount'] - 0.00002:.8f}"}], 0))
    child = n.cli("signrawtransactionwithwallet", craw, [{"txid": pd["txid"], "vout": 0, "scriptPubKey": spk, "amount": f"{u['amount']:.8f}"}], wallet=W)["hex"]
    cd = n.cli("decoderawtransaction", child)
    print(f"parent: version={pd['version']} fee=0 sat; child: version={cd['version']} fee=2000 sat")
    print("parent alone, testmempoolaccept ->", tma(n, [parent]))
    sp = n.cli("submitpackage", [parent, child])
    print("submitpackage [parent, child]  ->", sp.get("package_msg"), {k[:8]: ("error" in v and v["error"]) or "accepted" for k, v in sp.get("tx-results", {}).items()})
    n.cli("setmocktime", t + 600)
    n.cli("generatetoaddress", 1, addr)
    h = n.cli("getblockcount")
    gp = n.cli("gettransaction", pd["txid"], wallet=W)
    gc = n.cli("gettransaction", cd["txid"], wallet=W)
    print(f"after one block (height {h}): parent blockheight={gp.get('blockheight')} child blockheight={gc.get('blockheight')}")
finally:
    n.stop()
