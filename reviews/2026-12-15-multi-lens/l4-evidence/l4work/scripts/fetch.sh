#!/usr/bin/env bash
# Fetch raw source texts for the l4 review. Usage: fetch.sh <list.tsv> <outdir>
# list.tsv: <filename>\t<url> per line. Logs "<http_code> <bytes> <sha256-12> <filename> <url>".
set -u
list="$1"; out="$2"
mkdir -p "$out"
while IFS=$'\t' read -r name url; do
  [ -z "${name:-}" ] && continue
  case "$name" in \#*) continue;; esac
  code=$(curl -sS -L --max-time 60 -A "curl/review-fetch" -o "$out/$name" -w '%{http_code}' "$url" 2>"$out/$name.err") || code="ERR($code)"
  if [ -s "$out/$name" ]; then
    bytes=$(stat -c %s "$out/$name"); sum=$(sha256sum "$out/$name" | cut -c1-12)
  else
    bytes=0; sum=-
  fi
  [ -s "$out/$name.err" ] || rm -f "$out/$name.err"
  printf '%s\t%s\t%s\t%s\t%s\n' "$code" "$bytes" "$sum" "$name" "$url"
done < "$list"
