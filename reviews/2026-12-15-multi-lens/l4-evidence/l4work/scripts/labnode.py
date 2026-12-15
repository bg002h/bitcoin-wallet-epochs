"""Shared helpers for the l4 regtest experiments (review-bip-epochs-1215, lens l4).

Uses the locally installed Bitcoin Core 31.1 binaries with a private datadir under the
lens work directory. No network: -listen=0 -connect=0 -dnsseed=0 -fixedseeds=0.
The finality functions exercised here are textually identical in v30.0 and v31.1
(checked with diff against the fetched sources).
"""
import json
import os
import subprocess
import time

BIN = "<local>/bin"
BITCOIND = BIN + "/bitcoind"
CLI = BIN + "/bitcoin-cli"
BASE = "<local>/l4/l4work"


class RpcError(Exception):
    pass


class Node:
    def __init__(self, name, chain="regtest", rpcport=28771, extra=(), p2pport=None):
        self.name = name
        self.dir = f"{BASE}/nodes/{name}"
        os.makedirs(self.dir, exist_ok=True)
        self.chain = chain
        self.rpcport = rpcport
        self.common = [f"-datadir={self.dir}", f"-chain={chain}", f"-rpcport={rpcport}"]
        self.extra = list(extra)
        self.p2pport = p2pport

    def start(self):
        net = ["-connect=0", "-dnsseed=0", "-fixedseeds=0"]
        if self.p2pport is None:
            net.append("-listen=0")
        else:
            net += ["-listen=1", f"-bind=127.0.0.1:{self.p2pport}", "-listenonion=0"]
        cmd = [BITCOIND] + self.common + ["-daemonwait", "-server=1", "-fallbackfee=0.0001"] + net + self.extra
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            raise RpcError(f"bitcoind start failed: {r.stdout} {r.stderr}")

    def cli(self, *args, wallet=None):
        cmd = [CLI] + self.common
        if wallet:
            cmd.append(f"-rpcwallet={wallet}")
        for a in args:
            cmd.append(a if isinstance(a, str) else json.dumps(a))
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            raise RpcError(r.stderr.strip())
        out = r.stdout.strip()
        if out == "":
            return None
        try:
            return json.loads(out)
        except json.JSONDecodeError:
            return out

    def try_cli(self, *args, wallet=None):
        try:
            return self.cli(*args, wallet=wallet)
        except RpcError as e:
            return {"rpc_error": str(e)}

    def stop(self):
        try:
            self.cli("stop")
        except RpcError:
            return
        sub = {"main": "", "test": "testnet3", "testnet4": "testnet4", "signet": "signet", "regtest": "regtest"}[self.chain]
        pidfile = os.path.join(self.dir, sub, "bitcoind.pid")
        for _ in range(300):
            if not os.path.exists(pidfile):
                return
            time.sleep(0.1)


def tma(node, hexes, wallet=None):
    """testmempoolaccept with no fee-rate ceiling; returns compact result list."""
    res = node.try_cli("testmempoolaccept", hexes, 0, wallet=wallet)
    if isinstance(res, dict) and "rpc_error" in res:
        return res
    out = []
    for r in res:
        d = {"allowed": r.get("allowed")}
        if "reject-reason" in r:
            d["reject-reason"] = r["reject-reason"]
        if "package-error" in r:
            d["package-error"] = r["package-error"]
        if "fees" in r:
            d["fee_btc"] = r["fees"].get("base")
        out.append(d)
    return out
