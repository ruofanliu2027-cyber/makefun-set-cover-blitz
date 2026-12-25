[![make.fun](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/c/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/ruofanliu2027-cyber/makefun-set-cover-blitz/rank.svg)](https://make.fun/c/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/ruofanliu2027-cyber/makefun-set-cover-blitz/reward.svg)](https://make.fun/c/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

# Set Cover Blitz

Exact minimum set cover in pure Python (standard library only), built for
least CPU time. `main.py` reads the single batch file in `/input` and writes
one answer per instance to the matching file in `/output`: the exact minimum
number of subsets covering the universe, or `-1` when some element is in no
subset.

## Method

All sets are Python int bitmasks. Per instance:

- empty, duplicate and dominated subsets are dropped;
- essential subsets (an element in only one subset) are taken, and redundant
  elements (covered whenever some other element is) are dropped, repeatedly;
- a greedy cover gives an upper bound;
- lower bounds come from the largest subset sizes (k subsets cover at most
  the sum of the k largest sizes) and from a packing of pairwise
  incompatible elements (no two share a subset, so each needs its own);
- when the bounds do not meet, a depth-first decision search
  ("coverable with k subsets?") runs for k = lower bound, lower bound + 1,
  ... up to upper bound - 1. It branches on the uncovered element contained
  in the fewest subsets, tries that element's covering subsets largest
  first, skips any covering too few new elements to still reach a k-cover,
  prunes every node with the packing and largest-sizes bounds, and memoizes
  masks already shown uncoverable with k subsets.

Input parsing is a single `map(int, data.split())`; the only import is `os`.
Output is deterministic.

## License

MIT — see `LICENSE`.
