"""Exact minimum set cover, least CPU.

Reads the single batch file in /input and writes one answer per instance
to the matching file in /output.  Each answer is the exact minimum number
of subsets covering the universe, or -1 when some element is in no subset.

Method, per instance (all sets are Python int bitmasks):
  * drop empty, duplicate and dominated subsets;
  * repeatedly take essential subsets (an element in only one subset)
    and drop redundant elements (an element covered whenever some other
    element is, so covering that other element covers it for free);
  * a greedy cover gives an upper bound;
  * lower bounds come from the largest subset sizes (k subsets cover at
    most the sum of the k largest sizes) and from a packing of pairwise
    incompatible elements (no two share a subset, so each needs its own);
  * if the bounds meet, that is the answer; otherwise a depth-first
    decision search ("coverable with k subsets?") runs for
    k = lower bound, lower bound + 1, ... up to upper bound - 1.
    It branches on the uncovered element contained in the fewest
    subsets, trying that element's covering subsets largest first and
    skipping any that covers too few new elements to still reach a
    k-cover; the packing and largest-sizes bounds prune every node,
    and a memo remembers masks already shown uncoverable with k subsets.
"""

import os

bc = int.bit_count


def maximal(masks):
    """Unique non-empty masks with dominated ones (subset of another) cut."""
    masks = sorted({m for m in masks if m}, key=bc, reverse=True)
    if not masks or bc(masks[0]) == bc(masks[-1]):
        return masks  # equal sizes: nothing dominates anything else
    kept = []
    for m in masks:
        for k in kept:
            if m & k == m:
                break
        else:
            kept.append(m)
    return kept


def solve(U, masks):
    full = (1 << U) - 1
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1

    masks = maximal(masks)
    target = full
    taken = 0

    # Reduction loop: essential subsets and redundant elements.  Each
    # pass either shrinks the target or stops.
    while target:
        # Element -> bitmask of the subsets containing it (index bits).
        coverers = [0] * U
        for i, m in enumerate(masks):
            bit = 1 << i
            mm = m & target
            while mm:
                lsb = mm & -mm
                coverers[lsb.bit_length() - 1] |= bit
                mm ^= lsb
        # Essential: some uncovered element lies in exactly one subset.
        essential = 0
        for e in range(U):
            if target >> e & 1 and bc(coverers[e]) == 1:
                essential = masks[coverers[e].bit_length() - 1]
                break
        if essential:
            taken += 1
            target &= ~essential
            masks = maximal([m & target for m in masks])
            continue
        # Redundant element e: every subset covering some other element
        # f also covers e.  A witness f that is itself dropped must be
        # dropped through a witness whose coverers are a subset of f's,
        # hence also of e's, so dropping several at once is safe as long
        # as no dropped element witnesses another drop in the same pass
        # (two elements with identical coverers must not drop each other).
        removed = 0
        redundant = 0
        elems = [e for e in range(U) if target >> e & 1]
        for e in elems:
            ce = coverers[e]
            for f in elems:
                if f != e and not removed >> f & 1 and coverers[f] & ~ce == 0:
                    redundant |= 1 << e
                    removed |= 1 << e
                    break
        if redundant:
            target &= ~redundant
            masks = maximal([m & target for m in masks])
            continue
        break

    if not target:
        return taken

    # Per-element data over the reduced instance.  Subsets are largest
    # first everywhere, so candidate lists come out in a good order.
    elem_sets = [[] for _ in range(U)]   # subsets containing the element
    conflict = [0] * U                   # elements sharing a subset with e
    for m in masks:
        mm = m
        while mm:
            lsb = mm & -mm
            e = lsb.bit_length() - 1
            elem_sets[e].append(m)
            conflict[e] |= m
            mm ^= lsb
    # Branch on the rarest uncovered element (ties: widest conflict set);
    # the packing bound scans smallest conflict sets first.  Both orders
    # are stored as (element bit, ...) tuples for a cheap membership test.
    order0 = sorted((e for e in range(U) if target >> e & 1),
                    key=lambda e: (len(elem_sets[e]), -bc(conflict[e])))
    order = [(1 << e, e) for e in order0]
    pack_order = [(1 << e, conflict[e])
                  for e in sorted(order0, key=lambda e: bc(conflict[e]))]
    # Prefix sums of subset sizes, largest first: a cover of k subsets
    # covers at most prefix[k] elements.
    prefix = [0]
    for s in sorted((bc(m) for m in masks), reverse=True):
        prefix.append(prefix[-1] + s)

    # Greedy upper bound (subsets largest first, so the scan can stop
    # once a subset is no larger than the best gain seen).
    sized = [(bc(m), m) for m in masks]
    unc = target
    ub = 0
    while unc:
        best = 0
        best_gain = -1
        for size, m in sized:
            if size <= best_gain:
                break
            g = bc(m & unc)
            if g > best_gain:
                best_gain = g
                best = m
        ub += 1
        unc &= ~best

    # Lower bound: largest-sizes prefix and packing.
    pc0 = bc(target)
    lb = 0
    while prefix[lb] < pc0:
        lb += 1
    rest = target
    cnt = 0
    for bit, conf in pack_order:
        if rest & bit:
            cnt += 1
            rest &= ~conf
            if not rest:
                break
    if cnt > lb:
        lb = cnt
    if lb >= ub:
        return taken + ub

    failed = {}  # mask -> largest k for which covering it with k failed

    def dfs(unc, k, pc):
        # Can the pc uncovered elements of unc be covered by k subsets?
        if pc <= k:
            return True  # one subset per element is enough
        if prefix[k] < pc:
            return False
        for bit, e in order:
            if unc & bit:
                break
        if k == 1:
            return any(s & unc == unc for s in elem_sets[e])
        prev = failed.get(unc)
        if prev is not None and k <= prev:
            return False
        # Packing bound: pairwise incompatible uncovered elements each
        # need a distinct subset.
        cnt = 0
        rest = unc
        for bit, conf in pack_order:
            if rest & bit:
                cnt += 1
                if cnt > k:
                    failed[unc] = k
                    return False
                rest &= ~conf
                if not rest:
                    break
        # A subset used now must cover at least `need` new elements:
        # the other k - 1 subsets cover at most prefix[k - 1] between
        # them.  Candidates are largest-first.
        need = pc - prefix[k - 1]
        for s in elem_sets[e]:
            c = s & unc
            g = bc(c)
            if g >= need and dfs(unc ^ c, k - 1, pc - g):
                return True
        if prev is None or k > prev:
            failed[unc] = k
        return False

    for k in range(lb, ub):
        if dfs(target, k, pc0):
            return taken + k
    return taken + ub


def main():
    name = None
    for entry in os.listdir("/input"):
        if entry.endswith(".in"):
            name = entry
            break
    with open("/input/" + name, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    out = []
    pos = 1
    for _ in range(nums[0]):
        U = nums[pos]
        M = nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = nums[pos]
            pos += 1
            m = 0
            for e in nums[pos:pos + k]:
                m |= 1 << e
            pos += k
            masks.append(m)
        out.append(str(solve(U, masks)))
    data = ("\n".join(out) + "\n").encode()
    fd = os.open("/output/" + name[:-3] + ".out",
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.fchmod(fd, 0o644)
        os.write(fd, data)
    finally:
        os.close(fd)


main()
