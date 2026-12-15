#!/usr/bin/env python3
"""lab5: two executed facts about what a signer can learn from the transaction itself.

K  Segwit v0 (BIP 143) signatures do not commit to the amounts of the other inputs. With amounts taken
   from host-supplied data, two signing sessions that each show a debit under the cap combine into one
   valid transaction whose real debit is above the cap (the excess goes to fees). Uses the draft's own
   sample descriptors and first test-vector record (max_debit 250,000 sat).
L  nLockTime is enforced by consensus: a transaction with nLockTime = L (and a non-final sequence)
   cannot be mined below height L+1, whatever height the host claimed to the signer.
"""
import hashlib
import json
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node, tma  # noqa: E402

sys.path.insert(0, "<local>/l4/bip-XXXX")
import epoch  # noqa: E402

W = "w"
state = {"t": None}
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
V_RECV = "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak"


def wif_regtest(secret_int):
    data = b"\xef" + secret_int.to_bytes(32, "big") + b"\x01"
    raw = data + hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    v = int.from_bytes(raw, "big")
    out = ""
    while v:
        v, r = divmod(v, 58)
        out = B58[r] + out
    return out


def mine(n, addr, count):
    for _ in range(count):
        state["t"] += 600
        n.cli("setmocktime", state["t"])
        n.cli("generatetoaddress", 1, addr)


def rd_varint(b, o):
    v = b[o]
    if v < 0xFD:
        return v, o + 1
    size = {0xFD: 2, 0xFE: 4, 0xFF: 8}[v]
    return int.from_bytes(b[o + 1:o + 1 + size], "little"), o + 1 + size


def wr_varint(v):
    assert v < 0xFD
    return bytes([v])


def split_segwit_tx(raw):
    """Return (prefix_without_marker, witnesses[list of list of bytes], locktime) for a segwit-serialized tx."""
    assert raw[4] == 0 and raw[5] == 1, "not segwit-serialized"
    o = 6
    nin, o = rd_varint(raw, o)
    for _ in range(nin):
        o += 36
        ln, o = rd_varint(raw, o)
        o += ln + 4
    nout, o = rd_varint(raw, o)
    for _ in range(nout):
        o += 8
        ln, o = rd_varint(raw, o)
        o += ln
    body = raw[:4] + raw[6:o]
    wits = []
    for _ in range(nin):
        cnt, o = rd_varint(raw, o)
        items = []
        for _ in range(cnt):
            ln, o = rd_varint(raw, o)
            items.append(raw[o:o + ln])
            o += ln
        wits.append(items)
    lock = raw[o:o + 4]
    assert o + 4 == len(raw)
    return body, wits, lock


def join_segwit_tx(body, wits, lock):
    out = body[:4] + b"\x00\x01" + body[4:]
    for items in wits:
        out += wr_varint(len(items))
        for it in items:
            out += wr_varint(len(it)) + it
    return out + lock


def exp_k(n, addr):
    print("== K: debit cap vs host-supplied input amounts (segwit v0, the draft's sample wpkh descriptors) ==")
    vec = json.load(open("<local>/l4/bip-XXXX/vectors.json"))["valid"][0]
    rec = epoch.Epoch.decode(bytes.fromhex(vec["wire"]))
    print(f"  record: first valid vector, id={rec.identifier().hex()[:16]}.. max_debit={rec.max_debit} sat")
    addr_g = n.cli("deriveaddresses", V_RECV)[0]
    spk_g = n.cli("validateaddress", addr_g)["scriptPubKey"]
    outs = []
    for _ in range(2):
        txid = n.cli("sendtoaddress", addr_g, "0.00200000", wallet=W)
        dec = n.cli("decoderawtransaction", n.cli("gettransaction", txid, wallet=W)["hex"])
        vout = [o["n"] for o in dec["vout"] if o["scriptPubKey"]["hex"] == spk_g][0]
        outs.append((txid, vout))
    mine(n, addr, 1)
    (ta, va), (tb, vb) = outs
    payee = n.cli("getnewaddress", "", "bech32", wallet=W)
    raw = n.cli("createrawtransaction", [{"txid": ta, "vout": va, "sequence": 0xFFFFFFFD}, {"txid": tb, "vout": vb, "sequence": 0xFFFFFFFD}],
                [{payee: "0.00200000"}], 0)
    true_in, fake = 200000, 546
    print(f"  inputs A and B: {true_in} sat each (receive address of the registered policy); one output: 200000 sat to an outside address; no change")
    try:
        rec.debit(2 * true_in, 0)
        print("  honest view: debit(400000, 0) accepted ?!")
    except ValueError as e:
        print(f"  honest view: epoch.debit(inputs=400000, verified_change=0) -> ValueError('{e}')  (a conforming signer refuses)")
    wif = wif_regtest(1)
    sessions = []
    for label, amt_a, amt_b in (("session 1", true_in, fake), ("session 2", fake, true_in)):
        seen = rec.debit(amt_a + amt_b, 0)
        prev = [{"txid": ta, "vout": va, "scriptPubKey": spk_g, "amount": f"{amt_a / 1e8:.8f}"},
                {"txid": tb, "vout": vb, "scriptPubKey": spk_g, "amount": f"{amt_b / 1e8:.8f}"}]
        s = n.cli("signrawtransactionwithkey", raw, [wif], prev)
        errs = [f"input {e['vout'] if False else e['txid'][:8]}:{e['error']}" for e in s.get("errors", [])]
        print(f"  {label}: host says A={amt_a} B={amt_b} -> debit seen by signer = {seen} <= cap {rec.max_debit}: signs. complete={s['complete']} errors={len(errs)}")
        sessions.append(split_segwit_tx(bytes.fromhex(s["hex"])))
    body, w1, lock = sessions[0]
    _, w2, _ = sessions[1]
    final = join_segwit_tx(body, [w1[0], w2[1]], lock).hex()
    res = tma(n, [final])
    print(f"  combined (witness A from session 1, witness B from session 2): testmempoolaccept -> {res}")
    txid = n.cli("sendrawtransaction", final, 0)
    mine(n, addr, 1)
    conf = n.cli("gettxout", txid, 0)
    print(f"  broadcast and mined: txid={txid[:16]}.. output confirmations={conf['confirmations']}; real debit = 400000 sat > cap {rec.max_debit}; fee = 200000 sat")


def exp_l(n, addr):
    print("\n== L: nLockTime as a consensus-enforced floor on the confirmation height ==")
    u = sorted(n.cli("listunspent", 1, 9999999, wallet=W), key=lambda x: -x["amount"])[0]
    h0 = n.cli("getblockcount")
    lock = h0 + 3
    raw = n.cli("createrawtransaction", [{"txid": u["txid"], "vout": u["vout"], "sequence": 0xFFFFFFFE}],
                [{addr: f"{u['amount'] - 0.00001:.8f}"}], lock)
    tx = n.cli("signrawtransactionwithwallet", raw, wallet=W)["hex"]
    print(f"  real tip height {h0}; host claims height {lock} to obtain more credit; transaction carries nLockTime={lock}")
    for _ in range(4):
        h = n.cli("getblockcount")
        print(f"    tip={h}: {tma(n, [tx])}")
        if h >= lock:
            break
        mine(n, addr, 1)


def main():
    n = Node("lab1b", rpcport=28771)
    n.start()
    try:
        n.try_cli("loadwallet", W)
        info = n.cli("getblockchaininfo")
        state["t"] = info["time"]
        n.cli("setmocktime", state["t"])
        addr = n.cli("getnewaddress", "", "bech32", wallet=W)
        exp_k(n, addr)
        exp_l(n, addr)
    finally:
        n.stop()


if __name__ == "__main__":
    main()
