# Tasks

## 1. Python 3.8 source and dependency compatibility

- [x] 1.1 Add `from __future__ import annotations` to `positioning.py`, `settings_store.py`, and `ui.py`, and lower `requires-python` in `pyproject.toml` to `>=3.8` with `Pillow>=10.0.0,<11; python_version < "3.9"` plus the modern Pillow requirement; mirror the markers in `requirements.txt` and add the Python 3.8 classifier; verify with `grep` for the future imports, `grep` for `requires-python`, and the full test suite on Python 3.14.
- [x] 1.2 Remove any Python 3.9+ runtime constructs from source and tests (audit with grep for `removeprefix`, `removesuffix`, `functools.cache`, `is_relative_to`, `tomllib`, and built-in generic annotations without postponed evaluation); verify by byte-compiling `src`, `tests`, `tools`, and `main.py` under a Python 3.8 interpreter or in the legacy CI job.

## 2. Update checker selects legacy asset on Windows 7/8

- [x] 2.1 Add `windows_platform_version()` and `is_legacy_windows(version=None)` to `update_checker.py`, add an optional `windows_version` parameter to `pick_download_url()` and `parse_latest_release()`, and choose `windows7` assets for legacy Windows, non-`windows7` assets on Windows 10/11, and the release page when the matching asset is missing; verify with tests in `tests/test_update_checker.py` covering Windows 7, 8, 8.1, 10, 11, legacy-missing fallback, and both assets present, plus `tests/test_coverage_180.py` branch coverage for auto-detection and a missing `getwindowsversion`.
- [x] 2.2 Add tests for `windows_platform_version()` on non-Windows and with a fake `sys.getwindowsversion`, and update existing download-selection tests so the coverage gate remains 100%; verify with `.venv/bin/python -m pytest -q`.

## 3. Legacy Windows installer

- [x] 3.1 Create `packaging/windows/image-manipulator-legacy.iss` based on the existing script with `MinVersion=6.1sp1`, `ArchitecturesAllowed=x86compatible x64compatible`, no `ArchitecturesInstallIn64BitMode`, and output `ImageManipulator-<version>-windows7-setup.exe`; verify the file contains those settings and the same AppId, shortcuts, and uninstall behavior as the modern script.
- [x] 3.2 Add a `windows-legacy` job to `.github/workflows/build.yml` with Python 3.8.10 x86, installation of `.[dev,dnd,multimonitor]`, tests with `--no-cov`, PyInstaller 5.13.1, the legacy one-file build, Inno Setup compile, and artifact upload `ImageManipulator-Windows7`; update the `release` job to depend on both build jobs and upload `artifacts/ImageManipulator-Windows7/*setup.exe`; verify the workflow YAML parses and the job steps match the packaging script.

## 4. Documentation and version

- [x] 4.1 Update `README.md` with the Windows 7 SP1/8/8.1 legacy installer, Windows 10/11 modern installer, Windows 7 prerequisites (KB2533623 and KB2999226), Python 3.8 requirement, legacy build toolchain, and update-check behavior; verify the download and build tables match the workflow and `.iss` filenames.
- [x] 4.2 Update `CLAUDE.md` packaging and CI notes for two Windows installers, Python 3.8 compatibility, release asset count, and update-check selection; verify the notes match `build.yml` and `update_checker.py`.
- [x] 4.3 Bump the version to `1.13.0` in `src/image_manipulator/__init__.py`, `config.AppConfig.version`, `pyproject.toml`, and `README.md`; verify all four values match with grep.

## 5. Verification

- [x] 5.1 Run `openspec validate --strict support-windows-7-8`, the full pytest suite with 100% coverage, and a local `pyinstaller`/import smoke check; verify all pass and the OpenSpec change is complete.

## Workflow follow-up

- Commit, push the feature branch, fast-forward `master`, and push the `v1.13.0` tag.
- Monitor the GitHub Actions run; if `build (macos-latest)` waits for a worker for more than a minute, rerun only that job and wait for the release to finish.
- Archive the change with `openspec archive support-windows-7-8` and verify `openspec/specs/windows-compatibility/spec.md` exists.
- Record the outcome and release link in the task journal.
