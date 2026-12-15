#!/usr/bin/env python3
"""lab1: next-block eligibility facts, executed on Bitcoin Core regtest.

A  nLockTime (height): strict "<" against the candidate height (tip+1)
B  nLockTime (time):   compared with median-time-past of the tip, not tip time or wall clock
C  BIP 68 height-based relative lock boundary
D  BIP 68 time-based relative lock boundary (two MTP values)
E  unconfirmed parent: child alone vs (parent, child) package
F  coinbase maturity: coin is in the UTXO set but not spendable in the next block
G  zero-fee transaction: refused by relay policy, valid in a block
"""
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node, RpcError, tma  # noqa: E402

W = "w"
T0 = 1_700_000_000
state = {"t": None}


def mine(n, addr, count):
    for _ in range(count):
        state["t"] += 600
        n.cli("setmocktime", state["t"])
        n.cli("generatetoaddress", 1, addr)


def tip(n):
    i = n.cli("getblockchaininfo")
    return i["blocks"], i["time"], i["mediantime"]


def build(n, ins, outs, locktime=0, prevtxs=None):
    raw = n.cli("createrawtransaction", ins, outs, locktime)
    if prevtxs is None:
        s = n.cli("signrawtransactionwithwallet", raw, wallet=W)
    else:
        s = n.cli("signrawtransactionwithwallet", raw, prevtxs, wallet=W)
    if not s.get("complete"):
        raise RpcError(f"sign incomplete: {s}")
    return s["hex"]


def amt(x):
    return f"{x:.8f}"


def run(n):
    H, ttime, mtp = tip(n)
    state["t"] = max(T0, ttime)
    # The wallet skips blocks older than its birth time, so set the mock clock before creating it.
    n.cli("setmocktime", state["t"])
    r = n.try_cli("createwallet", W)
    if isinstance(r, dict) and "rpc_error" in r:
        n.try_cli("loadwallet", W)
    addr = n.cli("getnewaddress", "", "bech32", wallet=W)
    if H < 130:
        mine(n, addr, 130 - H)
    H, ttime, mtp = tip(n)
    print(f"version: {n.cli('getnetworkinfo')['subversion']}")
    print(f"tip height H={H} tip.time={ttime} MTP(tip)={mtp} (tip.time-MTP={ttime - mtp}s) mocktime(now)={state['t']}")

    utxos = sorted(n.cli("listunspent", 1, 9999999, wallet=W), key=lambda u: -u["confirmations"])
    it = iter(utxos)

    def nxt():
        return next(it)

    print("\n== A: nLockTime, height-based (candidate height = H+1) ==")
    u = nxt()
    for lt, seq, label in ((H, 0xFFFFFFFE, "nLockTime=H"), (H + 1, 0xFFFFFFFE, "nLockTime=H+1"),
                           (H + 1, 0xFFFFFFFF, "nLockTime=H+1 but every nSequence=0xffffffff")):
        tx = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": seq}], [{addr: amt(u["amount"] - 0.00001)}], lt)
        print(f"  {label:48s} -> {tma(n, [tx])}")

    print("\n== B: nLockTime, time-based (reference = MTP of the tip) ==")
    u = nxt()
    for lt, label in ((mtp - 1, "nLockTime=MTP-1"), (mtp, "nLockTime=MTP"),
                      (ttime - 1, "nLockTime=tip.time-1 (already 'in the past' by tip time and by clock)")):
        tx = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": 0xFFFFFFFE}], [{addr: amt(u["amount"] - 0.00001)}], lt)
        print(f"  {label:70s} -> {tma(n, [tx])}")

    print("\n== C: BIP 68 height-based relative lock on a coin confirmed at height h ==")
    u = nxt()
    conf = u["confirmations"]
    h = H - conf + 1
    print(f"  coin height h={h}, confirmations={conf}, candidate height H+1={H + 1}")
    for nrel, label in ((conf, f"nSequence={conf}   (h+n = H+1)"), (conf + 1, f"nSequence={conf + 1}   (h+n = H+2)")):
        tx = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": nrel}], [{addr: amt(u["amount"] - 0.00001)}], 0)
        print(f"  {label:40s} -> {tma(n, [tx])}")

    print("\n== D: BIP 68 time-based relative lock (512 s units) ==")
    u = nxt()
    conf = u["confirmations"]
    h = H - conf + 1
    hdr_prev = n.cli("getblockheader", n.cli("getblockhash", h - 1))
    hdr_coin = n.cli("getblockheader", n.cli("getblockhash", h))
    coin_mtp = hdr_prev["mediantime"]
    delta = mtp - coin_mtp
    k_ok = delta // 512
    print(f"  coin height h={h}: MTP(h-1)={coin_mtp}, block(h).time={hdr_coin['time']}; MTP(tip)={mtp}, tip.time={ttime}")
    print(f"  MTP(tip)-MTP(h-1)={delta}s  tip.time-block(h).time={ttime - hdr_coin['time']}s  -> largest satisfied k = {k_ok} ({k_ok * 512}s)")
    for k in (k_ok, k_ok + 1):
        seq = (1 << 22) | k
        tx = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": seq}], [{addr: amt(u["amount"] - 0.00001)}], 0)
        naive = "satisfied" if (ttime - hdr_coin["time"]) >= k * 512 else "NOT satisfied"
        print(f"  k={k} ({k * 512}s): by 'tip.time - coin block time' {naive:13s} -> {tma(n, [tx])}")

    print("\n== E: input created by an unconfirmed parent ==")
    u = nxt()
    a2 = n.cli("getnewaddress", "", "bech32", wallet=W)
    a3 = n.cli("getnewaddress", "", "bech32", wallet=W)
    pval = u["amount"] - 0.00001
    parent = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": 0xFFFFFFFD}], [{a2: amt(pval)}], 0)
    pd = n.cli("decoderawtransaction", parent)
    spk = pd["vout"][0]["scriptPubKey"]["hex"]
    child = build(n, [{"txid": pd["txid"], "vout": 0, "sequence": 0xFFFFFFFD}], [{a3: amt(pval - 0.00001)}], 0,
                  prevtxs=[{"txid": pd["txid"], "vout": 0, "scriptPubKey": spk, "amount": amt(pval)}])
    cd = n.cli("decoderawtransaction", child)
    print(f"  gettxout(parent output) at the tip      -> {n.cli('gettxout', pd['txid'], 0)}")
    print(f"  child alone (parent not known to node)  -> {tma(n, [child])}")
    print(f"  package [parent, child]                 -> {tma(n, [parent, child])}")
    n.cli("sendrawtransaction", parent)
    print(f"  child after parent entered the mempool  -> {tma(n, [child])}")
    n.cli("sendrawtransaction", child)
    mine(n, addr, 1)
    H2, _, _ = tip(n)
    gp = n.cli("gettransaction", pd["txid"], wallet=W)
    gc = n.cli("gettransaction", cd["txid"], wallet=W)
    print(f"  after one block (height {H2}): parent blockheight={gp['blockheight']} child blockheight={gc['blockheight']} (same block)")

    print("\n== F: coinbase maturity (100 blocks) ==")
    H, ttime, mtp = tip(n)
    hcb = H - 50
    blk = n.cli("getblock", n.cli("getblockhash", hcb), 2)
    cb = blk["tx"][0]
    txo = n.cli("gettxout", cb["txid"], 0)
    print(f"  coinbase of height {hcb}: gettxout -> confirmations={txo['confirmations']} coinbase={txo['coinbase']} value={txo['value']} (present in the UTXO set)")
    raw = n.cli("createrawtransaction", [{"txid": cb["txid"], "vout": 0}], [{addr: amt(cb["vout"][0]["value"] - 0.00001)}], 0)
    s = n.cli("signrawtransactionwithwallet", raw, wallet=W)
    print(f"  signed complete={s.get('complete')}; spend at candidate height {H + 1} -> {tma(n, [s['hex']])}")

    print("\n== G: zero-fee transaction: relay policy vs block validity ==")
    u = nxt()
    tx = build(n, [{"txid": u["txid"], "vout": u["vout"], "sequence": 0xFFFFFFFD}], [{addr: amt(u["amount"])}], 0)
    txid = n.cli("decoderawtransaction", tx)["txid"]
    print(f"  fee = 0: testmempoolaccept -> {tma(n, [tx])}")
    state["t"] += 600
    n.cli("setmocktime", state["t"])
    gb = n.try_cli("generateblock", addr, [tx])
    print(f"  generateblock with the same raw transaction -> {gb}")
    if isinstance(gb, dict) and "hash" in gb:
        b = n.cli("getblock", gb["hash"], 1)
        print(f"  block height {b['height']} contains txid: {txid in b['tx']}")


def main():
    n = Node("lab1b", rpcport=28771)
    n.start()
    try:
        run(n)
    finally:
        n.stop()


if __name__ == "__main__":
    main()
