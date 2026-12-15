"""Question 8(c): can the one-time leaf be chosen from the UTXO being spent?

Design note design-bip-epoch-keys-1215. Not part of the target repository.

One address (one key with M leaves). Coins arrive in blocks; the last two
blocks can swap places (a reorganization); the signer signs a spend of a coin,
and may sign a second, different spend of the same coin (a fee bump or a
rebuilt transaction). A restored signer has forgotten what was signed.

Leaf rules
  counter    the signer keeps a counter (control; a restored signer signs statelessly)
  order      leaf = position of the coin among the address's receipts, in chain order
  order+once as `order`, and the signer remembers the coins it signed for and signs each once
  hash       leaf = H(outpoint) mod M
  hash+once  as `hash`, plus the once-per-coin memory

Property: no leaf signs two different messages.
Usage: python3 -I -B utxo_leaf.py [M]
"""
from collections import deque
from hashlib import sha256
import sys
import time

M = int(sys.argv[1]) if len(sys.argv) > 1 else 4
COINS = ("a", "b", "c")


def leaf_hash(coin, m):
    return int.from_bytes(sha256(b"outpoint:" + coin.encode()).digest(), "big") % m


def explore(rule, restore_allowed, reorg_allowed, bump_allowed):
    # state: (chain order of received coins, signer memory, used: frozenset of (leaf, message), restored flag)
    #   memory = (counter, frozenset of coins signed for); message = (coin, version)
    start = ((), (0, frozenset()), frozenset(), False)
    parent = {start: None}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        order, (ctr, signed), used, restored = state

        def push(new, label):
            if new not in parent:
                parent[new] = (state, label)
                queue.append(new)

        for c in COINS:                                   # a coin arrives in a new block
            if c not in order:
                push((order + (c,), (ctr, signed), used, restored), f"coin {c} is received in a new block")
        if reorg_allowed and len(order) >= 2:             # the last two blocks swap
            o2 = order[:-2] + (order[-1], order[-2])
            push((o2, (ctr, signed), used, restored), f"reorganization: receive order becomes {''.join(o2)}")
        if restore_allowed and not restored:
            push((order, (0, frozenset()), used, True), "the signer is restored from its seed (memory gone)")
        for c in order:
            for version in ((1, 2) if bump_allowed else (1,)):
                msg = (c, version)
                if any(m == msg for _, m in used):
                    continue                              # the same message again: same bytes, no new use
                if rule == "counter":
                    if restored:
                        continue                          # no counter: stateless path only
                    leaf, mem = ctr, (ctr + 1, signed)
                    if leaf >= M:
                        continue
                else:
                    if rule.endswith("+once") and c in signed:
                        continue
                    leaf = order.index(c) if rule.startswith("order") else leaf_hash(c, M)
                    if leaf >= M:
                        continue
                    mem = (ctr, signed | {c})
                label = f"sign spend #{version} of coin {c} (receive order {''.join(order)}): leaf {leaf}"
                clash = [m for l, m in used if l == leaf and m != msg]
                if clash:
                    steps = [label + f"   <-- leaf {leaf} already signed spend #{clash[0][1]} of coin {clash[0][0]}"]
                    while parent[state] is not None:
                        state, lab = parent[state]
                        steps.append(lab)
                    return "FAILS", len(parent), list(reversed(steps))
                push((order, mem, used | {(leaf, msg)}, restored), label)
    return "holds", len(parent), None


def main():
    print(f"leaves per key M = {M}; coins {COINS}; hash leaves: {dict((c, leaf_hash(c, M)) for c in COINS)}")
    envs = [("fee bumps", dict(restore_allowed=False, reorg_allowed=False, bump_allowed=True)),
            ("no fee bumps, reorganization", dict(restore_allowed=False, reorg_allowed=True, bump_allowed=False)),
            ("no fee bumps, restore", dict(restore_allowed=True, reorg_allowed=False, bump_allowed=False)),
            ("fee bumps, restore", dict(restore_allowed=True, reorg_allowed=False, bump_allowed=True)),
            ("no fee bumps, nothing else", dict(restore_allowed=False, reorg_allowed=False, bump_allowed=False))]
    for rule in ("counter", "order", "order+once", "hash", "hash+once"):
        for ename, kw in envs:
            verdict, n, steps = explore(rule, **kw)
            print(f"{rule:11s} | {ename:30s} | {verdict} ({n} states)")
            for s in steps or []:
                print("      " + s)

    # grinding: an outsider makes a coin whose outpoint lands on a chosen leaf
    print()
    for bits in (16, 20):
        target = int.from_bytes(sha256(b"victim outpoint").digest(), "big") % (1 << bits)
        t0, n = time.time(), 0
        while True:
            n += 1
            h = int.from_bytes(sha256(b"dust txid candidate %d:0" % n).digest(), "big") % (1 << bits)
            if h == target:
                break
        print(f"grinding an outpoint onto a chosen leaf of a 2^{bits}-leaf tree: {n} tries, {time.time() - t0:.2f} s in Python")
    for bits, n in ((10, 10), (10, 30), (16, 100), (20, 100), (32, 1000)):
        p = 1 - 1.0
        q = 1.0
        for i in range(n):
            q *= 1 - i / (1 << bits)
        print(f"accidental clash, 2^{bits} leaves, {n} coins at one address: probability {1 - q:.3g}")


if __name__ == "__main__":
    main()
