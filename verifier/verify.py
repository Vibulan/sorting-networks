"""Verify sorting networks, optionally producing or checking LRAT certificates."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def read_network(path, width=None):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not {"N", "nw"} <= data.keys():
        raise ValueError("expected a JSON object with N and nw")
    n, gates = data["N"], data["nw"]
    if type(n) is not int or n < 1:
        raise ValueError("N must be a positive integer")
    if width is not None and n != width:
        raise ValueError(f"N = {n}, expected {width}")
    if not isinstance(gates, list):
        raise ValueError("nw must be a list of wire pairs")
    if "L" in data and (type(data["L"]) is not int or data["L"] != len(gates)):
        raise ValueError(f"L must match the comparator count ({len(gates)})")
    layers = [0] * n
    for number, gate in enumerate(gates, 1):
        if (not isinstance(gate, list) or len(gate) != 2
                or any(type(wire) is not int for wire in gate)):
            raise ValueError(f"gate {number} must contain two integer indices")
        i, j = gate
        if not 0 <= i < j < n:
            raise ValueError(f"gate {number} must satisfy 0 <= i < j < {n}")
        layers[i] = layers[j] = max(layers[i], layers[j]) + 1
    depth = max(layers)
    if "D" in data and (type(data["D"]) is not int or data["D"] != depth):
        raise ValueError(f"D must match the computed depth ({depth})")
    return n, gates, depth


def encode(n, gates):
    # Each comparator computes the AND and OR of its two input bits.
    wires = list(range(1, n + 1))
    last = n
    clauses = []
    for i, j in gates:
        a, b = wires[i], wires[j]
        low, high = last + 1, last + 2
        clauses.extend(([-low, a], [-low, b], [low, -a, -b],
                        [high, -a], [high, -b], [-high, a, b]))
        wires[i], wires[j] = low, high
        last = high
    # Require at least one adjacent output pair to be 1, 0.
    witnesses = []
    for a, b in zip(wires, wires[1:]):
        last += 1
        clauses.extend(([-last, a], [-last, -b]))
        witnesses.append(last)
    clauses.append(witnesses)
    return clauses


def solve(n, gates, clauses):
    from pysat.solvers import Solver

    with Solver(name="cadical195", bootstrap_with=clauses) as solver:
        if not solver.solve():
            return
        positive = {literal for literal in solver.get_model() if literal > 0}
    values = [int(i in positive) for i in range(1, n + 1)]
    input_bits = "".join(map(str, values))
    for i, j in gates:
        if values[i] > values[j]:
            values[i], values[j] = values[j], values[i]
    output_bits = "".join(map(str, values))
    i = output_bits.find("10")
    if i == -1:
        raise ValueError("SAT model does not reproduce an inversion")
    raise ValueError(f"SAT, input {input_bits} produces {output_bits}, "
                     f"inversion at wires {i} and {i + 1}")


def write_cnf(path, n, clauses):
    variables = max((abs(x) for clause in clauses for x in clause), default=n)
    with path.open("w", encoding="ascii", newline="\n") as stream:
        print("p cnf", variables, len(clauses), file=stream)
        for clause in clauses:
            print(*clause, 0, file=stream)


def run_unsat(*command):
    # Both tools reserve exit code 20 for a contradiction. In particular,
    # lrat-trim can exit 0 after checking an incomplete proof.
    result = subprocess.run(command, stdout=subprocess.DEVNULL)
    if result.returncode != 20:
        raise ValueError(f"{command[0]} did not establish UNSAT (exit {result.returncode})")


def certify(path, n, clauses, directory):
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    cnf = directory / (path.stem + ".cnf")
    proof = directory / (path.stem + ".lrat")
    for target in (cnf, proof):
        if target.exists():
            raise ValueError(f"{target} already exists, choose a new proof directory")
    with TemporaryDirectory(dir=directory) as tmp:
        formula = Path(tmp) / "input.cnf"
        trace = Path(tmp) / "proof.lrat"
        write_cnf(formula, n, clauses)
        run_unsat("cadical", "-q", "--lrat", "--no-binary", formula, trace)
        run_unsat("lrat-trim", "-q", formula, trace)
        # Publish only checked files and never overwrite existing artifacts.
        cnf.hardlink_to(formula)
        proof.hardlink_to(trace)
    return f"LRAT verified, wrote {cnf} and {proof}"


def check(path, width=None, proof_dir=None, check_dir=None):
    n, gates, depth = read_network(path, width)
    clauses = encode(n, gates)
    detail = ""
    if check_dir is not None:
        proof = check_dir.resolve() / (path.stem + ".lrat")
        # Reconstruct the formula from the supplied circuit, never trust a
        # separately supplied CNF to describe that same circuit.
        with TemporaryDirectory() as tmp:
            formula = Path(tmp).resolve() / "input.cnf"
            write_cnf(formula, n, clauses)
            run_unsat("lrat-trim", "-q", formula, proof)
        detail = f", LRAT verified from {proof}"
    else:
        solve(n, gates, clauses)
        if proof_dir is not None:
            detail = ", " + certify(path, n, clauses, proof_dir)
    print(f"{path}: {n} wires, {len(gates)} gates, depth {depth}, inversion formula UNSAT{detail}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", type=Path, nargs="*", help="JSON files with N and nw")
    parser.add_argument("--width", type=int,
                        help="require this width, or select bundled circuits (default 100)")
    proofs = parser.add_mutually_exclusive_group()
    proofs.add_argument("--proof-dir", type=Path, metavar="DIR",
                        help="write DIMACS CNF and LRAT files using cadical and lrat-trim")
    proofs.add_argument("--check-proof-dir", type=Path, metavar="DIR",
                        help="check saved LRAT files against the supplied circuits using lrat-trim")
    args = parser.parse_args()
    paths = args.network
    width = args.width
    if not paths:
        if width is None:
            width = 100
        results = Path(__file__).resolve().parents[1] / "results"
        paths = sorted(results.glob(f"Sort_{width}_*.json"))
    if not paths:
        parser.error("no networks found")
    failed = False
    for path in paths:
        try:
            check(path, width, args.proof_dir, args.check_proof_dir)
        except (ImportError, OSError, ValueError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
