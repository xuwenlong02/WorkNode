"""Export all provider-enumerated internal functions through a private REA MCP session.

Run under WSL with the verified portable toolchain. This performs static analysis;
it never executes the supplied executable. Output is decompiler pseudocode.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time


def save_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Rea:
    def __init__(self, node: Path, cli: Path, env: dict, log: Path):
        self.log = log.open("w", encoding="utf-8")
        self.process = subprocess.Popen([str(node), str(cli), "mcp"], env=env,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.log, text=True, encoding="utf-8", bufsize=1)
        self.messages = queue.Queue()
        self.serial = 0
        def reader():
            try:
                for line in self.process.stdout:
                    self.messages.put(json.loads(line))
            except Exception as error:
                self.messages.put(error)
            finally:
                self.messages.put(EOFError("REA MCP stdout closed"))
        threading.Thread(target=reader, daemon=True).start()
        self.request("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                        clientInfo=dict(name="df-auction-export", version="1")))
        self.notify("notifications/initialized", {})

    def notify(self, method, params):
        self.process.stdin.write(json.dumps(dict(jsonrpc="2.0", method=method, params=params)) + "\n")
        self.process.stdin.flush()

    def request(self, method, params, timeout=120):
        self.serial += 1
        request_id = self.serial
        self.process.stdin.write(json.dumps(dict(jsonrpc="2.0", id=request_id, method=method, params=params)) + "\n")
        self.process.stdin.flush()
        deadline = time.monotonic() + timeout
        updated = time.monotonic()
        while True:
            try:
                message = self.messages.get(timeout=min(20, max(0.1, deadline - time.monotonic())))
            except queue.Empty:
                if time.monotonic() > deadline:
                    raise TimeoutError(f"REA call timed out: {method}")
                if time.monotonic() - updated > 18:
                    print(f"Waiting for {params.get('name', method)} ({round(timeout - (deadline - time.monotonic()))}s)", flush=True)
                    updated = time.monotonic()
                continue
            if isinstance(message, Exception):
                raise message
            if message.get("id") != request_id:
                continue
            if "error" in message:
                raise RuntimeError(json.dumps(message["error"]))
            return message["result"]

    def call(self, name, arguments, timeout=120):
        result = self.request("tools/call", dict(name=name, arguments=arguments), timeout)
        if result.get("isError"):
            raise RuntimeError(json.dumps(result, ensure_ascii=False))
        if "structuredContent" in result:
            return result["structuredContent"]
        for block in result.get("content", []):
            if block.get("type") == "text":
                return json.loads(block["text"])
        raise RuntimeError(f"REA returned no structured data for {name}")

    def stop(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=10)
        self.log.close()


def source_locations(binary: Path, addresses: list[str]) -> dict[str, str]:
    response = subprocess.run(["addr2line", "-e", str(binary)], input="\n".join(addresses) + "\n",
                              capture_output=True, text=True, check=True)
    return dict(zip(addresses, response.stdout.splitlines(), strict=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tools", type=Path, default=Path("/mnt/e/tools/rea-linux"))
    parser.add_argument("--rea-cli", type=Path,
                        default=Path("/mnt/c/Users/myxua/AppData/Roaming/npm/node_modules/rea-agents/scripts/rea.mjs"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    binary, out, root = args.binary.resolve(), args.output.resolve(), args.tools.resolve()
    out.mkdir(parents=True, exist_ok=True)
    toolchain = dict(node=root / "node-v24.18.1-linux-x64/bin/node",
                     java=root / "jdk-21.0.12.1+1",
                     ghidra=root / "ghidra_12.1.4_PUBLIC")
    env = dict(os.environ)
    env.update(GHIDRA_INSTALL_DIR=str(toolchain["ghidra"]), JAVA_HOME=str(toolchain["java"]),
               REA_ANALYSIS_PROVIDER="ghidra", REA_GHIDRA_STARTUP_TIMEOUT_MS="900000",
               REA_MCP_MAX_RESPONSE_BYTES="67108864", REA_LOG_LEVEL="info",
               XDG_CONFIG_HOME=str(root / "runtime-config"),
               PATH=f"{toolchain['node'].parent}:{toolchain['java'] / 'bin'}:" + env["PATH"])
    client = Rea(toolchain["node"], args.rea_cli.resolve(), env, out / "rea-server.log")
    opened = False
    started = time.monotonic()
    try:
        identity = client.call("open_binary", dict(path=str(binary), provider_id="ghidra"))
        opened = True
        save_json(out / "target.json", identity)
        overview = client.call("binary_overview", {}, timeout=930)
        save_json(out / "overview-evidence.json", overview)
        print("REA overview: " + json.dumps({key: overview["normalized_result"].get(key)
                                             for key in ("document", "image_base", "procedure_count", "string_count", "segment_count")}), flush=True)
        inventory = client.call("list_procedures", {})
        save_json(out / "procedure-inventory-evidence.json", inventory)
        functions = [function for function in inventory["normalized_result"]
                     if not function.get("procedure", {}).get("external", False)]
        functions.sort(key=lambda f: int(f["address"], 16))
        sources = source_locations(binary, [f["address"] for f in functions])
        # Prioritize main and auction operations so useful business logic is retained early.
        functions.sort(key=lambda f: (0 if f["value"] == "main" else
                                     1 if "Auction" in f["value"] else 2, int(f["address"], 16)))
        selected = functions if args.limit is None else functions[:args.limit]
        previous = {}
        checkpoint = out / "function-evidence.jsonl"
        if checkpoint.exists():
            with checkpoint.open(encoding="utf-8") as stream:
                for line in stream:
                    row = json.loads(line)
                    previous[row["address"]] = row
        with checkpoint.open("a", encoding="utf-8", buffering=1) as stream:
            for index, function in enumerate(selected):
                address = function["address"]
                if address in previous:
                    continue
                try:
                    evidence = client.call("procedure_pseudo_code", dict(procedure=address), timeout=180)
                except RuntimeError as error:
                    if client.process.poll() is not None:
                        raise
                    row = dict(address=address, name=function["value"], source=sources[address], error=str(error))
                else:
                    row = dict(address=address, name=function["value"], source=sources[address], evidence=evidence)
                previous[address] = row
                stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                if index == 0 or (index + 1) % 100 == 0 or index + 1 == len(selected):
                    completed = sum(isinstance(r.get("evidence", {}).get("normalized_result"), str) for r in previous.values())
                    progress = dict(processed=index + 1, selected=len(selected), successful=completed,
                                    elapsed_seconds=round(time.monotonic() - started, 1), current=function["value"])
                    save_json(out / "progress.json", progress)
                    print(json.dumps(progress, ensure_ascii=False), flush=True)
        # Generate deterministic readable artifacts from exact returned REA evidence.
        modules = out / "modules"
        modules.mkdir(exist_ok=True)
        banner = ("/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.\n"
                  f" * Target SHA-256: {identity['result']['sha256']}\n"
                  " * Each function cites its retained REA Evidence ID.\n */\n\n")
        handles = {}
        module_lines = {}
        rows = []
        combined_line = banner.count("\n") + 1
        with (out / "df_auction_r.cpp").open("w", encoding="utf-8") as combined:
            combined.write(banner)
            for row in sorted(previous.values(), key=lambda r: int(r["address"], 16)):
                evidence = row.get("evidence", {})
                pseudocode = evidence.get("normalized_result")
                source_file = re.sub(r":\d+(?:\s.*)?$", "", row["source"])
                basename = Path(source_file).name
                if Path(basename).suffix.lower() not in {".cpp", ".cc", ".c", ".cxx"}:
                    basename = "runtime_unknown.cpp" if source_file.startswith("??") else "library_templates.cpp"
                basename = re.sub(r"[^a-zA-Z0-9_.-]", "_", basename)
                if basename not in handles:
                    handles[basename] = (modules / basename).open("w", encoding="utf-8")
                    handles[basename].write(banner)
                    module_lines[basename] = banner.count("\n") + 1
                entry = dict(address=row["address"], name=row["name"], source=row["source"],
                             status="ok" if isinstance(pseudocode, str) and pseudocode.strip() else "unavailable",
                             evidence_id=evidence.get("evidence_id", ""),
                             module="modules/" + basename, module_line=module_lines[basename],
                             combined_line=combined_line, limitations=json.dumps(evidence.get("limitations", []), ensure_ascii=False))
                text = (f"// Address: {row['address']}\n// Name: {row['name']}\n// DWARF: {row['source']}\n"
                        f"// Evidence: {entry['evidence_id']}\n")
                text += (pseudocode.strip() + "\n\n") if entry["status"] == "ok" else "/* Pseudocode unavailable; inspect function-evidence.jsonl. */\n\n"
                combined.write(text)
                handles[basename].write(text)
                module_lines[basename] += text.count("\n")
                combined_line += text.count("\n")
                rows.append(entry)
        for handle in handles.values():
            handle.close()
        with (out / "functions.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        summary = dict(target=identity["result"], provider=overview["provider"],
                       analysis_profile=overview["analysis_profile"], overview_evidence_id=overview["evidence_id"],
                       inventory_evidence_id=inventory["evidence_id"],
                       provider_procedures=len(inventory["normalized_result"]), internal_procedures=len(functions),
                       selected=len(selected), pseudocode_available=sum(r["status"] == "ok" for r in rows),
                       pseudocode_unavailable=sum(r["status"] != "ok" for r in rows), modules=len(handles),
                       elapsed_seconds=round(time.monotonic() - started, 1), target_executed=False,
                       limitations=["Decompiler output is pseudocode, not original source or directly compilable C++.",
                                    "Static analysis does not establish runtime behavior.",
                                    "Coverage is bounded by the provider-enumerated procedures; unseen code remains unknown.",
                                    "External library function implementations are not part of this binary."])
        save_json(out / "summary.json", summary)
        print("DONE " + json.dumps(summary, ensure_ascii=False), flush=True)
        export = client.call("export_evidence_bundle", dict(path=str(out / "rea-native-evidence.json"), overwrite=True), timeout=180)
        print("Evidence bundle: " + json.dumps(export), flush=True)
    finally:
        try:
            if opened:
                result = client.call("close_binary", dict(snapshot_path=str(out / "analysis-snapshot.json"), overwrite=True), timeout=180)
                save_json(out / "close-result.json", result)
        finally:
            client.stop()


if __name__ == "__main__":
    main()
