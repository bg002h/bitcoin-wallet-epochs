"""Shim so the round-1 l5 differential (written for the 5af0ff3d API) can drive the PR #2 reference.

Everything is the PR #2 bip-XXXX/epoch.py unchanged, except that debit(total, change), the
5af0ff3d call shape, is forwarded as one input governed by this record:
debit([(total, self.identifier())], change).
"""
import importlib.util
import os
import sys

_PATH = os.environ.get("PR2_EPOCH", "<local>/astra-prs/wt-pr2/bip-XXXX/epoch.py")
_spec = importlib.util.spec_from_file_location("epoch_pr2_real", _PATH)
_real = importlib.util.module_from_spec(_spec)
sys.modules["epoch_pr2_real"] = _real
_spec.loader.exec_module(_real)

FORMAT, MAGIC, MAX_SATS, U32, U64 = _real.FORMAT, _real.MAGIC, _real.MAX_SATS, _real.U32, _real.U64
tagged, descriptors, unsigned = _real.tagged, _real.descriptors, _real.unsigned
Binding, Reservation = _real.Binding, _real.Reservation


class Epoch(_real.Epoch):
    def debit(self, inputs, verified_change):
        if type(inputs) is int:
            return super().debit([(inputs, self.identifier())], verified_change)
        return super().debit(inputs, verified_change)
