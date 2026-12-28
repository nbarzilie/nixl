// SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

#include "nixl_version.h"

extern "C" nixl_build_info_t
nixl_get_build_info(void) {
    return {NIXL_VERSION, NIXL_GIT_HASH};
}
