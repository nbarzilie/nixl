# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""Check the selected backend only when Store ships inside a NIXL wheel."""

import re
from importlib import import_module, metadata


def check_backend(package: str) -> None:
    if not package.endswith(".runtime.store"):
        return

    backend = package.split(".", 1)[0]
    if backend == "nixl":
        # Reuse the dispatcher's selection, including when several backends exist.
        backend = import_module("nixl.runtime")._pkg.__name__
    build = import_module("._build_info", package)
    expected = build.NIXL_VERSION
    if build.NIXL_GIT_HASH and build.NIXL_GIT_HASH != "unknown":
        expected += f" (git {build.NIXL_GIT_HASH})"
    try:
        installed = metadata.version(backend)
    except metadata.PackageNotFoundError as exc:
        raise ImportError(
            f"NIXL Store requires {backend} {expected}, but its package metadata "
            "is missing. Reinstall NIXL."
        ) from exc

    # CI and nightly wheels can append a development or local build identifier.
    if not re.fullmatch(
        re.escape(build.NIXL_VERSION) + r"(?:\.dev[0-9]+)?(?:\+[a-z0-9.]+)?", installed
    ):
        raise ImportError(
            f"NIXL Store was built for NIXL {expected}, but {backend} "
            f"{installed} is installed. Reinstall matching NIXL wheels."
        )
