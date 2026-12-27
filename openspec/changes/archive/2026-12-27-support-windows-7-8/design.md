# Design

## Context

See `proposal.md` for motivation and `specs/windows-compatibility/spec.md` for the
behavioral contract. The current Windows installer is built on `windows-latest` with
Python 3.14 and Inno Setup `MinVersion=10.0`. Python 3.9+ dropped Windows 7, and Python
3.12 raised the baseline to Windows 10. PyInstaller 6.x bootloaders target Windows 8+,
and Pillow 11 dropped Python 3.8. A Windows 7/8-compatible build therefore needs a
separate Python 3.8.10 toolchain, while the modern build should keep Python 3.14.

The codebase uses `list[...]`/`tuple[...]`/`dict[...]` annotations in a few modules
(`positioning.py`, `settings_store.py`, `ui.py`) without `from __future__ import
annotations`, and `pyproject.toml` declares `requires-python = ">=3.9"`.

## Goals / Non-Goals

**Goals:**

- One source tree that runs on Python 3.8 and on Python 3.14.
- Two Windows installers: a modern 64-bit build for Windows 10/11 and a legacy 32-bit
  build for Windows 7 SP1, 8, and 8.1 that also runs on 64-bit legacy Windows.
- Update checks point each Windows generation at its own installer.
- CI builds and tests both Windows variants and publishes both in each release.

**Non-Goals:**

- Signed installers or notarization.
- Guaranteeing Windows 7 without SP1 or without the Universal C Runtime update.
- Supporting Windows XP/Vista or pre-SP1 Windows 7.
- Backporting new features to older already-published releases.
- Upgrading the Windows 10/11 build away from Python 3.14.

## Decisions

### 1. Two Windows installers instead of one Python 3.8 build for all Windows

Keep the modern `windows-setup.exe` built with Python 3.14 x64 for Windows 10/11, and
add `windows7-setup.exe` built with Python 3.8.10 x86 for Windows 7/8/8.1.

- A single Python 3.8 build would run on all four generations, but it would force
  Windows 10/11 users onto an end-of-life interpreter, an old Tk, and Pillow 10.x.
- Shipping the legacy build as 32-bit covers both 32-bit and 64-bit Windows 7/8 with one
  installer and matches the available Pillow 10.4.0 `win32` wheel and tkinterdnd2
  `win-x86` binaries. A 64-bit-only legacy build would exclude 32-bit Windows 7 users.

### 2. Legacy toolchain pinned to Python 3.8.10, Pillow 10.4.0, PyInstaller 5.13.1

- Python 3.8.10 is the last CPython release with official Windows installers and the
  last line supporting Windows 7 SP1; `actions/setup-python` has it cached for both x86
  and x64 on `windows-latest`.
- Pillow 10.4.0 is the last release with Python 3.8 support; the dependency metadata
  pins `Pillow>=10.0.0,<11` on Python <3.9 and stays open-ended on newer Pythons.
- PyInstaller 5.13.1 is the last 5.x release (CVE-2023-49797 fixed) whose bootloader
  still runs on Windows 7; PyInstaller 6.x requires Windows 8+.
- `tkinterdnd2` ships `win-x86` tkdnd binaries, and `screeninfo` is pure Python, so
  both optional features stay enabled in the legacy build.

### 3. Python 3.8 source compatibility via postponed annotations

Add `from __future__ import annotations` to modules that annotate with built-in
generics, lower `requires-python` to `>=3.8`, and let pip resolve the compatible
Pillow on Python 3.8 through environment markers. No runtime code needs Python 3.9+
APIs (verified by grep for `removeprefix`, `functools.cache`, `is_relative_to`,
`tomllib`, walrus/match patterns). The legacy CI job runs the full test suite under
Python 3.8.10 x86 to enforce this.

### 4. Legacy installer is a separate Inno Setup script

`packaging/windows/image-manipulator-legacy.iss` keeps the same AppId, shortcuts, and
uninstall behavior as the modern script, but sets `MinVersion=6.1sp1`,
`ArchitecturesAllowed=x86compatible x64compatible`, omits
`ArchitecturesInstallIn64BitMode` so the 32-bit app installs in 32-bit mode on x64, and
writes `ImageManipulator-<version>-windows7-setup.exe`. A separate script avoids
preprocessor conditionals around `[Setup]` directives and keeps each installer's
platform constraints explicit. The existing modern script keeps `MinVersion=10.0` and
`x64compatible`.

### 5. Update check detects the Windows generation by version number

`update_checker.py` reads `sys.getwindowsversion().major/minor` on Windows; major < 10
means legacy (Windows 7 = 6.1, 8 = 6.2, 8.1 = 6.3), while Windows 10 and 11 both report
major 10. Legacy picks assets whose name contains `windows7` before `setup`/`.msi`; modern
picks assets that do not contain `windows7`, preserving the existing preference for
`setup`/`.msi` and the fallback to the first matching Windows asset (e.g. a `.zip`).
When legacy is requested and no `windows7` asset exists, the release page is returned
rather than a modern installer that cannot run on Windows 7/8. The version is injectable
for tests; the public `pick_download_url` / `parse_latest_release` signatures only gain
optional keyword arguments.

### 6. CI adds a dedicated legacy Windows job

The existing matrix job stays unchanged (Python 3.14) and builds the modern Windows
installer. A new `windows-legacy` job on `windows-latest` uses Python 3.8.10 x86, runs
the tests with `--no-cov`, installs PyInstaller 5.13.1, builds
`ImageManipulator-windows7.exe`, compiles the legacy `.iss`, and uploads the artifact
`ImageManipulator-Windows7`. The `release` job depends on both jobs and adds the
`artifacts/ImageManipulator-Windows7/*setup.exe` glob.

## Risks / Trade-offs

- **Python 3.8 is end-of-life (Oct 2024)** → accepted for the legacy installer only;
  Windows 10/11 users stay on Python 3.14. Document that Windows 7/8 itself is EOL.
- **CI cannot run Windows 7/8 to verify the legacy binary end to end** → the legacy job
  verifies the build and runs the full test suite on Python 3.8 x86; PyInstaller 5.13.1
  is the last 5.x bootloader known to run on Windows 7. Document this as best-effort for
  Windows 7 and unsupported by PyInstaller upstream.
- **Windows 7 needs KB2533623 and the Universal C Runtime (KB2999226)** → document both
  prerequisites in README; the legacy installer targets Windows 7 SP1 and later.
- **32-bit legacy build has a smaller address space** → acceptable for a batch image
  tool; modern Windows 10/11 users get the 64-bit build.
- **An older release without `windows7-setup.exe` is the latest** → Windows 7/8 users get
  the release page fallback instead of a broken modern installer.
- **PyInstaller 5.13.1 on the current `windows-latest` image** → the job pins the toolchain
  and is isolated from the modern build; if the hosted image drops Python 3.8, the job
  will need a self-hosted/older runner.

## Migration Plan

1. Update source, tests, packaging, CI, and docs on the feature branch.
2. Merge to `master`; the push runs the modern matrix and the legacy Windows job.
3. Tag `v1.13.0`; the release job publishes `.deb`, `.rpm`, modern `setup.exe`, legacy
   `windows7-setup.exe`, and `.dmg`.
4. Existing Windows 10/11 users keep the modern installer; Windows 7/8 users download
   `windows7-setup.exe`. No settings migration is required.
