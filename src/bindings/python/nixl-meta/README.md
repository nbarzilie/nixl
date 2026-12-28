# nixl

This is a *meta package*. The PyPI distribution installs the CUDA backend
package. Source builds install the backend they were built for unless built
with `-Drelease_wheel=true`.

```bash
pip install nixl
```

The `nixl[cu13]` extra is accepted for backwards compatibility but has no
additional effect.

For wheels built with `--build-nixl-store`, use `import nixl.runtime.store`.
This is the supported Store import path. Backend-specific package names are
private. The `nixl-store-manager` and `nixl-store-nsclient` commands run the
services bundled with the selected backend. On systems with multiple backends,
the launchers select without importing PyTorch, so a Python process that has
already loaded PyTorch may select a different backend.
