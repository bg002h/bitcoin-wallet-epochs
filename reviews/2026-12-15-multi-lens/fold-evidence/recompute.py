"""Independent recompute of every test vector and of every number in the draft's examples.

usage: python3 -I -B recompute.py <repo> <dir with fetched sources>

Written from the text of bip-XXXX.md. It does not import or read epoch.py. The
descriptor checksum is the code printed in BIP 380, executed from the BIP's own
text (bip380.py). Constants that the draft quotes are compared with the raw
files fetched by fetch_sources.sh (Bitcoin Core v30.0, BIP 32, BIP 54).
Prints one line per group and exits 1 on the first group that fails.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bip380  # noqa: E402

REPO, SRC = sys.argv[1], sys.argv[2]
V = json.load(open(os.path.join(REPO, "bip-XXXX/vectors.json"), encoding="utf-8"))
DRAFT = open(os.path.join(REPO, "bip-XXXX.md"), encoding="utf-8").read()
DISCUSSION = open(os.path.join(REPO, "DISCUSSION.md"), encoding="utf-8").read()
README = open(os.path.join(REPO, "README.md"), encoding="utf-8").read()
LEAN = open(os.path.join(REPO, "bip-XXXX/Epoch.lean"), encoding="utf-8").read()
descsum_check, descsum_create = bip380.load(os.path.join(SRC, "bip-0380.mediawiki"))
MAX_SATS = 2_100_000_000_000_000
U32, U64 = 2 ** 32 - 1, 2 ** 64 - 1
results = []


def group(name, checks, detail=""):
    bad = [label for label, ok in checks if not ok]
    line = "%-44s %s  (%d checks)%s" % (name, "ok" if not bad else "FAIL", len(checks), "  " + detail if detail else "")
    print(line)
    if bad:
        for label in bad[:20]:
            print("    failed:", label)
        sys.exit(1)
    results.append(len(checks))


def tagged(tag, message):
    t = hashlib.sha256(tag.encode("ascii")).digest()
    return hashlib.sha256(t + t + message).digest()


def frame(x):
    return len(x).to_bytes(2, "big") + x


def policy(receive, change):
    return tagged("WalletEpoch/Descriptors", frame(receive.encode("ascii")) + frame(change.encode("ascii")))


# The record layout, from the table in the draft (half-open byte ranges).
LAYOUT = [("magic", 0, 4), ("genesis", 4, 36), ("policy", 36, 68), ("epoch", 68, 72), ("start", 72, 76),
          ("period", 76, 80), ("initial", 80, 84), ("rate", 84, 88), ("last", 88, 96), ("max_debit", 96, 104),
          ("depth", 104, 106), ("recovery", 106, 107), ("reserved", 107, 108), ("check", 108, 112)]
NUMERIC = ["epoch", "start", "period", "initial", "rate", "last", "max_debit", "depth", "recovery", "reserved"]


def split(wire):
    out = {name: wire[a:b] for name, a, b in LAYOUT}
    for name in NUMERIC:
        out[name] = int.from_bytes(out[name], "big")
    return out


def build(genesis, pol, f):
    body = (bytes.fromhex("57534501") + genesis + pol + f["epoch"].to_bytes(4, "big") + f["start"].to_bytes(4, "big")
            + f["period"].to_bytes(4, "big") + f["initial"].to_bytes(4, "big") + f["rate"].to_bytes(4, "big")
            + f["last"].to_bytes(8, "big") + f["max_debit"].to_bytes(8, "big") + f["depth"].to_bytes(2, "big")
            + f["recovery"].to_bytes(1, "big") + b"\x00")
    assert len(body) == 108
    ident = tagged("WalletEpoch/Record", body)
    return body + ident[:4], ident


def violations(wire):
    """Every decoder rule of the draft that the wire violates."""
    if len(wire) != 112:
        return ["length"]
    r = split(wire)
    out = []
    if r["magic"][:3] != b"WSE":
        out.append("magic")
    if r["magic"][3] != 1:
        out.append("version")
    if r["reserved"] != 0:
        out.append("reserved")
    if r["recovery"] not in (0, 1):
        out.append("recovery")
    if r["check"] != tagged("WalletEpoch/Record", wire[:108])[:4]:
        out.append("check")
    if r["period"] == 0:
        out.append("period")
    if r["depth"] == 0:
        out.append("depth")
    if r["max_debit"] > MAX_SATS:
        out.append("max_debit")
    n = r["last"] + 1
    if not 1 <= r["initial"] <= n:
        out.append("initial")
    if not 1 <= r["rate"] <= n:
        out.append("rate")
    return out


def ceiling(f, height):
    assert 0 <= height <= U32
    if height < f["start"]:
        return 0
    periods = (height - f["start"]) // f["period"]
    return min(f["last"] + 1, f["initial"] + f["rate"] * periods)


def number(text):
    return int(text.replace(",", ""))


# ---- 1. shape of the file
group("vectors.json: keys and counts", [
    ("keys", list(V) == ["note", "valid", "ceilings", "invalid", "descriptor_pairs"]),
    ("7 valid", len(V["valid"]) == 7), ("25 ceilings", len(V["ceilings"]) == 25),
    ("18 invalid", len(V["invalid"]) == 18), ("15 pairs", len(V["descriptor_pairs"]) == 15)],
      "valid %d, ceilings %d, invalid %d, descriptor pairs %d" % (
          len(V["valid"]), len(V["ceilings"]), len(V["invalid"]), len(V["descriptor_pairs"])))

# ---- 2. valid records rebuilt from their fields
core_params = open(os.path.join(SRC, "core-chainparams.cpp"), encoding="utf-8").read()
checks, fields = [], []
for i, v in enumerate(V["valid"]):
    f = {k: int(x) for k, x in v["fields"].items()}
    fields.append(f)
    pol = policy(v["receive"], v["change"])
    wire, ident = build(bytes.fromhex(v["genesis"]), pol, f)
    checks += [("valid %d policy" % i, pol.hex() == v["policy"]), ("valid %d id" % i, ident.hex() == v["id"]),
               ("valid %d wire" % i, wire.hex() == v["wire"]), ("valid %d length" % i, len(wire) == 112),
               ("valid %d passes every decoder rule" % i, violations(bytes.fromhex(v["wire"])) == []),
               ("valid %d receive checksum" % i, descsum_check(v["receive"])),
               ("valid %d change checksum" % i, descsum_check(v["change"])),
               ("valid %d no annotation" % i, "?" not in v["receive"] + v["change"]),
               ("valid %d regtest genesis" % i, ('uint256{"%s"}' % v["genesis"]) in core_params
                and v["genesis"].startswith("0f9188f1")),
               ("valid %d lowercase hex" % i, v["wire"] == v["wire"].lower() and len(v["wire"]) == 224)]
group("valid records rebuilt from fields", checks)

# ---- 3. invalid wires: exactly the named rule, 112 bytes, one field changed
first = split(bytes.fromhex(V["valid"][0]["wire"]))
checks, lengths = [], []
for i, v in enumerate(V["invalid"]):
    wire = bytes.fromhex(v["wire"])
    found = violations(wire)
    lengths.append(len(wire))
    checks.append(("invalid %d (%s): violates exactly %r, found %r" % (i, v["reason"], v["rule"], found),
                   found == [v["rule"]]))
    if v["rule"] == "length":
        checks.append(("invalid %d is not 112 bytes" % i, len(wire) != 112))
        continue
    r = split(wire)
    body_diff = [name for name, _, _ in LAYOUT if name != "check" and r[name] != first[name]]
    recomputed = r["check"] == tagged("WalletEpoch/Record", wire[:108])[:4]
    checks.append(("invalid %d is 112 bytes" % i, len(wire) == 112))
    checks.append(("invalid %d differs from the first valid record in one field: %r" % (i, body_diff),
                   len(body_diff) == 1 if v["rule"] != "check" else len(body_diff) <= 1))
    checks.append(("invalid %d check bytes %s" % (i, "recomputed" if v["rule"] != "check" else "wrong"),
                   recomputed == (v["rule"] != "check")))
rules = sorted({v["rule"] for v in V["invalid"]})
checks.append(("every decoder rule has a vector", rules == sorted(
    ["length", "magic", "version", "reserved", "recovery", "check", "period", "depth", "max_debit", "initial", "rate"])))
group("invalid wires: one named rule each", checks, "lengths %s" % sorted(set(lengths)))

# ---- 4. ceilings
checks = []
for case, height, result in V["ceilings"]:
    checks.append(("ceiling record %d height %d" % (case, height), ceiling(fields[case], height) == int(result)))
checks.append(("largest ceiling of any record is 2^64 - 2^32",
               (2 ** 32 - 1) + (2 ** 32 - 1) ** 2 == 2 ** 64 - 2 ** 32 == 18446744069414584320))
group("ceilings", checks)

# ---- 5. descriptor pairs: the byte rules, written out here
bip32 = open(os.path.join(SRC, "bip-0032.mediawiki"), encoding="utf-8").read()
TV1 = ("xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi")
checks, seen = [("BIP 32 test vector 1 master key is in the BIP text", TV1 in bip32)], []
for i, v in enumerate(V["descriptor_pairs"]):
    receive = v.get("receive")
    if receive is None:
        text, count = v["receive_repeat"]
        receive = v.get("receive_prefix", "") + text * count + v.get("receive_suffix", "")
    change = v["change"]
    broken = set()
    if receive == change:
        broken.add("receive and change differ")
    for s in (receive, change):
        try:
            b = s.encode("ascii")
        except UnicodeEncodeError:
            b = s.encode("utf-8")
            broken.add("bytes 0x21..0x7e")
        if not 1 <= len(b) <= 65535:
            broken.add("length 1..65535")
        if any(c < 0x21 or c > 0x7e for c in b):
            broken.add("bytes 0x21..0x7e")
        if not descsum_check(s):
            broken.add("valid checksum")
        if "?" in s:
            broken.add("no annotations")
    decision = "reject" if broken else "accept"
    seen.append((v["rule"], sorted(broken)))
    checks.append(("pair %d (%s): codec %s, computed %s %r" % (i, v["comment"], v["codec"], decision, sorted(broken)),
                   decision == v["codec"]))
    if v["codec"] == "reject":
        checks.append(("pair %d names a rule it violates" % i, v["rule"] in broken))
        # A string with a byte outside the BIP 380 character set, and an empty
        # string, cannot carry a valid checksum. Every other pair breaks one rule.
        unavoidable = v["rule"] in ("bytes 0x21..0x7e", "length 1..65535") and len(receive) < 9 or any(
            ord(c) > 0x7e or ord(c) < 0x20 for c in receive)
        allowed = {v["rule"], "valid checksum"} if unavoidable or v["comment"] == "space in receive" else {v["rule"]}
        checks.append(("pair %d violates only %r: %r" % (i, sorted(allowed), sorted(broken)), broken <= allowed))
    else:
        if "policy" in v:
            checks.append(("pair %d policy" % i, policy(receive, change).hex() == v["policy"]))
        checks.append(("pair %d rule is not a byte rule" % i,
                       v["rule"] in ("none", "no private keys", "valid descriptor")))
    if "xprv" in receive:
        checks.append(("pair %d private key is BIP 32 test vector 1" % i, receive == descsum_create("wpkh(" + TV1 + "/0/*)")))
    if "receive_repeat" in v:
        checks.append(("pair %d length as its comment says" % i, str(len(receive)) in v["comment"]))
checks.append(("no other xprv or tprv in the vectors", json.dumps(V).count("xprv") == 1 and "tprv" not in json.dumps(V)))
group("descriptor pairs: byte rules", checks)

# ---- 6. the worked example and every other number in the three documents
f0 = fields[0]
checks = [("first record is the schedule of the worked example",
           (f0["start"], f0["period"], f0["initial"], f0["rate"], f0["last"]) == (900000, 144, 4, 1, 65535)),
          ("first record: epoch 7, debit limit 250,000, depth 6, mode 1",
           (f0["epoch"], f0["max_debit"], f0["depth"], f0["recovery"]) == (7, 250000, 6, 1))]
rows = re.findall(r"^\| ([0-9,]+) \| ([0-9]+) \| (.*) \|$", DRAFT, flags=re.M)
checks.append(("worked example table has 7 rows", len(rows) == 7))
for height, value, _ in rows:
    checks.append(("table: C(%s) = %s" % (height, value), ceiling(f0, number(height)) == int(value)))
sentence = {
    "A savings pool whose outputs all use one stateful key starts at height 900,000 with four credits for that key,"
    " adds one every 144 blocks and permits 65,536 indices.": f0["last"] + 1 == 65536,
    "U = 904,320 would also restart at 34": ceiling(f0, 904320) == 34,
    "Using the lower tip 904,319 instead would set the cursor to 33": ceiling(f0, 904319) == 33,
    "changing the period to 1,440 would give a cut of 7": ceiling(dict(f0, period=1440), 904320) == 7,
    "With 500,000 satoshis of inputs, 250,000 of verified change, a payment of 249,000 and a fee of 1,000,"
    " debit is 250,000.": 500000 - 250000 == 250000 == 249000 + 1000,
    "A cap of 250,000 permits that payment.": not (250000 > f0["max_debit"]),
    "Increasing the fee by one satoshi at the expense of change exceeds the cap.":
        500000 - 249999 == 250001 > f0["max_debit"],
    "At cursor 31, reserve 31 and 32 for two inputs. Persist 33.": 31 + 2 == 33 <= ceiling(f0, 904320),
    "Only 33 remains available now.": ceiling(f0, 904320) - 33 == 1,
    "A new signing attempt consumes 33. Persist 34.": 33 + 1 == 34 == ceiling(f0, 904320),
    "Index 34 becomes eligible.": ceiling(f0, 904464) == 35 and ceiling(f0, 904463) == 34,
    "Indices 0 through 3 are eligible.": ceiling(f0, 900000) == 4,
    "A 256-slot key has 257 cursor positions including exhaustion, which fit in nine bits.": 2 ** 8 < 257 <= 2 ** 9,
    "224 lowercase hexadecimal characters": 2 * 112 == 224,
    "is at most 2^64 - 2^32": U32 + U32 * U32 == 2 ** 64 - 2 ** 32,
    "Tip heights are integers from 0 through 4,294,967,295": U32 == 4294967295,
    "raise U to the last height of the admitted credit interval, or to 4,294,967,295": U32 == 4294967295,
    "a debit limit above 2,100,000,000,000,000 satoshis": MAX_SATS == 21000000 * 100000000,
    "is at most 65,535 bytes": 65535 == 2 ** 16 - 1,
    "`5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba`": V["valid"][0]["id"]
    == "5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba",
    "Its check bytes `5b9e5ddb`": V["valid"][0]["wire"][-8:] == "5b9e5ddb",
}
for text, ok in sentence.items():
    checks.append(("draft has the sentence: " + text[:60], text in DRAFT))
    checks.append(("recomputed: " + text[:60], ok))
group("worked example and numbers in the draft", checks)

# the record table: 14 rows, contiguous half-open ranges from 0 to 112
table = re.findall(r"^\| (\d+):(\d+) \| (\w+) \|", DRAFT, flags=re.M)
checks = [("14 rows", len(table) == 14), ("names and ranges as used above",
                                         [(n, int(a), int(b)) for a, b, n in table] == LAYOUT)]
checks.append(("ranges are contiguous from 0 to 112",
               all(int(table[i][1]) == int(table[i + 1][0]) for i in range(13))
               and table[0][0] == "0" and table[-1][1] == "112"))
group("record table", checks)

# constants quoted from other documents
core_script = open(os.path.join(SRC, "core-script.h"), encoding="utf-8").read()
core_amount = open(os.path.join(SRC, "core-amount.h"), encoding="utf-8").read()
core_consensus = open(os.path.join(SRC, "core-consensus.h"), encoding="utf-8").read()
core_chain = open(os.path.join(SRC, "core-chain.h"), encoding="utf-8").read()
core_txv = open(os.path.join(SRC, "core-tx_verify.cpp"), encoding="utf-8").read()
bip54 = open(os.path.join(SRC, "bip-0054.md"), encoding="utf-8").read()
bip68 = open(os.path.join(SRC, "bip-0068.mediawiki"), encoding="utf-8").read()
mainnet = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
checks = [
    ("mainnet genesis in the draft equals chainparams.cpp", mainnet in DRAFT and ('uint256{"%s"}' % mainnet) in core_params),
    ("nLockTime threshold 500,000,000", "LOCKTIME_THRESHOLD = 500000000;" in core_script and "500,000,000" in DRAFT),
    ("coinbase maturity 100", "COINBASE_MATURITY = 100;" in core_consensus and "H + 1 - h >= 100" in DRAFT),
    ("coinbase rule compares the spend height", "nSpendHeight - coin.nHeight < COINBASE_MATURITY" in core_txv),
    ("median of eleven", "nMedianTimeSpan = 11;" in core_chain and "eleven blocks ending at H" in DRAFT),
    ("BIP 68 bit 31, bit 22, low 16 bits, 512 seconds",
     all(x in bip68 for x in ["(1 << 31)", "(1 << 22)", "0x0000ffff", "SEQUENCE_LOCKTIME_GRANULARITY = 9"])
     and 2 ** 9 == 512 and "512 * n" in DRAFT),
    ("absolute lock comparisons", "(int64_t)tx.nLockTime < ((int64_t)tx.nLockTime < LOCKTIME_THRESHOLD ?"
     " (int64_t)nBlockHeight : nBlockTime)" in core_txv),
    ("relative lock comparisons", "if (lockPair.first >= block.nHeight || lockPair.second >= nBlockTime)" in core_txv
     and "nCoinHeight + (int)(txin.nSequence & CTxIn::SEQUENCE_LOCKTIME_MASK) - 1" in core_txv),
    ("max money", "MAX_MONEY = 21000000 * COIN;" in core_amount and "COIN = 100000000;" in core_amount),
    ("future-time limit is two hours", "MAX_FUTURE_BLOCK_TIME = 2 * 60 * 60;" in core_chain),
    ("BIP 54: 7200 seconds, first and last block of a period",
     "minus 7200" in bip54 and "`N % 2016` is equal to 2015" in bip54 and "7,200 seconds" in DRAFT),
]
group("constants quoted from other documents", checks)

# line ranges the draft links to, and the rules it quotes from the SHRINCS draft
validation = open(os.path.join(SRC, "core-validation.cpp"), encoding="utf-8").read().split("\n")
shrincs = open(os.path.join(SRC, "shrincs-bip-0363.md"), encoding="utf-8").read()
finality = "\n".join(validation[147:168])       # lines 148 to 168
timestamps = "\n".join(validation[4190:4210])   # lines 4191 to 4210
main_params = core_params[core_params.index("class CMainParams"):core_params.index("class CTestNetParams")]
checks = [
    ("validation.cpp 148-168 is CheckFinalTxAtTip with the height and median time",
     validation[147].startswith("bool CheckFinalTxAtTip") and "active_chain_tip.nHeight + 1" in finality
     and "GetMedianTimePast()" in finality and "#L148-L168" in DRAFT),
    ("validation.cpp 4191-4210 holds the median rule and the future-time rule",
     "time-too-old" in timestamps and "time-too-new" in timestamps and "#L4191-L4210" in DRAFT),
    ("the timewarp rule in that range applies only where enforce_BIP94 is set",
     "if (consensusParams.enforce_BIP94)" in timestamps and "consensus.enforce_BIP94 = false;" in main_params),
    ("tx_verify.cpp 17-110 runs from IsFinalTx to the end of SequenceLocks",
     core_txv.split("\n")[16].startswith("bool IsFinalTx") and core_txv.split("\n")[109] == "}"
     and core_txv.split("\n")[106].startswith("bool SequenceLocks(") and "#L17-L110" in DRAFT),
    ("SHRINCS: counters are not restored", "State counters must not be backed up and restored by any mechanism."
     in shrincs),
    ("SHRINCS: stateless path when state is unavailable",
     "MUST refuse to sign with the stateful path, and utilize only the stateless signing path" in shrincs),
    ("SHRINCS: the linked heading exists", "#### On Managing State" in shrincs and "#on-managing-state" in DRAFT),
]
group("cited line ranges and quoted rules", checks)

# what the draft takes from forum posts, against the raw text of each post
def post(topic, number):
    text = open(os.path.join(SRC, "delving-%d-%d.txt" % (topic, number)), encoding="utf-8").read()
    return " ".join(text.split())


T3666 = "https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666"
T2158 = "https://delvingbitcoin.org/t/shrincs-324-byte-stateful-post-quantum-signatures-with-static-backups/2158"
checks = [
    ("3666 post 15: the giver deletes its state, then confirms; the receiver waits for that",
     "has to delete its state, and then send a final ACK" in post(3666, 15)
     and "can't start using the stateful path until it receives that message" in post(3666, 15)
     and T3666 + "/15)" in DRAFT),
    ("3666 post 16: a durable record of having given up signing authority",
     "wrote a durable record that it had given up signing authority" in post(3666, 16)),
    ("3666 post 6: identifiers are generated by the signer, never taken from a third party",
     "Wallet IDs must be generated by the signer." in post(3666, 6)
     and "could be engineered to force state reuse" in post(3666, 6) and T3666 + "/6)" in DRAFT),
    ("3666 post 7: a random source that repeats after a factory reset",
     "gives me the same subaccount identifier twice" in post(3666, 7)
     and "counters starting from zero again" in post(3666, 7) and T3666 + "/7)" in DRAFT),
    ("3666 post 3: a deeper reorganization removed the only announcement",
     "a deeper reorg that removed the only announcement still broke discovery" in post(3666, 3)),
    ("2158 post 21: one static seed and a public per-device identifier",
     "a single static seed once, plus a public per-device identifier" in post(2158, 21)
     and T2158 + "/21)" in DRAFT),
    ("2158 post 22: only keys the signer generated are known to be unused",
     "The only way to do that is to generate the keys yourself." in post(2158, 22)
     and T2158 + "/22)" in DRAFT),
]
group("forum posts the draft cites", checks)

# DISCUSSION.md, README.md and Epoch.lean
checks = [
    ("DISCUSSION: 30 intervals give 34 indices, 0 through 33",
     "By the end of 30 intervals, it has permission to consume at most 34 indices, numbered 0 through 33" in DISCUSSION
     and ceiling(f0, f0["start"] + 30 * 144) == 34),
    ("DISCUSSION: skip to 34", "it could skip to 34" in DISCUSSION and ceiling(f0, 904320) == 34),
    ("DISCUSSION: seven slots under a different schedule",
     "could give just seven slots at that height" in DISCUSSION and ceiling(dict(f0, period=1440), 904320) == 7),
    ("DISCUSSION: 256 slots, four at the start, capacity after 252 intervals",
     "With 256 slots and four available at the start, the recovery ceiling reaches capacity after 252 intervals"
     in DISCUSSION and 4 + 252 == 256 and 4 + 251 < 256),
    ("DISCUSSION: index 33", "using one-time index 33" in DISCUSSION),
    ("README: 112-byte record", "A 112-byte record" in README),
    ("Lean: demo schedule", "def demo : Schedule := ⟨900000, 144, 4, 1, 65535, by decide⟩" in LEAN),
    ("Lean: bound demo 904320 = 34, 904463 = 34, 904464 = 35",
     "bound demo 904320 = 34 ∧ bound demo 904463 = 34 ∧" in LEAN and "bound demo 904464 = 35" in LEAN
     and (ceiling(f0, 904320), ceiling(f0, 904463), ceiling(f0, 904464)) == (34, 34, 35)),
    ("Lean: period 1440 gives 7", "bound (schedules 1) 904320 = 7" in LEAN and "period := 1440" in LEAN),
]
group("DISCUSSION.md, README.md, Epoch.lean", checks)

# code blocks: no line longer than 60 characters
checks, widest = [], 0
for name, text in (("bip-XXXX.md", DRAFT), ("README.md", README), ("DISCUSSION.md", DISCUSSION)):
    inside = False
    for n, line in enumerate(text.split("\n"), 1):
        if line.startswith("```"):
            inside = not inside
            continue
        if inside:
            widest = max(widest, len(line))
            checks.append(("%s:%d code line of %d characters" % (name, n, len(line)), len(line) <= 60))
    checks.append((name + " code fences are balanced", not inside))
group("code blocks at most 60 characters wide", checks, "widest line %d" % widest)

print("recompute: all %d checks in %d groups passed" % (sum(results), len(results)))
