"""Download verified portable tools, then extract them under the chosen directory."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import tarfile
import time
import zipfile

PACKAGES = [
    dict(name="ghidra", filename="ghidra_12.1.4_PUBLIC_20260921.zip",
         directory="ghidra_12.1.4_PUBLIC",
         url="https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.1.4_build/ghidra_12.1.4_PUBLIC_20260921.zip",
         sha256="ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db"),
    dict(name="jdk", filename="OpenJDK21U-jdk_x64_linux_hotspot_21.0.12.1_1.tar.gz",
         directory="jdk-21.0.12.1+1",
         url="https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.12.1%2B1/OpenJDK21U-jdk_x64_linux_hotspot_21.0.12.1_1.tar.gz",
         sha256="ce79869e1307ed8ee1e2baa86a412b1eb5b75d10a01006d788a6f968bcfaee94"),
    dict(name="node", filename="node-v24.18.1-linux-x64.tar.xz",
         directory="node-v24.18.1-linux-x64",
         url="https://nodejs.org/dist/v24.18.1/node-v24.18.1-linux-x64.tar.xz",
         sha256="d6c664df3f3f61458e8c277585571328522d705166723a7c7823a9253a4d15a0"),
]


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(package: dict, directory: Path) -> None:
    import requests
    target = directory / package["filename"]
    if target.exists():
        if sha256(target) != package["sha256"]:
            raise RuntimeError(f"Checksum mismatch for existing {target}; preserve for inspection")
        print(f"Verified existing {package['name']}", flush=True)
        return
    partial = target.with_suffix(target.suffix + ".part")
    for attempt in range(4):
        try:
            offset = partial.stat().st_size if partial.exists() else 0
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            with requests.get(package["url"], headers=headers, stream=True, timeout=(30, 90)) as response:
                response.raise_for_status()
                if response.status_code != 206:
                    offset = 0
                total = offset + int(response.headers.get("Content-Length", 0))
                count, updated = offset, time.monotonic()
                with partial.open("ab" if offset else "wb") as stream:
                    for chunk in response.iter_content(1024 * 1024):
                        stream.write(chunk)
                        count += len(chunk)
                        if time.monotonic() - updated > 15:
                            print(f"{package['name']}: {count / 1e6:.1f}/{total / 1e6:.1f} MB", flush=True)
                            updated = time.monotonic()
            if sha256(partial) != package["sha256"]:
                raise RuntimeError(f"Checksum mismatch: {partial}")
            partial.rename(target)
            print(f"Downloaded and SHA-256 verified {package['name']}: {target.stat().st_size} bytes", flush=True)
            return
        except requests.RequestException as error:
            if attempt == 3:
                raise
            print(f"Retrying {package['name']}: {type(error).__name__}", flush=True)
            time.sleep(2)


def extract(package: dict, root: Path, resume: bool = False) -> None:
    archive = root / "downloads" / package["filename"]
    if sha256(archive) != package["sha256"]:
        raise RuntimeError(f"Checksum mismatch: {archive}")
    destination = root / package["directory"]
    marker = root / (package["name"] + ".verified.json")
    if marker.exists() and destination.is_dir():
        print(f"Reusing verified {destination}", flush=True)
        return
    if destination.exists() and not resume:
        raise RuntimeError(f"Unmarked destination exists: {destination}")
    print(f"Extracting {package['name']}", flush=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as bundle:
            for item in bundle.infolist():
                path = (root / item.filename).resolve()
                if not path.is_relative_to(root.resolve()):
                    raise RuntimeError("Archive path outside selected directory")
                bundle.extract(item, root)
                mode = item.external_attr >> 16
                if mode and not item.is_dir() and os.name == "posix":
                    os.chmod(path, mode & 0o777)
    else:
        with tarfile.open(archive) as bundle:
            members = None
            if package["name"] == "node":
                # REA is already installed; only the Linux Node runtime is needed.
                members = [item for item in bundle.getmembers()
                           if item.name in {package["directory"] + suffix
                                            for suffix in ("/bin/node", "/LICENSE", "/README.md", "/CHANGELOG.md")}]
            bundle.extractall(root, members=members, filter="data")
    if not destination.is_dir():
        raise RuntimeError(f"Expected directory missing: {destination}")
    marker.write_text(json.dumps(dict(package, extraction_profile="runtime-only" if package["name"] == "node" else "complete"), indent=2) + "\n", encoding="utf-8")
    print(f"Ready: {destination}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["download", "extract"])
    parser.add_argument("root", type=Path)
    parser.add_argument("--package", choices=[p["name"] for p in PACKAGES])
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    downloads = root / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    if args.mode == "download":
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(download, package, downloads) for package in PACKAGES]
            for future in futures:
                future.result()
        (root / "downloads-manifest.json").write_text(json.dumps(PACKAGES, indent=2) + "\n", encoding="utf-8")
    else:
        for package in PACKAGES:
            if args.package is None or args.package == package["name"]:
                extract(package, root, resume=args.resume)


if __name__ == "__main__":
    main()
