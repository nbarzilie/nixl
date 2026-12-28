#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

# Stage the two services and an intermediate Python wheel for the NIXL wheel builder.
if [[ $# != 3 ]]; then
    echo "Usage: $0 <NIXL install prefix> <Python with maturin> <new output directory>" >&2
    exit 2
fi
prefix=$(realpath -e -- "$1")
# Keep the venv interpreter path intact when changing into the Cargo workspace.
python=$(command -v -- "$2") || {
    echo "Python not found: $2" >&2
    exit 2
}
if [[ "$python" != /* ]]; then
    python="$PWD/$python"
fi
output=$(realpath -m -- "$3")
if [[ -e "$output" ]]; then
    echo "Store artifact directory already exists: $output" >&2
    exit 1
fi

# Reject an incomplete staging prefix even if pkg-config sees a system NIXL.
# shellcheck source-path=SCRIPTDIR
source "$(dirname "${BASH_SOURCE[0]}")/libdir.sh"
libdir=$(libdir_for "$prefix" libnixl.so)
header="$prefix/include/nixl_version.h"
if [[ ! -f "$header" ]]; then
    echo "Missing $header. Install the NIXL headers from this checkout." >&2
    exit 1
fi
for library in libnixl_build.so libnixl_common.so; do
    if [[ ! -f "$libdir/$library" ]]; then
        echo "Missing $library under $prefix" >&2
        exit 1
    fi
done
export NIXL_PREFIX="$prefix" NIXL_NO_STUBS_FALLBACK=1
export PKG_CONFIG_PATH="$libdir/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"

cd "$(dirname "${BASH_SOURCE[0]}")/.."
maturin_version=$(sed -n 's/^maturin==//p' python/requirements-dev.txt)
if [[ "$("$python" -m maturin --version)" != "maturin $maturin_version" ]]; then
    echo "The Store wheel build requires maturin==$maturin_version in $python" >&2
    exit 2
fi

# Cargo's environment flags replace .cargo/config.toml. Keep the Store's
# runtime invariant checks enabled for both services and the Python extension.
if [[ -v CARGO_ENCODED_RUSTFLAGS ]]; then
    # Cargo separates encoded arguments with ASCII unit separators.
    if [[ -n "$CARGO_ENCODED_RUSTFLAGS" ]]; then
        CARGO_ENCODED_RUSTFLAGS+=$'\x1f'
    fi
    CARGO_ENCODED_RUSTFLAGS+=$'--cfg=anodized_panic\x1f--cfg=anodized_print'
elif [[ -v RUSTFLAGS ]]; then
    export RUSTFLAGS="$RUSTFLAGS --cfg=anodized_panic --cfg=anodized_print"
fi

# The manylinux loop shares a fresh Cargo target only across interpreters
# for the same NIXL install. Standalone calls get their own isolated target.
parent=$(dirname "$output")
mkdir -p -- "$parent"
stage=$(mktemp -d -- "$parent/.store-build.XXXXXX")
trap 'rm -rf "$stage"' EXIT
export CARGO_TARGET_DIR="${NIXL_STORE_WHEEL_TARGET_DIR:-$stage/target}"
install -D -m 644 "$header" "$stage/artifacts/nixl_version.h"
cargo build --release --locked --bins -p nixl-store-manager -p nixl-store-nsclient
install -D -m 755 -t "$stage/artifacts/bin" \
    "$CARGO_TARGET_DIR/release/nixl-store-manager" \
    "$CARGO_TARGET_DIR/release/nixl-store-nsclient"

# The enclosing NIXL wheel gets the final manylinux repair.
export PYO3_PYTHON="$python"
"$python" -m maturin build --release --locked --compatibility linux \
    --interpreter "$python" --out "$stage/artifacts"
mv -T -- "$stage/artifacts" "$output"
