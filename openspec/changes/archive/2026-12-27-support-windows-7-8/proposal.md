# Proposal

## Why

The application currently builds its Windows installer on Python 3.14, which only runs on
Windows 10 and 11. Users still on Windows 7 SP1 and Windows 8/8.1 cannot install or run
the program, and the installer rejects those systems with `MinVersion=10.0`. Supporting
these users requires a separate legacy Windows build while keeping the modern build for
Windows 10 and 11.

## What Changes

- Build a second Windows installer for Windows 7 SP1, 8, and 8.1 from Python 3.8.10
  (32-bit), which runs on both 32-bit and 64-bit legacy Windows. It ships as
  `ImageManipulator-<version>-windows7-setup.exe` and uses Pillow 10.4.0 and
  PyInstaller 5.13.1, the last versions compatible with Python 3.8 / Windows 7.
- Keep the existing `ImageManipulator-<version>-windows-setup.exe` for Windows 10 and 11
  (Python 3.14, 64-bit) and make its installer require Windows 10.
- Lower the project's Python requirement to 3.8 and keep the source, tests, and
  dependency markers compatible with Python 3.8, so the legacy build is produced from
  the same codebase.
- Extend the update checker to detect the running Windows generation and offer the
  matching installer: the legacy installer on Windows 7/8/8.1, the modern installer on
  Windows 10/11, and the release page when the matching asset is absent.
- Add a CI job that runs tests and builds the legacy installer on Python 3.8.10 x86; the
  release job publishes both Windows installers alongside the Linux and macOS packages.
- Update README and CLAUDE.md with the supported Windows versions, legacy prerequisites
  (Windows 7 SP1 with KB2533623 and the Universal C Runtime KB2999226), and build steps.
- Bump the version to 1.13.0.

## Capabilities

### New Capabilities

- `windows-compatibility`: supported Windows generations, the two installer variants and
  their contents, Python 3.8 source compatibility, and update-check selection of the
  installer that matches the running Windows version.

### Modified Capabilities

<!-- None: the project had no OpenSpec specs before this change. -->

## Impact

- Code: `update_checker.py` gains Windows version detection and legacy asset selection;
  `positioning.py`, `settings_store.py`, and `ui.py` gain postponed-annotation imports
  for Python 3.8.
- Packaging: new `packaging/windows/image-manipulator-legacy.iss`; existing
  `image-manipulator.iss` stays for Windows 10/11.
- CI: `.github/workflows/build.yml` adds a Windows legacy build job (Python 3.8.10 x86,
  PyInstaller 5.13.1) and publishes its installer in the release job.
- Dependencies: `pyproject.toml` requires Python >=3.8 and pins Pillow `<11` on Python
  3.8; `requirements.txt` matches.
- Docs: README download table, build table, and CLAUDE.md packaging notes.
- Version: 1.12.0 → 1.13.0.
