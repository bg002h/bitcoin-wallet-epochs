#!/usr/bin/env python3
"""lab3: genesis block hash per network as reported by Bitcoin Core (offline nodes, no peers).

Shows that the default signet and a signet with a different challenge share one genesis hash
(BIP 325), so a 32-byte genesis hash does not identify a signet.
"""
import sys

sys.path.insert(0, "<local>/l4/l4work/scripts")
from labnode import Node, RpcError  # noqa: E402

CASES = [
    ("g-main", "main", 28781, []),
    ("g-testnet3", "test", 28782, []),
    ("g-testnet4", "testnet4", 28783, []),
    ("g-signet-default", "signet", 28784, []),
    ("g-signet-custom-51", "signet", 28785, ["-signetchallenge=51"]),
    ("g-signet-custom-2of2", "signet", 28786,
     ["-signetchallenge=5221" + "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798" + "21"
      + "02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5" + "52ae"]),
    ("g-regtest", "regtest", 28787, []),
]

for name, chain, port, extra in CASES:
    n = Node(name, chain=chain, rpcport=port, extra=extra)
    try:
        n.start()
    except RpcError as e:
        print(f"{name:22s} START FAILED: {str(e)[:200]}")
        continue
    try:
        info = n.cli("getblockchaininfo")
        g = n.cli("getblockhash", 0)
        ch = info.get("signet_challenge", "")
        print(f"{name:22s} chain={info['chain']:9s} blocks={info['blocks']} genesis={g} {('challenge=' + ch) if ch else ''}")
    finally:
        n.stop()
