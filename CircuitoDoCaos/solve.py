#!/usr/bin/env python3
import argparse
from pathlib import Path


DEFAULT_NETLIST = Path(__file__).resolve().parent.parent / "cofre.netlist"


def parse_netlist(path):
    gates = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue

        parts = line.split()
        gate_type = parts[0]
        if gate_type == "NOT" and len(parts) == 3:
            gates.append((gate_type, parts[1], parts[2], None))
        elif gate_type in {"AND", "OR", "XOR"} and len(parts) == 4:
            gates.append((gate_type, parts[1], parts[2], parts[3]))
        else:
            raise ValueError(f"linha invalida no netlist: {line}")
    return gates


def evaluate(gates, value):
    wires = {f"A{bit}": (value >> bit) & 1 for bit in range(8)}

    for gate_type, output, left, right in gates:
        if gate_type == "NOT":
            wires[output] = wires[left] ^ 1
        elif gate_type == "AND":
            wires[output] = wires[left] & wires[right]
        elif gate_type == "OR":
            wires[output] = wires[left] | wires[right]
        elif gate_type == "XOR":
            wires[output] = wires[left] ^ wires[right]

    return wires["LED"]


def main():
    parser = argparse.ArgumentParser(description="Bruteforca o byte que acende o LED do cofre.")
    parser.add_argument("netlist", type=Path, nargs="?", default=DEFAULT_NETLIST)
    args = parser.parse_args()

    gates = parse_netlist(args.netlist)
    matches = [value for value in range(256) if evaluate(gates, value) == 1]

    if len(matches) != 1:
        raise SystemExit(f"esperava uma combinacao, encontrei {len(matches)}: {matches}")

    value = matches[0]
    bits = format(value, "08b")
    print(f"byte decimal: {value}")
    print(f"byte hex: 0x{value:02x}")
    print(f"bits A7..A0: {bits}")
    print(f"ascii: {chr(value)!r}")
    print(f"flag: donotecho{{0x{value:02x}}}")


if __name__ == "__main__":
    main()
