#!/usr/bin/env python3
"""Width census of fenced code lines and pipe tables in a Markdown file (lens l6).

Usage: python3 -I widths.py <markdown file> [budget]

For every line inside a fenced code block: its length in characters and
whether it exceeds the budget (default 38 monospace columns).
For every pipe table: per column, the longest unbreakable token (a run with
no space and no hyphen break), which is what a browser cannot wrap.
Text measure only; the browser measure is done by render_measure.py.
"""
import re
import sys


def main(path, budget):
    lines = open(path, encoding="utf-8").read().split("\n")
    in_code = False
    block_start = None
    over = 0
    print(f"== fenced code lines (budget {budget} columns) ==")
    for no, line in enumerate(lines, 1):
        if line.startswith("```"):
            in_code = not in_code
            block_start = no if in_code else None
            continue
        if in_code:
            n = len(line)
            flag = "OVER" if n > budget else "ok"
            if n > budget:
                over += 1
            print(f"{no:4d} block@{block_start:<4d} {n:3d} {flag:4s} |{line}")
    print(f"lines over budget: {over}")

    print("\n== pipe tables ==")
    table = []
    for no, line in enumerate(lines + [""], 1):
        if line.startswith("|"):
            table.append((no, line))
            continue
        if table:
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for _, l in table]
            body = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            ncol = len(body[0])
            print(f"table lines {table[0][0]}-{table[-1][0]}: {ncol} columns, {len(body) - 1} body rows")
            for c in range(ncol):
                cells = [r[c] for r in body]
                longest_cell = max(cells, key=len)
                tokens = [t for cell in cells for t in re.split(r"[ ]", cell.replace("`", "")) if t]
                longest_tok = max(tokens, key=len)
                print(f"  col {c + 1} '{body[0][c]}': longest cell {len(longest_cell)} chars, "
                      f"longest unbreakable token {len(longest_tok)} chars '{longest_tok}'")
            raw = max(len(l) for _, l in table)
            print(f"  longest raw source line: {raw} chars")
            table = []


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 38)
