# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-FileCopyrightText: Copyright (c) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import importlib
import sys
from typing import TYPE_CHECKING

from nixl_meta_utils import select_backend

_pkg = importlib.import_module(select_backend())

submodules = ["_bindings", "_utils", "logging", "_api"]
for sub_name in submodules:
    # Import submodule from actual wheel
    module = importlib.import_module(f"{_pkg.__name__}.{sub_name}")
    # Make it accessible as nixl._api, nixl._utils, nixl.logging
    sys.modules[f"nixl.{sub_name}"] = module
    # Also add the submodule itself to the nixl namespace
    setattr(sys.modules[__name__], sub_name, module)

    # Expose all symbols from the submodule under the nixl namespace
    for attr in dir(module):
        if not attr.startswith("_"):
            setattr(sys.modules[__name__], attr, getattr(module, attr))

if TYPE_CHECKING:
    from nixl import logging  # noqa: F401
    from nixl._api import (  # type: ignore[attr-defined]  # noqa: F401
        DEFAULT_COMM_PORT,
        nixl_agent,
        nixl_agent_config,
        nixl_backend_handle,
        nixl_completion_monitor,
        nixl_notification_monitor,
        nixl_prepped_dlist_handle,
        nixl_thread_sync_t,
        nixl_xfer_handle,
    )
