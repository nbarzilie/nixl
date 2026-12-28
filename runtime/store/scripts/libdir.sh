# shellcheck shell=bash
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

libdir_for() {
    local dir multiarch
    multiarch=$(gcc -print-multiarch 2>/dev/null) || multiarch=
    for dir in "$1/lib/${multiarch:-$(uname -m)-linux-gnu}" "$1/lib" "$1/lib64"; do
        if [[ -f "$dir/$2" ]]; then
            echo "$dir"
            return
        fi
    done
    echo "Missing $2 under $1" >&2
    return 1
}
