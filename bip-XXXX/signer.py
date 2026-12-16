"""In-memory example of authority across a restart and a seed restore.

Keep this object on an intact restart. Construct a new one on restore. Its
maps stand for protected, non-rollback storage. Changes under the lock model
atomic commits. They provide neither persistence nor cross-device exclusion.

The signer supplies resolve_key(record, branch, child). It independently
checks descriptor membership and returns the canonical identity of an actual
key or raises ValueError. Distinct fresh branches must have disjoint keys.
There is no cryptographic derivation, path encoding, address scan or PSBT
transport here. The 32-byte local example label imposes no wire format.
Pools, the order of epoch numbers within a pool and the owner's approval of
a registration are not modelled either. The caller applies them before
enroll().
"""

from dataclasses import dataclass, replace
from secrets import token_bytes
from threading import Lock

from epoch import Binding, Epoch, Exhausted, U32, unsigned


@dataclass(frozen=True)
class _Entry:
    branch: bytes
    child: int
    binding: Binding
    cursor: int | None  # None cannot authorize a reservation.

    def retired(self):
        return replace(self, binding=replace(self.binding, active=False), cursor=None)


class Signer:
    """One setup for a seed under exclusive control, on one network.

    Prior branches come from recovery data. They are leads for discovery,
    never proof of freshness. Their completeness is not assumed. A known
    collision stops setup. No local test detects a repeat on an unseen device.
    """

    def __init__(self, resolve_key, *, network, prior_branches, possibly_exposed,
                 permits_cut=None):
        if possibly_exposed is not False:
            raise ValueError("independent seed and migration required")
        if type(network) is not bytes or not network:
            raise ValueError("missing network context")
        self._network = network
        self._resolve_key = resolve_key
        self._permits_cut = permits_cut
        self._prior = frozenset(prior_branches)
        if any(type(b) is not bytes or not b for b in self._prior):
            raise ValueError("invalid prior branch")
        self._branch = token_bytes(32)
        if self._branch in self._prior:
            raise ValueError("branch already known")
        self._keys = {}
        self._lock = Lock()

    @property
    def branch(self):
        """The fresh branch chosen once by this signer, independent of height."""
        return self._branch

    @property
    def branches_to_scan(self):
        return self._prior | {self._branch}

    def _can_cut(self, record):
        return self._permits_cut is not None and self._permits_cut(record) is True

    def enroll(self, record: Epoch, child, *, prior=None) -> bytes:
        """Call after approved registration and independent descriptor checks.

        Omit prior for a child under the signer's own new branch. Supply a
        previously discovered branch to enroll an old key as retired. The
        scheme permission comes from the supported descriptor specification.
        """
        if record.recovery and not self._can_cut(record):
            raise ValueError("bounded recovery not supported")
        if type(child) is not int or child < 0:
            raise ValueError("invalid child")
        if prior is not None and (type(prior) is not bytes or prior not in self._prior):
            raise ValueError("unknown prior branch")
        branch = self._branch if prior is None else prior
        with self._lock:
            key = self._resolve_key(record, branch, child)
            active = prior is None
            binding = Binding(key, self._network, record.identifier(), active,
                              0 if active and record.recovery else None)
            old = self._keys.get(key)
            if old is None:
                self._keys[key] = _Entry(branch, child, binding, 0 if active else None)
            elif (old.branch, old.child) != (branch, child):
                # A second origin for this actual key defeats the freshness premise.
                self._keys[key] = old.retired()
                raise ValueError("conflicting key origin")
            elif old.binding.record_id != binding.record_id:
                raise ValueError("key already bound to another record")
            # Repeating an enrollment never replaces a cursor or a retirement.
            return key

    def _lookup(self, record, key):
        item = self._keys.get(key)
        if item is None or item.binding.record_id != record.identifier():
            raise ValueError("missing or conflicting registration")
        return item

    def _payment(self, record, key, height, payment_checked):
        # Trusted caller checks the whole approved payment, authenticated
        # chain view, network and debit, also on the stateless path.
        if payment_checked is not True:
            raise ValueError("payment checks required")
        unsigned(height, 0, U32)
        return self._lookup(record, key)

    def reserve(self, record, key, *, height, operations, payment_checked):
        """Commit before returning the batch. No caller-supplied cursor or refund."""
        plan = tuple(operations)
        with self._lock:
            item = self._payment(record, key, height, payment_checked)
            if item.cursor is None:
                raise ValueError("stateful use disabled or retired")
            reservation = record.reserve(
                height, item.cursor, binding=item.binding, key_id=key,
                network=self._network, operations=plan)
            updated = replace(item, binding=reservation.binding, cursor=reservation.successor)
            if reservation.successor == record.last + 1:
                updated = updated.retired()
            self._keys[key] = updated
            return replace(reservation, binding=updated.binding)

    def check_stateless(self, record, key, *, height, payment_checked,
                        scheme_permits, exception_approved=False):
        """Explicit request only. Check scheme limits and approval per payment."""
        with self._lock:
            item = self._payment(record, key, height, payment_checked)
            if scheme_permits is not True:
                raise ValueError("stateless path unavailable")
            if item.cursor is not None and exception_approved is not True:
                raise ValueError("separate owner approval required")

    def lose_cursor(self, record, key):
        """Only the cursor was lost on this signer. The binding survived."""
        with self._lock:
            item = self._lookup(record, key)
            self._keys[key] = replace(item, cursor=None) if record.recovery else item.retired()

    def cut(self, record, key, *, exclusive, device_lost):
        """Only for an enrolled experimental scheme on the original signer."""
        with self._lock:
            item = self._lookup(record, key)
            if item.cursor is not None:
                raise ValueError("cursor still available")
            try:
                n = record.recover(
                    item.binding, key_id=key, network=self._network,
                    exclusive=exclusive, scheme_permits=self._can_cut(record),
                    device_lost=device_lost)
            except Exhausted:
                self._keys[key] = item.retired()
                raise
            self._keys[key] = replace(item, cursor=n)
            return n
