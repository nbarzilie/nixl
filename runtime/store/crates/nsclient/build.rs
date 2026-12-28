// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

fn main() {
    println!("cargo::rerun-if-changed=build.rs");
    println!("cargo::rustc-check-cfg=cfg(nixl_build_info)");

    // Cargo features are crate-local. Only the in-tree nixl-sys advertises
    // BuildInfo through its links metadata when the workspace opts in.
    if std::env::var("DEP_NIXL_BUILD_INFO").as_deref() == Ok("1") {
        println!("cargo::rustc-cfg=nixl_build_info");
    }
}
