"""Futoshiki Blitz: fastest inequality-grid solver.

Reads a batch of Futoshiki puzzles from the only file in /input/
(line 1 is T; each puzzle is "N K", then N rows of N integers with
0 for empty, then K lines "r1 c1 r2 c2" meaning the first cell is
smaller than the second) and writes each solved grid, N lines of
space-separated integers, to the matching file in /output/, in
input order.  Falls back to stdin/stdout when /input has no .in
file, which is how the public sample check runs it by hand.

Search keeps every cell's possible values as a bitmask and carries
deductions through empty cells with a work queue: when a cell's
mask shrinks it is queued, and processing it removes a settled
value from its row and column and pushes each inequality's bound
across (a cell that must exceed this one loses every value up to
this cell's smallest; a cell that must stay below it loses every
value from this cell's largest up).  Those trims queue the
affected cells in turn, so bounds travel along inequality chains
and through rows and columns.  Whenever the queue drains, each
row and column is swept for hidden singles -- a value that fits
in only one cell of the unit settles that cell -- and any such
assignment restarts the queue, until a fixed point.  Only then
does search branch, on the open cell with the fewest values left
(most inequalities first on ties), trying its values smallest
first on a copy of the masks.  Deterministic, standard library
only.
"""

import os
import sys

# Peers (same row or column) and units per grid size, built once.
_PEERS = {}
_UNITS = {}


def _peers(n):
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c]
                    + [rr * n + c for rr in range(n) if rr != r]))
        _PEERS[n] = peers
        _UNITS[n] = (
            [tuple(r * n + c for c in range(n)) for r in range(n)]
            + [tuple(r * n + c for r in range(n)) for c in range(n)])
    return peers


def solve(n, givens, less, greater):
    """Return the solved grid as a flat list of values 1..n.

    givens is a flat list (0 = empty); less[i] holds the cells that
    must be greater than cell i, greater[i] the cells that must be
    smaller.  The puzzle is assumed to have exactly one solution.
    """
    peers = _peers(n)
    units = _UNITS[n]
    full = (1 << n) - 1
    dom = [full if g == 0 else 1 << (g - 1) for g in givens]
    # Tie-break degree: inequalities first, they prune hardest.
    degree = [len(less[i]) + len(greater[i]) for i in range(n * n)]

    def propagate(dom, queue):
        inq = bytearray(n * n)
        for i in queue:
            inq[i] = 1
        while True:
            while queue:
                i = queue.pop()
                inq[i] = 0
                d = dom[i]
                if d & (d - 1) == 0:
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            nd = pd ^ d
                            if nd == 0:
                                return False
                            dom[p] = nd
                            if not inq[p]:
                                inq[p] = 1
                                queue.append(p)
                # Cells above i lose values <= min(i); cells below
                # i lose values >= max(i).  Values <= v are the
                # low v bits; values < v are the low v-1 bits.
                keep = ~((1 << (d & -d).bit_length()) - 1)
                for j in less[i]:
                    jd = dom[j]
                    nd = jd & keep
                    if nd != jd:
                        if nd == 0:
                            return False
                        dom[j] = nd
                        if not inq[j]:
                            inq[j] = 1
                            queue.append(j)
                keep = (1 << (d.bit_length() - 1)) - 1
                for j in greater[i]:
                    jd = dom[j]
                    nd = jd & keep
                    if nd != jd:
                        if nd == 0:
                            return False
                        dom[j] = nd
                        if not inq[j]:
                            inq[j] = 1
                            queue.append(j)
            # Hidden singles: a value fitting one cell of a row or
            # column settles it; assignments restart the queue.
            assigned = False
            for unit in units:
                once = twice = 0
                for i in unit:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                if once != full:
                    return False
                hidden = once & ~twice
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for i in unit:
                        if dom[i] & bit:
                            if dom[i] != bit:
                                dom[i] = bit
                                if not inq[i]:
                                    inq[i] = 1
                                    queue.append(i)
                                assigned = True
                            break
            if not assigned:
                return True

    def search(dom):
        # Branch on the open cell with fewest values (MRV); ties go
        # to the cell in the most inequalities, then lowest index.
        best = -1
        best_key = None
        for i, d in enumerate(dom):
            c = d.bit_count()
            if c > 1:
                key = (c, -degree[i], i)
                if best_key is None or key < best_key:
                    best_key = key
                    best = i
                    if c == 2 and degree[i] >= 4:
                        break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            if propagate(child, [best]):
                solved = search(child)
                if solved is not None:
                    return solved
        return None

    if not propagate(dom, list(range(n * n))):
        return [0] * (n * n)  # unreachable on valid puzzles
    solved = search(dom)
    return [d.bit_length() for d in solved]


def run(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out = []
    for _ in range(nums[0]):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        less = [[] for _ in range(m)]
        greater = [[] for _ in range(m)]
        for _ in range(k):
            a = nums[pos] * n + nums[pos + 1]
            b = nums[pos + 2] * n + nums[pos + 3]
            pos += 4
            less[a].append(b)
            greater[b].append(a)
        grid = solve(n, givens, less, greater)
        for r in range(n):
            out.append(" ".join(map(str, grid[r * n:(r + 1) * n])))
    return "\n".join(out) + "\n"


def main():
    data = None
    out_path = None
    try:
        names = [name for name in os.listdir("/input")
                 if name.endswith(".in")]
        if names:
            name = sorted(names)[0]
            with open("/input/" + name, "rb") as fh:
                data = fh.read()
            out_path = "/output/" + name[:-3] + ".out"
    except OSError:
        data = None
    if data is None:
        data = sys.stdin.buffer.read()
    text = run(data)
    if out_path is not None:
        os.makedirs("/output", exist_ok=True)
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
