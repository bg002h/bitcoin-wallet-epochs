#!/usr/bin/env python3
"""lab6: a standard PSBT signer signs for every script leaf its key appears in.

One input, one signing key that appears in two tapscript leaves. Bitcoin Core's signer returns one
signature per (key, leaf) pair, as BIP 371 PSBT_IN_TAP_SCRIPT_SIG allows. With a one-time-signature
key each of those would be a separate slot, and only one of them ends up in the final witness.
"""
import hashlib
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node  # noqa: E402

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
G2 = "c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"  # x-only of 2G, used as internal key


def wif_regtest(secret_int):
    data = b"\xef" + secret_int.to_bytes(32, "big") + b"\x01"
    raw = data + hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    v = int.from_bytes(raw, "big")
    out = ""
    while v:
        v, r = divmod(v, 58)
        out = B58[r] + out
    return out


n = Node("lab6", rpcport=28775)
n.start()
try:
    r = n.try_cli("createwallet", "miner")
    if "rpc_error" in r:
        n.try_cli("loadwallet", "miner")
    maddr = n.cli("getnewaddress", "", "bech32", wallet="miner")
    if n.cli("getblockcount") < 101:
        n.cli("generatetoaddress", 101, maddr)
    k = wif_regtest(1)
    body = f"tr({G2},{{pk({k}),and_v(v:pk({k}),after(1))}})"
    info = n.cli("getdescriptorinfo", body)
    desc_priv = body + "#" + info["checksum"]
    print("public descriptor:", info["descriptor"])
    r = n.try_cli("createwallet", "signer", False, True)  # blank wallet, private keys enabled
    if "rpc_error" in r:
        n.try_cli("loadwallet", "signer")
    imp = n.cli("importdescriptors", [{"desc": desc_priv, "timestamp": "now"}], wallet="signer")
    print("importdescriptors:", [(x["success"], x.get("error", {}).get("message", "")) for x in imp])
    addr = n.cli("deriveaddresses", info["descriptor"])[0]
    txid = n.cli("sendtoaddress", addr, "0.01", wallet="miner")
    n.cli("generatetoaddress", 1, maddr)
    dec = n.cli("decoderawtransaction", n.cli("gettransaction", txid, wallet="miner")["hex"])
    vout = [o["n"] for o in dec["vout"] if o["scriptPubKey"].get("address") == addr][0]
    height = n.cli("getblockcount")
    psbt = n.cli("createpsbt", [{"txid": txid, "vout": vout, "sequence": 0xFFFFFFFD}], [{maddr: "0.00999000"}], height)
    done = n.cli("walletprocesspsbt", psbt, True, "DEFAULT", True, False, wallet="signer")  # sign=true, finalize=false
    d = n.cli("decodepsbt", done["psbt"])
    i0 = d["inputs"][0]
    sigs = i0.get("taproot_script_path_sigs", [])
    print(f"inputs=1, signing keys=1 (pubkey {sigs[0]['pubkey'][:16]}.. if any), leaves offered={len(i0.get('taproot_scripts', []))}")
    print(f"taproot_script_path_sigs returned by the signer: {len(sigs)}")
    for s in sigs:
        print(f"   pubkey={s['pubkey'][:16]}.. leaf_hash={s['leaf_hash'][:16]}.. sig={s['sig'][:16]}..")
    print("taproot_key_path_sig present:", "taproot_key_path_sig" in i0)
    fin = n.cli("finalizepsbt", done["psbt"])
    tx = n.cli("decoderawtransaction", fin["hex"])
    wit = tx["vin"][0]["txinwitness"]
    produced = {s["sig"] for s in sigs}
    print(f"final witness: {len(wit)} items; signatures used in the witness: {sum(1 for w in wit if w in produced)} of {len(sigs)} produced")
    print("testmempoolaccept:", [(x["allowed"], x.get("reject-reason", "")) for x in n.cli("testmempoolaccept", [fin["hex"]])])
finally:
    n.stop()
