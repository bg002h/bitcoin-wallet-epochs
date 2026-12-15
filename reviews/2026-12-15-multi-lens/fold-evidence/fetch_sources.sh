#!/usr/bin/env bash
# Fetch the raw texts that recompute.py compares the draft with. Nothing is rendered or summarized.
# usage: bash fetch_sources.sh <output dir>
# Prints one line per file (curl exit status, size in bytes, file name, URL) and a last line with
# the counts. Exits 1 if any fetch fails.
# Pinned: bitcoin/bips at c1adae92 (the commit the review read), Bitcoin Core at tag v30.0,
# the SHRINCS draft at 8a7141a3. The forum posts are not pinned: a post can be edited.
set -u
out="$1"
mkdir -p "$out"
fail=0
count=0
get() {
  curl -sf -L -A 'curl/8 (source check)' "$2" -o "$out/$1"
  rc=$?
  count=$((count + 1))
  [ "$rc" -eq 0 ] || fail=$((fail + 1))
  echo "$rc $(wc -c < "$out/$1" 2>/dev/null) $1 <- $2"
}
BIPS=https://raw.githubusercontent.com/bitcoin/bips/c1adae92e056679a24d0849d46a9909e5f3cbf93
CORE=https://raw.githubusercontent.com/bitcoin/bitcoin/v30.0/src
get bip-0032.mediawiki          "$BIPS/bip-0032.mediawiki"
get bip-0054.md                 "$BIPS/bip-0054.md"
get bip-0068.mediawiki          "$BIPS/bip-0068.mediawiki"
get bip-0380.mediawiki          "$BIPS/bip-0380.mediawiki"
get bips-typos.toml             "$BIPS/.typos.toml"
get core-validation.cpp         "$CORE/validation.cpp"
get core-tx_verify.cpp          "$CORE/consensus/tx_verify.cpp"
get core-chainparams.cpp        "$CORE/kernel/chainparams.cpp"
get core-consensus.h            "$CORE/consensus/consensus.h"
get core-amount.h               "$CORE/consensus/amount.h"
get core-chain.h                "$CORE/chain.h"
get core-script.h               "$CORE/script/script.h"
get shrincs-bip-0363.md         "https://raw.githubusercontent.com/SHRINCS/bips/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md"
# The forum posts the draft cites, as raw text (topic number, post number).
DELVING=https://delvingbitcoin.org/raw
get delving-2158-21.txt         "$DELVING/2158/21"
get delving-2158-22.txt         "$DELVING/2158/22"
get delving-3666-3.txt          "$DELVING/3666/3"
get delving-3666-6.txt          "$DELVING/3666/6"
get delving-3666-7.txt          "$DELVING/3666/7"
get delving-3666-15.txt         "$DELVING/3666/15"
get delving-3666-16.txt         "$DELVING/3666/16"
echo "fetched: $count files, $fail failed"
[ "$fail" -eq 0 ]
