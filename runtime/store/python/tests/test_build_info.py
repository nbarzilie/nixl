# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Backend version checks with the standalone Store package and fake wheel metadata."""

import sys
from types import ModuleType

import pytest
from nixl_store import _compat


@pytest.fixture
def backend(monkeypatch):
    runtime = ModuleType("nixl.runtime")
    runtime._pkg = ModuleType("nixl_cu13")
    monkeypatch.setitem(sys.modules, runtime.__name__, runtime)
    for package in ("nixl", "nixl_cu13"):
        info = ModuleType(f"{package}.runtime.store._build_info")
        info.NIXL_VERSION = "1.6.0"
        info.NIXL_GIT_HASH = "1234abcd"
        monkeypatch.setitem(sys.modules, info.__name__, info)


@pytest.mark.parametrize("version", ["1.6.0", "1.6.0.dev42", "1.6.0+build.68"])
def test_checks_selected_backend(backend, monkeypatch, version):
    def installed(name):
        assert name == "nixl_cu13"
        return version

    monkeypatch.setattr(_compat.metadata, "version", installed)
    _compat.check_backend("nixl.runtime.store")
    _compat.check_backend("nixl_cu13.runtime.store")


@pytest.mark.parametrize("version", ["1.5.0", "1.6.01", "1.7.0.dev42"])
def test_rejects_mismatched_backend(backend, monkeypatch, version):
    monkeypatch.setattr(_compat.metadata, "version", lambda name: version)
    with pytest.raises(ImportError) as exc:
        _compat.check_backend("nixl.runtime.store")
    assert "1.6.0 (git 1234abcd)" in str(exc.value) and version in str(exc.value)


def test_omits_unknown_revision(backend, monkeypatch):
    info = sys.modules["nixl.runtime.store._build_info"]
    monkeypatch.setattr(info, "NIXL_GIT_HASH", "unknown")
    monkeypatch.setattr(_compat.metadata, "version", lambda name: "1.5.0")
    with pytest.raises(ImportError, match="NIXL 1.6.0, but nixl_cu13 1.5.0"):
        _compat.check_backend("nixl.runtime.store")


def test_standalone_needs_no_backend(backend, monkeypatch):
    def missing(name):
        raise _compat.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(_compat.metadata, "version", missing)
    _compat.check_backend("nixl_store")
    with pytest.raises(ImportError, match="nixl_cu13"):
        _compat.check_backend("nixl.runtime.store")
