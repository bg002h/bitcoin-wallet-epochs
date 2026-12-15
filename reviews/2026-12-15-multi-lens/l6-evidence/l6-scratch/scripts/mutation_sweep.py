#!/usr/bin/env python3
"""Mutation sweep of the reference codec against its own test suite (lens l6).

Usage: python3 mutation_sweep.py <repo>/bip-XXXX <work dir> <vectors.json> [<vectors.json> ...]

For every mutant of epoch.py (one change each) the UNMODIFIED test_epoch.py is
run with each given vectors file. A mutant "survives" when all tests still
pass: the changed behaviour is then not tested. Mutation operators:
  raise    a `raise` statement is replaced by `pass`
  compare  one comparison operator is replaced (< <=, > >=, == !=, is / is not)
  boolop   `and` <-> `or`
  const    an integer constant is changed by +1
This is a survey of test adequacy; it does not judge the reference itself.
Equivalent mutants (changes with no observable effect) can survive honestly.
"""
import ast
import concurrent.futures
import copy
import os
import shutil
import subprocess
import sys

SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
        ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def mutants(tree):
    """Yield (kind, lineno, description, mutated tree)."""
    nodes = list(ast.walk(tree))
    for idx, node in enumerate(nodes):
        if isinstance(node, ast.Raise):
            def apply(t, idx=idx):
                target = list(ast.walk(t))[idx]
                for parent in ast.walk(t):
                    for field, value in ast.iter_fields(parent):
                        if isinstance(value, list) and target in value:
                            value[value.index(target)] = ast.copy_location(ast.Pass(), target)
                            return
            yield "raise", node.lineno, "raise -> pass", apply
        elif isinstance(node, ast.Compare):
            for k, op in enumerate(node.ops):
                if type(op) in SWAP:
                    def apply(t, idx=idx, k=k, new=SWAP[type(op)]):
                        list(ast.walk(t))[idx].ops[k] = new()
                    yield "compare", node.lineno, f"{type(op).__name__} -> {SWAP[type(op)].__name__} (operator {k + 1})", apply
        elif isinstance(node, ast.BoolOp):
            new = ast.And if isinstance(node.op, ast.Or) else ast.Or
            def apply(t, idx=idx, new=new):
                list(ast.walk(t))[idx].op = new()
            yield "boolop", node.lineno, f"{type(node.op).__name__} -> {new.__name__}", apply
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            def apply(t, idx=idx):
                list(ast.walk(t))[idx].value += 1
            yield "const", node.lineno, f"{node.value} -> {node.value + 1}", apply


def run(args):
    workdir, n, code, test_src, vectors = args
    d = os.path.join(workdir, f"m{n:03d}")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "epoch.py"), "w", encoding="utf-8") as f:
        f.write(code)
    shutil.copyfile(test_src, os.path.join(d, "test_epoch.py"))
    results = []
    for v in vectors:
        shutil.copyfile(v, os.path.join(d, "vectors.json"))
        try:
            p = subprocess.run([sys.executable, "-B", os.path.join(d, "test_epoch.py")],
                               capture_output=True, text=True, timeout=60)
            results.append(p.returncode == 0)
        except subprocess.TimeoutExpired:
            results.append(False)
    return n, results


def main(src, workdir, vectors):
    source = open(os.path.join(src, "epoch.py"), encoding="utf-8").read()
    lines = source.split("\n")
    tree = ast.parse(source)
    jobs, meta = [], []
    for n, (kind, lineno, desc, apply) in enumerate(mutants(tree)):
        t = copy.deepcopy(tree)
        apply(t)
        code = ast.unparse(ast.fix_missing_locations(t)) + "\n"
        if code == ast.unparse(tree) + "\n":
            continue
        jobs.append((workdir, n, code, os.path.join(src, "test_epoch.py"), vectors))
        meta.append((n, kind, lineno, desc))
    os.makedirs(workdir, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        res = dict(ex.map(run, jobs))
    print(f"mutants: {len(jobs)}")
    for i, v in enumerate(vectors):
        surv = [m for m in meta if res[m[0]][i]]
        print(f"\nvectors file {i + 1}: {v}")
        print(f"  killed {len(jobs) - len(surv)} of {len(jobs)}, survived {len(surv)}")
        for n, kind, lineno, desc in surv:
            print(f"  SURVIVED m{n:03d} {kind:7s} epoch.py:{lineno}: {desc}   | {lines[lineno - 1].strip()}")
    if len(vectors) == 2:
        only_first = [m for m in meta if res[m[0]][0] and not res[m[0]][1]]
        print(f"\nmutants that survive file 1 but are killed with file 2: {len(only_first)}")
        for n, kind, lineno, desc in only_first:
            print(f"  m{n:03d} {kind:7s} epoch.py:{lineno}: {desc}   | {lines[lineno - 1].strip()}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
