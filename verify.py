"""Verify a complete sorting network with unrestricted binary inputs."""

import argparse
import json
from pathlib import Path
import sys

from pysat.solvers import Solver


def read_network(path, width=100):
    data = json.loads(path.read_text())
    n, size, depth = (data[key] for key in ("N", "L", "D"))
    if any(type(value) is not int for value in (n, size, depth)) or n != width or n < 2:
        raise ValueError(f"expected integer N, L, D metadata and N = {width} >= 2")
    gates = data["nw"]
    if not isinstance(gates, list) or len(gates) != size:
        raise ValueError("L does not match the comparator list length")
    layers = [0] * n
    for number, gate in enumerate(gates, 1):
        if (not isinstance(gate, list) or len(gate) != 2
                or any(type(wire) is not int for wire in gate)):
            raise ValueError(f"gate {number} must contain two integer indices")
        i, j = gate
        if not 0 <= i < j < n:
            raise ValueError(f"gate {number} must satisfy 0 <= i < j < {n}")
        layers[i] = layers[j] = max(layers[i], layers[j]) + 1
    if max(layers) != depth:
        raise ValueError(f"D = {depth} differs from comparator depth {max(layers)}")
    return n, gates, depth


def encode(n, gates):
    # Equalities low = a AND b and high = a OR b create two fresh
    # variables per gate. Each input variable can be either 0 or 1.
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
    witnesses = []
    for a, b in zip(wires, wires[1:]):
        last += 1
        clauses.extend(([-last, a], [-last, -b]))
        witnesses.append(last)
    clauses.append(witnesses)
    return clauses


def check(path, width=100):
    n, gates, depth = read_network(path, width)
    with Solver(name="cadical195", bootstrap_with=encode(n, gates)) as solver:
        if solver.solve():
            positive = {literal for literal in solver.get_model() if literal > 0}
            values = [int(i in positive) for i in range(1, n + 1)]
            input_bits = "".join(map(str, values))
            for i, j in gates:
                if values[i] > values[j]:
                    values[i], values[j] = values[j], values[i]
            try:
                inversion = next(i for i, (a, b) in enumerate(zip(values, values[1:])) if a > b)
            except StopIteration:
                raise ValueError("SAT model does not reproduce an inversion") from None
            raise ValueError(f"SAT, output inversion at wires {inversion} and {inversion + 1}, "
                             f"input {input_bits}")
    print(f"{path}: {n} wires, {len(gates)} gates, depth {depth}, inversion formula UNSAT")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", type=Path, nargs="*")
    parser.add_argument("--width", type=int, default=100)
    args = parser.parse_args()
    paths = args.network or sorted(Path(__file__).with_name("results").glob(f"Sort_{args.width}_*.json"))
    if not paths:
        parser.error("no networks found")
    failed = False
    for path in paths:
        try:
            check(path, args.width)
        except (KeyError, OSError, TypeError, ValueError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
