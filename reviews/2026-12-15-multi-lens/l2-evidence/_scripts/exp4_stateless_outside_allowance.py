"""Lens l2, experiment 4: the allowance and a scheme with a stateless path.

A SHRINCS key can always sign through its stateless component. The draft's ceiling
counts one-time indices only. This script takes a key whose cursor has reached the
ceiling (the draft's reference `reserve` refuses another slot) and signs three more
messages with the same key through the stateless path of the SHRINCS reference
implementation. All three verify under the same public key.

Test seed only. Usage:
  python3 -I exp4_stateless_outside_allowance.py <epoch.py> <shrincs.py>
"""
import importlib.util
import sys
import time


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    ep = load("epoch_ref", sys.argv[1])
    ref = load("shrincs_ref", sys.argv[2])

    rec = ep.Epoch(genesis=bytes(32), policy=bytes(32), epoch=1, start=900_000, period=144,
                   initial=4, rate=1, last=255, max_debit=0, depth=6, recovery=0)
    H = 900_000
    sk, pk = ref.shrincs_keygen(bytes(range(48)), bytes([ref.FXMSS_SHAPE_UNBALANCED, 255]))
    ctx = b"l2-review"

    cursor = 0
    stateful = 0
    for i in range(rec.ceiling(H)):
        first, cursor = rec.reserve(H, cursor)          # commit the successor, then sign
        sig = ref.shrincs_sign(b"payment %d" % i, ctx, sk, first, None)
        assert ref.shrincs_verify(b"payment %d" % i, sig, ctx, pk)
        stateful += 1
    print("tip %d: ceiling %d, stateful signatures made %d, cursor %d" % (H, rec.ceiling(H), stateful, cursor))
    try:
        rec.reserve(H, cursor)
        print("another slot was admitted")
    except ValueError as e:
        print("draft reference refuses another slot at this height: %s" % e)

    extra = 0
    t = time.time()
    for i in range(3):
        msg = b"payment beyond the allowance %d" % i
        sig = ref.shrincs_sign(msg, ctx, sk, None, None)   # state_ctr None selects the stateless path
        assert len(sig) == ref.SHRINCS_SL_SIGNATURE_SIZE and ref.shrincs_verify(msg, sig, ctx, pk)
        extra += 1
    print("same key, same height: %d further valid signatures through the stateless path "
          "(%d bytes each, %.0fs); slots consumed: 0; cursor still %d" % (
              extra, ref.SHRINCS_SL_SIGNATURE_SIZE, time.time() - t, cursor))


if __name__ == "__main__":
    main()
