import os
import sys

POP = [i.bit_count() for i in range(256)]
DIGIT = [str((i & 255).bit_length()) for i in range(512)]
_struct = {}


def structures(n):
    got = _struct.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    unit_of = [(i // n, n + i % n) for i in range(n * n)]
    full = (1 << n) - 1
    # Bound masks indexed by a whole domain: gt_dom[d] keeps values
    # above d's smallest, lt_dom[d] keeps values below d's largest.
    gt_dom = [full & ~((1 << (d & -d).bit_length()) - 1) if d else full
              for d in range(256)]
    lt_dom = [(1 << (d.bit_length() - 1)) - 1 if d else 0
              for d in range(256)]
    got = (tuple(peers), tuple(units), unit_of, full, gt_dom, lt_dom)
    _struct[n] = got
    return got


def solve_one(n, givens, gt, lt, deg):
    peers, units, unit_of, full, gt_dom, lt_dom = structures(n)
    m = n * n

    # Longest inequality chains bound every cell before search starts:
    # lo[i] = 1 + longest chain ending at i, hi[i] = n - longest chain
    # starting at i. Only cells on a chain can move, so seed the stacks
    # with chain endpoints instead of the whole grid.
    lo = [1] * m
    hi = [n] * m
    stack = [i for i in range(m) if gt[i]]
    while stack:
        i = stack.pop()
        need = lo[i] + 1
        for j in gt[i]:
            if lo[j] < need:
                lo[j] = need
                stack.append(j)
    stack = [i for i in range(m) if lt[i]]
    while stack:
        i = stack.pop()
        need = hi[i] - 1
        for j in lt[i]:
            if hi[j] > need:
                hi[j] = need
                stack.append(j)

    dom = [
        (1 << (v - 1)) if v else ((1 << (h - l + 1)) - 1) << (l - 1)
        for v, l, h in zip(givens, lo, hi)
    ]
    pop = POP
    n_units = 2 * n

    # A domain is a bitmask of values 1..n. Bit 256 marks a singleton
    # whose row/column peers and inequality bounds are already pushed,
    # so re-queueing it is free to skip.
    def search(dom, queue):
        head = 0
        dirty_from = 0
        while True:
            while head < len(queue):
                i = queue[head]
                head += 1
                d = dom[i]
                if d == 0:
                    return None
                if d > 255:
                    continue
                if d & (d - 1) == 0:
                    dom[i] = d | 256
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            pd &= ~d
                            if pd & 255 == 0:
                                return None
                            dom[p] = pd
                            queue.append(p)
                # Inequality bounds through empty cells: a cell above i
                # must beat i's smallest value, a cell below i must stay
                # under i's largest value.
                g = gt[i]
                if g:
                    mask = gt_dom[d]
                    for j in g:
                        jd = dom[j]
                        nj = jd & mask
                        if nj != jd & 255:
                            if nj == 0:
                                return None
                            dom[j] = nj
                            queue.append(j)
                l = lt[i]
                if l:
                    mask = lt_dom[d]
                    for j in l:
                        jd = dom[j]
                        nj = jd & mask
                        if nj != jd & 255:
                            if nj == 0:
                                return None
                            dom[j] = nj
                            queue.append(j)
            # Hidden singles, but only in rows/columns a domain changed
            # in since the last scan: a value that fits in one cell of
            # its row or column is forced there. A value that fits in
            # no cell of a scanned unit kills the branch at once.
            use_units = []
            seen_u = bytearray(n_units)
            for i in queue[dirty_from:head]:
                a, b = unit_of[i]
                if not seen_u[a]:
                    seen_u[a] = 1
                    use_units.append(units[a])
                if not seen_u[b]:
                    seen_u[b] = 1
                    use_units.append(units[b])
            dirty_from = head
            for unit in use_units:
                seen = 0
                twice = 0
                for i in unit:
                    d = dom[i] & 255
                    twice |= seen & d
                    seen |= d
                if seen != full:
                    return None
                hs = seen & ~twice
                while hs:
                    bit = hs & -hs
                    hs ^= bit
                    for i in unit:
                        if dom[i] & bit:
                            if dom[i] & 255 != bit:
                                dom[i] = bit
                                queue.append(i)
                            break
                    else:
                        return None
            if head == len(queue):
                break
        # Branch on the open cell with fewest values, most inequality
        # neighbours first among ties, largest value first.
        best = -1
        bestc = 99
        bestdeg = -1
        bestd = 0
        for i, d0 in enumerate(dom):
            d = d0 & 255
            if d & (d - 1):
                c = pop[d]
                if c < bestc or (c == bestc and deg[i] > bestdeg):
                    best = i
                    bestc = c
                    bestdeg = deg[i]
                    bestd = d
        if best < 0:
            return dom
        d = bestd
        while d:
            bit = 1 << (d.bit_length() - 1)
            d ^= bit
            nd = dom[:]
            nd[best] = bit
            got = search(nd, [best])
            if got is not None:
                return got
        return None

    return search(dom, list(range(m)))


def solve_batch(data):
    ints = list(map(int, data.split()))
    pos = 1
    lines = []
    for _ in range(ints[0]):
        n = ints[pos]
        k = ints[pos + 1]
        pos += 2
        m = n * n
        givens = ints[pos:pos + m]
        pos += m
        gt = [[] for _ in range(m)]
        lt = [[] for _ in range(m)]
        deg = [0] * m
        for _ in range(k):
            a = ints[pos] * n + ints[pos + 1]
            b = ints[pos + 2] * n + ints[pos + 3]
            pos += 4
            gt[a].append(b)
            lt[b].append(a)
            deg[a] += 1
            deg[b] += 1
        dom = solve_one(n, givens, gt, lt, deg)
        for r in range(n):
            row = dom[r * n:(r + 1) * n]
            lines.append(
                " ".join(map(DIGIT.__getitem__, row))
            )
    return ("\n".join(lines) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = []
    try:
        names = [x for x in os.listdir(in_dir) if x.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve_batch(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.buffer.write(solve_batch(data))


main()
