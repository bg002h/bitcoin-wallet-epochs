"""Refutation pass: check that the alternative option of each design fork can be applied as the report
describes it. Each anchor must occur exactly once in the patched draft (or in the pinned draft where
the alternative replaces pinned text).

usage: fork_alternatives_check.py <pinned bip-XXXX.md> <patched bip-XXXX.md>
"""
import sys

pinned = open(sys.argv[1], encoding="utf-8").read()
patched = open(sys.argv[2], encoding="utf-8").read()


def swap(text, old, new, name):
    assert text.count(old) == 1, (name, text.count(old))
    return text.replace(old, new)


def sentence_starting(text, start, name):
    i = text.index(start)
    assert text.count(start) == 1, (name, text.count(start))
    j = text.index(". ", i) + 1
    return text[i:j]


t = patched
# F1 option B
old = sentence_starting(t, "A signer MUST refuse to register a record whose recovery byte is 1", "F1")
t = swap(t, old, "A signer MAY register a record whose recovery byte is 1 for any key type. It MUST refuse the recovery procedure "
         "below for a key unless the descriptor specification of that key's type carries that statement.", "F1")
t = swap(t, "A record with recovery byte 1 therefore cannot be registered for a SHRINCS key.",
         "A signer therefore refuses the mode 1 procedure for a SHRINCS key.", "F1 line 214")
# F2 option P2 (against the pinned sentence, and the first sentence of R15)
assert pinned.count("An epoch number is local to its pool. Changing it gives no authority over previous outputs.") == 1
t = swap(t, sentence_starting(t, "A **pool** is a named set of registrations", "F2")[:0] or
         t[t.index("A **pool** is a named set of registrations"):t.index("Changing the epoch number gives no authority over previous outputs.")
           + len("Changing the epoch number gives no authority over previous outputs.")],
         "The epoch number is a label chosen by the owner. This document attaches no ordering to it. Changing it gives no "
         "authority over previous outputs.", "F2 line 35")
t = swap(t, "A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration.",
         "A successor is a separately authorized registration.", "F2 line 82")
# F3 option A: the third sentence of R20
old = sentence_starting(t, "While stateful use of a key is neither disabled nor retired, a signer MUST NOT sign", "F3")
t = swap(t, old, "A signer MAY sign with that key through such a path at any time. This record places no limit on the number of "
         "such signatures.", "F3")
# F6 option R2
a = sentence_starting(t, "In version 1 every input MUST spend", "F6a")
b = sentence_starting(t, "An output of an unconfirmed transaction", "F6b")
assert t.count(a + " " + b) == 1
t = swap(t, a + " " + b, "Every input MUST spend an output that is unspent at the accepted tip and either confirmed there or created "
         "by a transaction that the signer holds in full, has verified, and that is itself next-block eligible under this rule.", "F6")
# F7 alternative: delete the two list items of R08
i = t.index("* If neither descriptor is ranged,")
j = t.index("\n", t.index("* If either descriptor is ranged,"))
t = t[:i].rstrip("\n") + "\n" + t[j:]
# F8 alternative (a): do not apply R08b
t = swap(t, " When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator.",
         "", "F8")
# F4 option 2 is written against the pinned table row
row = [l for l in pinned.split("\n") if l.startswith("| Lost or potentially copied signing device |")]
assert len(row) == 1
print("anchors of the alternatives of F1, F2, F3, F4, F6, F7 and F8: all found exactly once")
print("draft with every alternative applied: %d lines; 'pool' as a defined term: %s; 'unconfirmed' sentences: %d" % (
    len(t.split("\n")), "A **pool**" in t, t.count("unconfirmed")))
