#!/usr/bin/env python3

# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Check the installed Store API, command launchers and NSClient linkage."""

import platform
import subprocess
import sys
import sysconfig
from pathlib import Path


def main() -> None:
    import nixl.runtime.store as store

    site = Path(sysconfig.get_path("platlib")).resolve(strict=True)
    package = site / "nixl_cu13" / "runtime" / "store"
    if Path(store.__file__).resolve().parent != package:
        raise RuntimeError(f"Unexpected Store package: {store.__file__}")
    print(f"{platform.machine()} Python {platform.python_version()}: {store.Connector}")

    # Import the backend second to catch a second initialization of the PyO3 module.
    import nixl_cu13.runtime.store as backend_store

    if store._native is not backend_store._native:
        raise RuntimeError("Store imports loaded different native extensions")

    # Use the test interpreter's entry points, never a launcher from the builder.
    scripts = Path(sysconfig.get_path("scripts"))
    for service in ("nixl-store-manager", "nixl-store-nsclient"):
        subprocess.run([scripts / service, "--help"], check=True, timeout=30)

    # NSClient checks the loaded libnixl_common before parsing --version.
    subprocess.run(
        [scripts / "nixl-store-nsclient", "--version"], check=True, timeout=30
    )

    nsclient = package / "bin" / "nixl-store-nsclient"
    expected = site / ".nixl_cu13.mesonpy.libs" / "libnixl.so"
    plugin = expected.parent / "plugins" / "libplugin_UCX.so"
    if not plugin.is_file():
        raise RuntimeError(f"Missing bundled UCX plugin: {plugin}")
    deps = subprocess.check_output(["ldd", nsclient], text=True, timeout=30)
    for line in deps.splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[:2] == ["libnixl.so", "=>"]:
            if Path(fields[2]).resolve() == expected.resolve(strict=True):
                print(f"NSClient resolves libnixl.so from {expected}")
                return
    raise RuntimeError(f"NSClient did not resolve {expected}\n{deps}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
