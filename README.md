# Futoshiki Blitz: Fastest Inequality Grid Solver

![make.fun bounty](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)
![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/jepijepi44-star/futoshiki-blitz-solver/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/jepijepi44-star/futoshiki-blitz-solver/reward.svg)

Entry for the make.fun bounty
[Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989).

`main.py` (Python 3.13, standard library only) reads a batch of up
to 32 Futoshiki puzzles (4x4 to 8x8) from the only file in
`/input/` and writes each solved grid to the matching file in
`/output/`, in input order. Run by hand with no `/input` file, it
reads the batch from stdin and writes the grids to stdout instead,
which is how the bounty's public sample check works.

## Approach

Each cell's possible values are kept as a bitmask, and deductions
are carried through empty cells with a work queue rather than by
rescanning the grid. When a cell's mask shrinks it is queued;
processing it removes a settled value from its row and column and
pushes every inequality's bound across: a cell that must exceed
this one loses all values up to this cell's smallest, and a cell
that must stay below it loses all values from this cell's largest
up. Those trims queue the affected cells in turn, so bounds travel
along inequality chains and through rows and columns. Whenever the
queue drains, each row and column is swept for hidden singles — a
value that fits in only one cell of the unit settles that cell —
and any such assignment restarts the queue, until a fixed point.
Only then does search branch, on the open cell with the
fewest values left (most inequalities first on ties), trying its
values smallest first on a copy of the masks. The output is
deterministic.

## License

MIT — see [LICENSE](LICENSE).
