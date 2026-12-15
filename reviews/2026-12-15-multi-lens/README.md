# Multi-lens review of the draft, 2026-12-15

Independent review of `bip-XXXX.md` at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0, run by Claude Code agents.
Six lenses ran in parallel; a refutation pass and a fold PR follow. This folder fills in as each report is published.

| file | lens | model | counts |
|---|---|---|---|
| review-bip-epochs-l3-attacker-1215.md | l3 attacker: with the draft followed exactly, what can an attacker achieve? | Claude Fable 5.2 (claude-fable-5-2), max effort, then Claude Opus 4.8 (claude-opus-4-8); see below | C1 / I5 / M2 / N0 |

## Model and safeguard disclosure

The l3 lens did not run entirely on Claude Fable 5.2. Its session shows 118 model turns on Fable 5.2, then 40 on
Claude Opus 4.8. At 2026-12-15 17:55 UTC an Anthropic safeguard refused one Fable request with the message "This
request triggered restrictions on violative cyber content and was blocked under Anthropic's Usage Policy.", and the
harness continued the session on Opus 4.8 (https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback).
The lens was doing attack analysis of this draft, nothing outside the review's scope. The same disclosure heads the report.

## Redactions and evidence

Reports are copied verbatim except: absolute local paths become `<local>/...` (keep the file part). Nothing else changed.
`<local>/l3` is a clone of this repository at 5af0ff3d. The l3 scripts and their outputs are in `l3-evidence/_l3/`;
to rerun one, copy `_l3/` into such a clone and run the command the report prints from the clone's root, for example
`python3 -B _l3/scripts/a1_schedule_substitution.py .`
