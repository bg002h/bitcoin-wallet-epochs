"""Exhaustive model check: time windows and signer domains for one-time keys.

Design note design-bip-epoch-keys-1215. Not part of the target repository.

One seed. Signer INSTANCES are created by setups (the first one generated the
seed, every later one received it: a restore, a second device, a wiped and
re-initialized device). An instance is one period of continuous, trusted
signer state. A one-time SLOT is (domain, window, j):

  domain  who may use it: 0 for keys every holder of the seed derives, or an
          identifier the instance drew itself (the "device dimension")
  window  the time coordinate: floor(clock / L) (the "time dimension").
          It can select a KEY (epoch keys, a yearly account) or a range of
          LEAVES of one key (credit windows of mode 1, a counter that is a
          linear function of height). Index reuse is the same event in both.
  j       0 .. K-1 inside the window

Safety property P1: no slot is used by two signatures (every signature in the
model signs a different message).

A design fixes how an instance picks the slot. An environment fixes what the
adversary may do. Every (design, environment) pair is searched breadth first
over ALL histories within the bounds, so a reported trace is a shortest one.

Clock values. True time t counts blocks of the chain that finally wins.
  host view   t (honest and current); t+1 .. t+reorg (a branch that is later
              abandoned); below t if `stale`; above t+reorg if `forged`
  owner view  t (the owner enters today's date correctly); below t if
              `date_past`; above t if `date_future`
The transaction's nLockTime as a clock is a host view with `stale` and
`forged` both allowed: the host writes it.

What the model does NOT cover: more than MAXI instances, clocks above VMAX,
windows above the cap, the cryptography (a slot used twice is counted as the
failure; whether a forgery follows is shown separately), fees, coins, and the
cost of a design. A cursor that the same instance keeps for an older window is
not modelled: it cannot collide with anything that a first slot does not
collide with.
"""
from collections import deque
from dataclasses import dataclass
import sys

INF = 99


@dataclass(frozen=True)
class Design:
    name: str
    rotation: str = "none"     # none | setup (window fixed at setup) | rolling (window of the clock at each signature)
    domain: str = "shared"     # shared | random (drawn by the instance at setup)
    restore: str = "refuse"    # what a non-first instance may do: refuse (stateless only) | rule (the design's rule)
    wait: int = 1              # 1: first window that starts after the setup clock + margin; 0: the window of the setup clock
    margin: int = 0
    mark: bool = False         # a protected high-water mark survives the loss of the cursors (same instance continues)
    memory: bool = True        # False: the signer keeps nothing; j comes from the position in the transaction only
    setup_clock: str = "host"  # host | owner | both (both must agree within `margin`, else no stateful use)
    open_clock: str = "host"   # clock that says a window has begun: host | owner | both (the smaller) | none (no check)
    tripwire: bool = False     # at setup, skip a window whose slots show a confirmed signature on chain
    cut: str = "time"          # rotation="setup": after a loss of cursors with the mark intact, the next window is
                               #   time : the first one after the clock + margin, and only if that is above the
                               #          mark (otherwise nothing can be opened yet: stateless until it is)
                               #   ahead: the larger of that window and the mark + 1 (may run ahead of the clock)
                               #   mark : the mark + 1, whatever the clock says
                               # rotation="rolling": the window above the highest one used
    K: int = 1                 # slots per (domain, window)
    L: int = 2                 # window length in blocks


@dataclass(frozen=True)
class Env:
    name: str = ""
    overlap: str = "none"      # none: a setup happens only when every earlier instance is dead
                               # old : signers may be alive together if their setups (or cuts to a new window)
                               #       lie at least one window length + margin + reorg depth of true time apart
                               # any : any instances may be alive together
    stale: bool = False
    forged: bool = False
    reorg: int = 0
    rng_repeat: bool = False   # a drawn domain may repeat an earlier one
    date_past: bool = False
    date_future: bool = False
    hide: bool = False         # the host may hide chain history from the signer, and signatures may stay unbroadcast
    multi: bool = True         # a transaction may spend two outputs of one key (two messages); normal wallet behaviour
    lose: bool = True          # cursors may be lost while a protected mark survives (only matters when design.mark)
    rollback: bool = False     # an instance may be put back to the state it had at setup (storage image restored, clone)


def bounds_for(d):
    """Small enough to exhaust, large enough for every failure found (the
    longest shortest trace has 7 steps)."""
    if d.L == 1 and d.domain == "random":
        return dict(T=2, VMAX=3, MAXI=3)
    if d.L == 1:
        return dict(T=3, VMAX=5, MAXI=3)
    return dict(T=5, VMAX=7, MAXI=3)


def host_views(t, env, vmax):
    vs = {t}
    vs.update(range(t + 1, min(t + env.reorg, vmax) + 1))
    if env.stale:
        vs.update(range(0, t))
    if env.forged:
        vs.update(range(t + env.reorg + 1, vmax + 1))
    return sorted(vs)


def owner_views(t, env, vmax):
    vs = {t}
    if env.date_past:
        vs.update(range(0, t))
    if env.date_future:
        vs.update(range(t + 1, vmax + 1))
    return sorted(vs)


def clock_values(kind, t, env, vmax):
    """All (label, value for 'window has begun', value for 'setup') triples."""
    if kind == "none":
        return [("", None, None)]
    if kind == "host":
        return [(str(h), h, h) for h in host_views(t, env, vmax)]
    if kind == "owner":
        return [(str(o), o, o) for o in owner_views(t, env, vmax)]
    return [(f"{h}/{o}", min(h, o), (h, o)) for h in host_views(t, env, vmax) for o in owner_views(t, env, vmax)]


# instance = (alive, domain, birth, high, count, setup_window)
#   birth  first window the instance may use (INF: stateless only)
#   high   highest window it has used (-1: none); count: slots used in window `high`
#   setup_window  ghost: true time of its setup or of its last cut (for overlap="old")
DEAD = (0, 0, 0, 0, 0, 0)


def explore(d: Design, env: Env, bounds=None, limit=3_000_000):
    b = bounds or bounds_for(d)
    T, VMAX, MAXI = b["T"], b["VMAX"], b["MAXI"]
    L, K = d.L, d.K
    WCAP = VMAX // L + 1
    rolling, fixed = d.rotation == "rolling", d.rotation == "setup"
    open_kind = d.open_clock if d.rotation != "none" else "none"
    ns = (1, 2) if env.multi else (1,)
    apart = L + d.margin + env.reorg

    first = (1, 0, 0, -1, 0, 0)           # the instance that generated the seed
    start = (0, (first,), frozenset(), frozenset(), 0)
    # state = (t, instances, used slots, slots with a confirmed signature, highest drawn domain)
    parent = {start: None}
    queue = deque([start])
    violation = None

    prune = d.domain == "random" and not env.rng_repeat

    def push(state, new, label):
        if prune:
            # a drawn domain never comes back without an RNG repeat: slots of domains no live signer has are inert
            live = {x[1] for x in new[1] if x[0]}
            keep = frozenset(s for s in new[2] if s[0] in live)
            if len(keep) != len(new[2]):
                new = (new[0], new[1], keep, new[3] & keep, new[4])
        if new not in parent:
            parent[new] = (state, label)
            queue.append(new)

    while queue and violation is None:
        if len(parent) > limit:
            return parent, None, "LIMIT"
        state = queue.popleft()
        t, insts, used, seen, ndom = state

        if t < T:
            push(state, (t + 1, insts, used, seen, ndom), f"t={t + 1}")

        open_clocks = clock_values(open_kind, t, env, VMAX)
        for i, inst in enumerate(insts):
            alive, dom, birth, high, count, sw = inst
            if not alive:
                continue
            pre, post = insts[:i], insts[i + 1:]
            push(state, (t, pre + (DEAD,) + post, used, seen, ndom), f"instance {i} dies")
            bucket = t
            lost_ok = (d.mark and d.memory and env.lose
                       and not (env.overlap == "old" and d.rotation != "none"
                                and any(x[0] and t - x[5] < apart for k, x in enumerate(insts) if k != i)))
            if lost_ok and fixed:
                # the mark of a signer whose window is fixed at setup is that window (`birth`), used or not
                cuts = []
                for clabel, _, v in clock_values(d.setup_clock, t, env, VMAX):
                    if isinstance(v, tuple):
                        v = max(v) if abs(v[0] - v[1]) <= d.margin else None
                    if v is None:
                        continue               # clocks that disagree: no cut now, the signer stays stateless
                    floor = (v + d.margin) // L + d.wait
                    if d.cut == "time":
                        if floor > birth:
                            cuts.append((f" at clock {clabel}", floor))
                    elif d.cut == "ahead":
                        cuts.append((f" at clock {clabel}", max(floor, birth + 1)))
                    else:
                        cuts.append(("", birth + 1))
                for clabel, nb in dict.fromkeys(cuts):
                    cut = DEAD if nb > WCAP else (1, dom, nb, high, K, bucket)
                    push(state, (t, pre + (cut,) + post, used, seen, ndom),
                         f"instance {i} loses its cursors{clabel}, mark {birth} survives: next usable window {nb}")
            elif lost_ok and high >= 0 and birth <= high:
                nb = INF if d.rotation == "none" else high + 1
                cut = DEAD if nb == INF or nb > WCAP else (1, dom, nb, high, K, bucket)
                push(state, (t, pre + (cut,) + post, used, seen, ndom),
                     f"instance {i} loses its cursors, mark {high} survives: next usable window "
                     f"{'none' if nb == INF else nb}")
            if env.rollback and high >= 0:
                push(state, (t, pre + ((1, dom, birth, -1, 0, sw),) + post, used, seen, ndom),
                     f"instance {i} is rolled back to its state at setup")
            for clabel, clock, _ in open_clocks:
                if rolling:
                    w = clock // L
                    if w < birth:
                        continue
                elif fixed:
                    w = birth
                    if clock is not None and clock // L < w:
                        continue                       # its window has not begun on the signer's clock
                else:
                    w = 0
                if w > WCAP:
                    continue
                for n in ns:
                    if d.memory:
                        if w < high:
                            continue                   # monotone: never go back to an earlier window
                        base = count if w == high else 0
                        if base + n > K:
                            continue                   # no slot left in this window: refuse (or sign statelessly)
                        slots = [(dom, w, j) for j in range(base, base + n)]
                        ninst = (1, dom, birth, w, base + n, sw)
                    else:
                        slots = [(dom, w, j % K) for j in range(n)]   # position in the transaction only
                        ninst = inst
                    label = (f"instance {i} signs {n} input(s)"
                             + (f" at clock {clabel}" if clabel else "") + f" (true t={t}): slots {slots}")
                    bad = [s for s in slots if s in used]
                    if not bad and len(set(slots)) < len(slots):
                        bad = [slots[0]]
                    if bad:
                        violation = (state, label + f"   <-- slot {bad[0]} signs a second message")
                        break
                    nused = used | frozenset(slots)
                    ninsts = pre + (ninst,) + post
                    if d.tripwire:
                        push(state, (t, ninsts, nused, seen | frozenset(slots), ndom), label + ", confirmed")
                        if env.hide:
                            push(state, (t, ninsts, nused, seen, ndom), label + ", never broadcast")
                    else:
                        push(state, (t, ninsts, nused, seen, ndom), label)
                if violation:
                    break
            if violation:
                break
        if violation:
            break

        # ---- a new instance is set up from the seed (restore, second device, wiped device)
        if len(insts) < MAXI:
            tw = t
            if env.overlap == "none":
                others = tuple(DEAD for _ in insts)
            elif env.overlap == "old":
                others = tuple(DEAD if (x[0] and t - x[5] < apart) else x for x in insts)
            else:
                others = insts
            killed = "" if others == insts else " (the signers that had to be dead are dead)"
            j = len(insts)
            if d.restore == "refuse":
                push(state, (t, others + (DEAD,), used, seen, ndom),
                     f"setup of instance {j} at t={t}: stateless only" + killed)
                continue
            doms = [0]
            if d.domain == "random":
                doms = [ndom + 1]
                if env.rng_repeat:
                    doms += list(range(1, ndom + 1))
            for dom in doms:
                nd = max(ndom, dom) if d.domain == "random" else ndom
                if d.rotation == "none":
                    push(state, (t, others + ((1, dom, 0, -1, 0, tw),), used, seen, nd),
                         f"setup of instance {j} at t={t}: domain {dom}" + killed)
                    continue
                for clabel, _, v in clock_values(d.setup_clock, t, env, VMAX):
                    if isinstance(v, tuple):
                        v = max(v) if abs(v[0] - v[1]) <= d.margin else None
                    if v is None:
                        bw = INF
                    else:
                        bw = (v + d.margin) // L + d.wait
                        if d.tripwire:
                            while any(s[0] == dom and s[1] == bw for s in seen):
                                bw += 1
                    new = DEAD if bw == INF or bw > WCAP else (1, dom, bw, -1, 0, tw)
                    push(state, (t, others + (new,), used, seen, nd),
                         f"setup of instance {j} at t={t}, clock {clabel}: domain {dom}, first window "
                         f"{'none (clocks disagree)' if bw == INF else bw}" + killed)

    if violation is None:
        return parent, None, "holds"
    state, label = violation
    steps = [label]
    while parent[state] is not None:
        state, lab = parent[state]
        steps.append(lab)
    return parent, list(reversed(steps)), "FAILS"


def run(d, env, bounds=None, limit=3_000_000):
    parent, steps, verdict = explore(d, env, bounds, limit)
    return verdict, len(parent), steps


if __name__ == "__main__":
    # self-test: a design that must fail and one that must hold
    bad = Design("time only, rolling", rotation="rolling", restore="rule", wait=1)
    v, n, steps = run(bad, Env("two live", overlap="any"))
    print(v, n)
    for s in steps or []:
        print("   ", s)
    good = Design("mode 0", restore="refuse")
    print(run(good, Env("everything", overlap="any", stale=True, forged=True, reorg=1, rng_repeat=True))[:2])
