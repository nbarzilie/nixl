#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Add the staged Store artifacts to a Meson backend wheel before auditwheel repair."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from wheel_add_ucx_plugins import create_wheel, extract_wheel


def write_build_info(header: Path, package: Path) -> None:
    """Record the staged native installation used to compile NSClient."""
    contents = header.read_text(encoding="utf-8")
    lines = []
    for key in ("NIXL_VERSION", "NIXL_GIT_HASH"):
        match = re.search(rf'^#define {key} "([^"]+)"$', contents, re.MULTILINE)
        if not match:
            raise ValueError(f"Missing {key} in {header}")
        lines.append(f"{key} = {match[1]!r}\n")
    (package / "_build_info.py").write_text("".join(lines), encoding="utf-8")


def add_store(wheel: Path, artifacts: Path, root: Path) -> None:
    backend, _, python, abi, platform = wheel.name.split("-")
    (bindings,) = artifacts.glob("nixl_store-*.whl")
    if bindings.name.split("-")[2:] != [python, abi, platform]:
        raise ValueError(f"Store wheel {bindings.name} does not match {wheel.name}")

    # Keep each backend self-contained. Only the meta wheel owns the CLI names.
    package = root / backend / "runtime" / "store"
    package.mkdir(parents=True)
    with zipfile.ZipFile(bindings) as archive:
        for name in archive.namelist():
            if name.startswith("nixl_store/") and not name.endswith("/"):
                relative = Path(name).relative_to("nixl_store")
                if ".." in relative.parts:
                    raise ValueError(f"Invalid Store package path: {name}")
                target = package / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))

    write_build_info(artifacts / "nixl_version.h", package)
    binaries = package / "bin"
    shutil.copytree(artifacts / "bin", binaries)

    # Resolve the same NIXL libraries as the backend without relying on the
    # native build prefix or LD_LIBRARY_PATH on the installation host.
    libs = root / f".{backend}.mesonpy.libs"
    (extension,) = package.glob("_native.*.so")
    for elf in (extension, binaries / "nixl-store-nsclient"):
        rpath = os.path.join("$ORIGIN", os.path.relpath(libs, elf.parent))
        subprocess.run(
            ["patchelf", "--force-rpath", "--set-rpath", rpath, elf], check=True
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    root = Path(extract_wheel(args.wheel))
    try:
        add_store(args.wheel, args.artifacts, root)
        create_wheel(args.wheel, root)
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main()
