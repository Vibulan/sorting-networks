# Sorting network verifier

Run these commands from the `verifier/` folder with [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run creates a local environment using Python 3.10 or later and installs the dependencies pinned in [uv.lock](uv.lock).

```sh
uv run verify.py ../results/*.json
```

With no file arguments, `uv run verify.py` checks the two bundled 100-input networks. Use `uv run verify.py --width 96` to check the 96-input network. Run `uv run verify.py --help` for all options.

## Check your own network

Pass one or more JSON files to `verify.py`. The verifier reads the number of wires from each file, so widths can differ. For example, save this three-input sorter as `three.json` and run `uv run verify.py three.json`.

```json
{"N": 3, "nw": [[0, 1], [1, 2], [0, 1]]}
```

Only `N` and `nw` are required. Each comparator `[i, j]` must satisfy `0 <= i < j < N` and send the smaller value to wire `i`. The verifier computes the size and depth and checks any supplied `L` and `D` against them. Use `--width` with explicit paths to require a particular width.

Remove the last comparator to see a counterexample. The input `110` produces `101`, leaving wires 0 and 1 out of order. The command returns a nonzero exit status if any file fails.

## Generate and check LRAT certificates (optional)

For independently checkable evidence, install the standalone [CaDiCaL](https://github.com/arminbiere/cadical/tree/rel-2.1.3) and [LRAT-TRIM](https://github.com/arminbiere/lrat-trim) executables on your `PATH`. PySAT alone suffices for the ordinary checks above. We tested certificate generation with CaDiCaL 2.1.3 and LRAT-TRIM 0.2.1-rc3.

```sh
uv run verify.py --proof-dir proofs ../results/*.json
uv run verify.py --check-proof-dir proofs ../results/*.json
```

The first command runs the usual check, then asks CaDiCaL for a proof and checks it with LRAT-TRIM. It saves the exact Boolean formula in DIMACS format (`.cnf`) and the text certificate (`.lrat`) under each input file’s base name. Use distinct base names and a fresh directory to avoid overwriting earlier results.

The second command reconstructs the formula without calling the solver. It uses the JSON network to check the certificate, so readers don’t have to trust the supplied CNF. With Python 3.10 or later and `lrat-trim` installed, you can also run `python3 verify.py --check-proof-dir proofs ../results/*.json` without installing PySAT.

## Run the tests

```sh
uv run python -m unittest -v
```

The certificate test runs when both `cadical` and `lrat-trim` are on your `PATH`. All other tests use only the uv environment.
