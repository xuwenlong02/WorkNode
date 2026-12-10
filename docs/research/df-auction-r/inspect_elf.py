"""Offline binutils inventory. Run under Linux/WSL; never executes the target."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess


def run(args: list[str]) -> str:
    return subprocess.check_output(args, text=True, errors="replace")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    target = args.binary.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    metadata = run(["readelf", "-h", "-S", "-l", "-d", "-n", "-W", str(target)])
    (out / "elf-layout.txt").write_text(metadata, encoding="utf-8")
    symbols = run(["readelf", "--syms", "--wide", str(target)])
    (out / "symbols.txt").write_text(symbols, encoding="utf-8")
    functions = []
    seen = set()
    for line in symbols.splitlines():
        match = re.match(r"\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+FUNC\s+(\S+)\s+(\S+)\s+(\S+)\s+(.+)", line)
        if not match:
            continue
        address, size, binding, visibility, section, name = match.groups()
        key = (address, name)
        if section == "UND" or key in seen:
            continue
        seen.add(key)
        functions.append(dict(address="0x" + address, size=int(size), binding=binding,
                              visibility=visibility, section=section, symbol=name))
    functions.sort(key=lambda f: (int(f["address"], 16), f["symbol"]))
    demangled = subprocess.run(["c++filt"], input="\n".join(f["symbol"] for f in functions) + "\n",
                              text=True, capture_output=True, check=True).stdout.splitlines()
    for function, name in zip(functions, demangled, strict=True):
        function["name"] = name
    with (out / "functions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["address", "size", "binding", "visibility", "section", "symbol", "name"])
        writer.writeheader()
        writer.writerows(functions)
    print(f"Indexed {len(functions)} defined function symbols", flush=True)
    units = []
    current = None
    in_unit = False
    proc = subprocess.Popen(["readelf", "--debug-dump=info", str(target)], stdout=subprocess.PIPE,
                            text=True, errors="replace")
    assert proc.stdout is not None
    for line in proc.stdout:
        die = re.match(r"\s*<(\d+)><([0-9a-f]+)>:.*", line)
        if die:
            in_unit = die[1] == "0" and "DW_TAG_compile_unit" in line
            if in_unit:
                current = {"dwarf_offset": "0x" + die[2]}
                units.append(current)
        elif in_unit:
            attr = re.search(r"DW_AT_(name|comp_dir|producer|language)\s*:\s*(.*)", line)
            if attr and current is not None:
                current[attr[1]] = re.sub(r"^\(indirect string, offset: 0x[0-9a-f]+\):\s*", "", attr[2])
    if proc.wait() != 0:
        raise RuntimeError("DWARF inventory failed")
    (out / "compilation-units.json").write_text(json.dumps(units, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (out / "disassembly.asm").open("w", encoding="utf-8") as stream:
        subprocess.run(["objdump", "-d", "-C", "--no-show-raw-insn", str(target)], stdout=stream, check=True)
    summary = {
        "target": str(target), "sha256": digest, "size": target.stat().st_size,
        "producer": "GNU binutils through WSL (supplementary evidence; not REA)",
        "execution": False, "defined_function_symbols": len(functions),
        "distinct_function_addresses": len({f["address"] for f in functions}),
        "compilation_units": len(units),
        "auction_function_symbols": sum("auction" in f["name"].lower() for f in functions),
        "limitations": ["Assembly and symbol inventories are not decompiled pseudocode.",
                        "DWARF source paths do not imply original source file contents are embedded."]
    }
    (out / "static-summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
