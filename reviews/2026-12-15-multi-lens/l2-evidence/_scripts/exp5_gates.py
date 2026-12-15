"""Lens l2, experiment 5: who decides the two recovery gates.

Shows, with the draft's reference module (path in argv[1]), that
  (1) a record with recovery byte 1 decodes and has its own identifier, whatever the
      signature scheme of the keys it covers;
  (2) the reference reduces "the underlying scheme explicitly permits ..." and "lost or
      potentially copied signing device" to two booleans the caller must supply. The
      draft's prose is the only definition of how to set them.

Usage: python3 -I exp5_gates.py <path to epoch.py>
"""
import importlib.util
import sys
from dataclasses import replace


def load(path):
    spec = importlib.util.spec_from_file_location("epoch_ref", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["epoch_ref"] = mod
    spec.loader.exec_module(mod)
    return mod


def attempt(label, fn):
    try:
        print("   %-58s -> %s" % (label, fn()))
    except ValueError as e:
        print("   %-58s -> refused: %s" % (label, e))


def main():
    ep = load(sys.argv[1])
    m1 = ep.Epoch(genesis=bytes(32), policy=bytes(32), epoch=1, start=900_000, period=144,
                  initial=4, rate=1, last=255, max_debit=0, depth=6, recovery=1)
    m0 = replace(m1, recovery=0)
    U = 904_320

    print("1. The recovery byte is part of the registered identity")
    for name, r in (("recovery byte 0", m0), ("recovery byte 1", m1)):
        wire = r.encode()
        assert ep.Epoch.decode(wire) == r
        print("   %s: decodes, identifier %s..." % (name, r.identifier().hex()[:16]))

    print("2. Mode 1 record: the outcome is set by caller-supplied flags")
    attempt("scheme_permits=True,  device_lost=False", lambda: m1.recover(U, exclusive=True, scheme_permits=True, device_lost=False))
    attempt("scheme_permits=False, device_lost=False", lambda: m1.recover(U, exclusive=True, scheme_permits=False, device_lost=False))
    attempt("scheme_permits=True,  device_lost=True", lambda: m1.recover(U, exclusive=True, scheme_permits=True, device_lost=True))
    print("3. Mode 0 record")
    attempt("scheme_permits=True,  device_lost=False", lambda: m0.recover(U, exclusive=True, scheme_permits=True, device_lost=False))
    attempt("scheme_permits=True,  device_lost=True", lambda: m0.recover(U, exclusive=True, scheme_permits=True, device_lost=True))


if __name__ == "__main__":
    main()
