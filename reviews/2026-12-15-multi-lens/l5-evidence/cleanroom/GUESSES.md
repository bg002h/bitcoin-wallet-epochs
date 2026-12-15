# l5 clean-room guess log

Written from `bip-XXXX.md` at 5af0ff3 only (plus the BIP 380 text it requires), BEFORE opening
`vectors.json`, `epoch.py` or `test_epoch.py`. Each entry: the prose, why it forces a guess, and
the choice frozen into `wse.py`.

| id | prose (bip-XXXX.md line) | why it is a guess | frozen choice in wse.py |
|---|---|---|---|
| G1 | L43 "An export consists of the record and the exact public receive and change descriptors, in that order. The three items may travel separately." | No container, separator or framing is defined for "an export"; "in that order" has no wire meaning if the items travel separately. | No container. API takes (record, receive, change) as three separate byte strings. |
| G2 | L43 "Each descriptor MUST be a supported BIP 380 output descriptor including its valid eight-character checksum." vs L218 "binding of already validated descriptors" | Is the BIP 380 checksum a codec-level rejection rule (policy commitment refuses a descriptor without or with a wrong `#checksum`) or a caller duty? | `policy_commitment()` verifies the BIP 380 checksum by default (`require_checksum=True`), switchable off. |
| G3 | L43 "Each string is 1 through 65,535 bytes." | A string with a valid checksum is at least 10 bytes (1 + `#` + 8), so the lower bound 1 is unreachable if G2 is a codec rule; reachable if it is not. | Length rule checked first (1..65535); then checksum rule if enabled. |
| G4 | L43 "with no annotations or private keys" | "annotations" is not defined in the draft; detecting a private key needs a descriptor/key parser (xprv, tprv, WIF). Neither is byte-testable from the prose. | Not checked at codec level. |
| G5 | L43 "supported BIP 380 output descriptor" | Which script expressions are "supported" is implementation-defined. | Not checked. |
| G6 | L43 "Receive and change MUST differ." | Bytewise or semantic difference? L45 says equivalent scripts can have different identifiers, so bytewise is the only codec-testable reading. | Bytewise comparison of the exact strings. |
| G7 | L74 "Both initial and rate MUST be in `[1, N]`." | Stated outside the "A decoder MUST reject" sentence. Is it a decoder rejection, an encoder duty or a signer duty? | Decoder and encoder both reject. |
| G8 | L74 "An unsupported range MUST be rejected." | Range of what (last/N, heights, amounts)? Unsupported by whom? Conflicts with "MUST represent exhaustion even when N is 2^64" if it lets a decoder refuse large `last`. | Nothing is rejected under this sentence (Python ints cover every range). |
| G9 | L86 "For a validated tip height H" | Domain of H is not stated (uint32 like `start`? int32 like Core? any non-negative integer?). L155 mentions "the height range" without defining it. | H must be an integer with 0 <= H <= 2^32-1; anything else raises. |
| G10 | L58 genesis | No rule says which genesis hashes are acceptable to a decoder (unknown network, all-zero). | Decoder accepts any 32 bytes. |
| G11 | L74 "A decoder MUST reject ..." | Nothing is said about encoders. May an encoder emit a record a decoder must reject? | Encoder enforces every decoder rule. |
| G12 | L119 `debit = sum(input amounts) - sum(outputs independently verified as change)` | Domain: amount ranges (0..21e14?), empty input list, and a negative result (change > inputs) are unspecified. | Amounts must be integers >= 0; negative debit raises; no upper bound on amounts; empty lists allowed. |
| G13 | L122 "A positive max_debit MUST bound this value." | Inclusive or exclusive bound? Only the non-normative worked example (L187 "A cap of 250,000 permits that payment") settles it. | Inclusive: permitted iff max_debit == 0 or debit <= max_debit. |
| G14 | L74 rejection list | Order of checks and error naming are unspecified (only matters if vectors name reasons). | length, magic, version, check, reserved, recovery, period, depth, max_debit, initial, rate. |
| G15 | L72 identifier | Is the identifier defined for a record that fails validation? | `record_identifier()` needs only length 112; `decode()` validates. |
| G16 | L59 policy field / L78 | Does "decode" verify the policy commitment? It cannot without the descriptors. | `decode()` does not; `verify_export(record, receive, change)` does. |
| G17 | L222 vectors | The JSON schema of vectors.json (key names, layout of invalid cases) is not described beyond "`last` and ceilings are decimal strings" and the ceiling triple. | Runner written after first sight of the file. |
