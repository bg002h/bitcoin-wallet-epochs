"""Lens l2, experiment 1: what a skipped index costs in SHRINCS.

Loads the SHRINCS reference implementation (path in argv[1]; the normative
`shrincs.py` of the pinned commit) and measures real stateful signature sizes
at chosen state counters. Counters are deliberately non-consecutive: the point
is to see (a) that the verifier accepts any unused leaf, so skipping costs no
validity, and (b) what skipping costs in bytes for each tree shape.

Test seed only (a fixed byte pattern). No real key material.
Usage: python3 -I exp1_shrincs_sizes.py <path to shrincs.py>
"""
import importlib.util
import sys
import time


def load(path):
    spec = importlib.util.spec_from_file_location("shrincs_ref", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def formula_uxmss(q, depth):
    """Size predicted from the specification text for UXMSS counter q (0-based)."""
    leaf_depth = depth if q == depth else q + 1
    index_bytes = -(-min(leaf_depth, INDEX_BITS) // 8)
    return 1 + 16 + index_bytes + 2 + WOTS_C + 16 * leaf_depth


def formula_bxmss(depth):
    index_bytes = -(-min(depth, INDEX_BITS) // 8)
    return 1 + 16 + index_bytes + 2 + WOTS_C + 16 * depth


def main():
    global INDEX_BITS, WOTS_C
    ref = load(sys.argv[1])
    INDEX_BITS = ref.FXMSS_INDEX_BITS
    WOTS_C = ref.WOTS_C_CHAINS_SIZE
    print("reference constants: FXMSS_HEIGHT=%d FXMSS_INDEX_BITS=%d BXMSS_MAX_DEPTH=%d "
          "SF_MIN=%d SF_MAX=%d SL=%d" % (
              ref.FXMSS_HEIGHT, ref.FXMSS_INDEX_BITS, ref.BXMSS_MAX_DEPTH,
              ref.SHRINCS_SF_SIGNATURE_SIZE_MIN, ref.SHRINCS_SF_SIGNATURE_SIZE_MAX,
              ref.SHRINCS_SL_SIGNATURE_SIZE))

    seed = bytes(range(48))          # test pattern, not a secret
    ctx = b"l2-review"
    msg = b"wallet epochs review, lens l2"

    # --- unbalanced tree, the shape the SHRINCS text recommends for personal wallets
    depth = 255
    t = time.time()
    sk, pk = ref.shrincs_keygen(seed, bytes([ref.FXMSS_SHAPE_UNBALANCED, depth]))
    print("UXMSS depth %d keygen %.1fs, budget %d stateful signatures" % (depth, time.time() - t, depth + 1))
    print("%-28s %8s %8s %8s" % ("state counter", "bytes", "formula", "verify"))
    sizes = {}
    for q in (0, 1, 2, 3, 33, 34, 133, 254, 255):
        sig = ref.shrincs_sign(msg + b"/%d" % q, ctx, sk, q, None)
        ok = ref.shrincs_verify(msg + b"/%d" % q, sig, ctx, pk)
        sizes[q] = len(sig)
        f = formula_uxmss(q, depth)
        assert ok and len(sig) == f, (q, len(sig), f, ok)
        print("%-28s %8d %8d %8s" % ("UXMSS q=%d" % q, len(sig), f, ok))
    # out of range counter selects no leaf: the reference falls back to stateless
    t = time.time()
    sig = ref.shrincs_sign(msg + b"/256", ctx, sk, 256, None)
    ok = ref.shrincs_verify(msg + b"/256", sig, ctx, pk)
    assert ok and len(sig) == ref.SHRINCS_SL_SIGNATURE_SIZE
    print("%-28s %8d %8s %8s   (%.1fs, stateless path)" % ("UXMSS q=256 (exhausted)", len(sig), "-", ok, time.time() - t))

    # determinism: the same (message, counter) reproduces the same bytes
    a = ref.shrincs_sign(msg, ctx, sk, 7, None)
    b = ref.shrincs_sign(msg, ctx, sk, 7, bytes(16))
    print("same message, same counter, signed twice -> identical bytes:", a == b)

    # --- balanced tree: constant size, so a skip costs capacity only
    bdepth = 8
    t = time.time()
    bsk, bpk = ref.shrincs_keygen(seed, bytes([ref.FXMSS_SHAPE_BALANCED, bdepth]))
    print("BXMSS depth %d keygen %.1fs" % (bdepth, time.time() - t))
    for q in (0, 34, 255):
        sig = ref.shrincs_sign(msg + b"/b%d" % q, ctx, bsk, q, None)
        ok = ref.shrincs_verify(msg + b"/b%d" % q, sig, ctx, bpk)
        f = formula_bxmss(bdepth)
        assert ok and len(sig) == f, (q, len(sig), f, ok)
        print("%-28s %8d %8d %8s" % ("BXMSS-8 q=%d" % q, len(sig), f, ok))

    print()
    print("formula check passed for every sampled counter; derived sizes (bytes):")
    for d in (8, 10, 16, 20):
        print("  BXMSS depth %2d (2^%d signatures): %d" % (d, d, formula_bxmss(d)))
    print("  UXMSS-255 first signature: %d, growth to q=33: +%d, to q=34: +%d" % (
        sizes[0], sizes[33] - sizes[0], sizes[34] - sizes[0]))
    print("  cost of jumping from q=3 to q=34 (DISCUSSION.md: three used, skip to 34): +%d bytes "
          "on the next and every later signature of that key" % (sizes[34] - sizes[3]))


if __name__ == "__main__":
    main()
