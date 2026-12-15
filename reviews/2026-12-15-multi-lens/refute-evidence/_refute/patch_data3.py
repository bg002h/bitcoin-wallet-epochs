"""Refutation pass: fourth-pass edits. R04 (line 35) is split so that the nit l2-12 does not depend on
fork F2; the Scope sentence of l2-8 is added."""
import pathlib

here = pathlib.Path(__file__).parent
p = here / "draft_fix_data.py"
s = p.read_text()
start = s.index('add("R04", "F", "S13 fork F2 (l6-4); l2-12", "line", 35,')
end = s.index('add("R05", "M", "l6-1, l6-8", "line", 39,')
new = '''add("R04a", "N", "l2-12", "sub", 35,
    "An **epoch** is one registered receive/change policy and its signing rules.",
    "An **epoch** is one registered receive/change policy and its signing rules. It is a policy generation, not a span of time.")
add("R04", "F", "S13 fork F2 (l6-4)", "sub", 35,
    "An epoch number is local to its pool. Changing it gives no authority over previous outputs.",
    "A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record. The signer MUST show that name with the record at enrollment and MUST store it with the registration. Two registrations are in the same pool exactly when their stored names are byte-identical. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.")
'''
assert "byte-identical" in s[start:end]
s = s[:start] + new + s[end:]
p.write_text(s)

q = here / "draft_fix_data2.py"
t = q.read_text()
old = 'add("R07b", "M", "l6-7", "after", 39,'
assert t.count(old) == 1
t = t.replace(old, '''add("R07c", "M", "l2-8", "after", 37,
    "This document covers key types in which each signature uses one index of a one-time space and a repeated index is fatal. It defines no accounting for few-time or budgeted components, whose state is a count of signatures and which may be designed for use from several devices.")
''' + old)
q.write_text(t)
print("ok")
