| id | design | minimal failing sets (size at most 3) | sets run | limit hits |
|---|---|---|---|---|
| C0 | mode 0: a restored or re-initialized signer never signs statefully | {rollback} | 2 | 0 |
| C1 | mode 1 as in PR #2: cut to the next credit window from a protected bound; no cut on a restored signer | {rollback} | 13 | 0 |
| C1x | mode 1 MUTANT: a restored signer also cuts, at the window after its tip (margin 1) | {forged tip}; {old alive}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| C2 | subaccounts only (Delving 3666): a restored signer draws its own domain | {rng repeat}; {rollback} | 5 | 0 |
| E0 | epoch keys, protected epoch mark, same signer only; a restored signer is stateless | {rollback} | 13 | 0 |
| E1 | epoch keys by height, time only, rolling, margin 0 | {forged tip}; {old alive}; {reorg 1}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| E1m | epoch keys by height, time only, rolling, margin 1 | {forged tip}; {old alive}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| E2 | E1m plus a protected epoch mark for the same signer | {forged tip}; {old alive}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| E3 | epoch fixed at setup (first epoch after the tip), time only, margin 1 | {forged tip}; {reorg 2}; {rollback}; {stale host}; {two live} | 9 | 0 |
| E3n | epoch fixed at setup, time only, NO wait (the epoch of the setup tip) | {} (fails with no adverse condition) | 1 | 0 |
| E4 | drawn subaccount x rolling epochs, margin 1, protected mark | {rollback}; {forged tip, rng repeat}; {reorg 2, rng repeat}; {stale host, rng repeat}; {two live, rng repeat}; {old alive, reorg 1, rng repeat} | 41 | 5 |
| E5 | drawn subaccount x epoch fixed at setup, wait, margin 1, protected mark | {rollback}; {forged tip, rng repeat}; {reorg 2, rng repeat}; {stale host, rng repeat}; {two live, rng repeat} | 41 | 1 |
| E5b | E5, but a cut goes to the mark + 1 instead of the first epoch after the tip | {rollback}; {forged tip, rng repeat}; {reorg 2, rng repeat}; {stale host, rng repeat}; {two live, rng repeat}; {old alive, reorg 1, rng repeat} | 41 | 0 |
| E3b | E3, but a cut goes to the mark + 1 instead of the first epoch after the tip | {forged tip}; {old alive}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| E5m0 | E5 with margin 0 | {rollback}; {forged tip, rng repeat}; {reorg 1, rng repeat}; {reorg 2, rng repeat}; {stale host, rng repeat}; {two live, rng repeat} | 40 | 4 |
| E5n | drawn subaccount x epoch fixed at setup, NO wait | {rng repeat}; {rollback} | 34 | 4 |
| E5d | E5, but after a cut the signer opens its next epoch without waiting for the clock | {rng repeat}; {rollback} | 34 | 0 |
| Y1 | an account per period from the owner's date, rolling, time only | {date future}; {date past}; {old alive}; {rollback}; {two live} | 6 | 0 |
| Y2 | account = the period after the setup date, fixed, wait, time only | {date future}; {date past}; {rollback}; {two live} | 6 | 0 |
| Y2n | account = the period of the setup date, fixed, NO wait, time only | {} (fails with no adverse condition) | 1 | 0 |
| Y2nt | Y2n plus: skip an account that shows a confirmed signature | {date future}; {date past}; {old alive}; {rollback}; {two live}; {unseen sigs} | 7 | 0 |
| Y2t | Y2 plus: skip an account that shows a confirmed signature | {date future}; {date past}; {rollback}; {two live} | 8 | 0 |
| Y3 | Y2 with the owner's date cross-checked against the chain (both clocks, margin 1) | {rollback}; {two live}; {forged tip, date future}; {reorg 2, date future}; {stale host, date past} | 47 | 0 |
| Y4 | Y3 under a drawn subaccount | {rollback}; {two live, rng repeat}; {forged tip, rng repeat, date future}; {reorg 2, rng repeat, date future}; {stale host, rng repeat, date past} | 109 | 0 |
| H0 | ASSUME: counter = height, 1 slot per block, the signer keeps nothing | {} (fails with no adverse condition) | 1 | 0 |
| H1 | ASSUME: counter = 2*height + input rank, the signer keeps nothing | {} (fails with no adverse condition) | 1 | 0 |
| H2 | REQUIRE: counter = height, 1 slot, high-water mark; a restored signer is stateless | {rollback} | 13 | 0 |
| H3 | REQUIRE: counter = 2*height + input rank, high-water mark; a restored signer is stateless | {rollback} | 13 | 0 |
| H3r | H3, but a restored signer trusts the height it is shown (next block) | {forged tip}; {old alive}; {reorg 1}; {reorg 2}; {rollback}; {stale host}; {two live} | 8 | 0 |
| H4 | H3 with a drawn subaccount for a restored signer | {rollback}; {forged tip, rng repeat}; {old alive, rng repeat}; {reorg 1, rng repeat}; {reorg 2, rng repeat}; {stale host, rng repeat}; {two live, rng repeat} | 40 | 8 |
