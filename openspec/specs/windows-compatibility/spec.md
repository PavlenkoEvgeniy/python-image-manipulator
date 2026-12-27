# windows-compatibility Specification

## Purpose

Defines which Windows generations the application supports, the two Windows installer
variants, the Python 3.8 source-compatibility contract, and how the update check chooses
the installer for the running Windows version.

## Requirements

### Requirement: Releases publish a modern and a legacy Windows installer

A tagged release SHALL publish `ImageManipulator-<version>-windows-setup.exe` for
Windows 10 and 11 (64-bit) and `ImageManipulator-<version>-windows7-setup.exe` for
Windows 7 SP1, Windows 8, and Windows 8.1. The legacy installer SHALL install a 32-bit
executable that runs on both 32-bit and 64-bit legacy Windows.

#### Scenario: Tag build
- **WHEN** a `v*` tag is pushed
- **THEN** the release contains both `windows-setup.exe` and `windows7-setup.exe`

#### Scenario: Modern installer on legacy Windows
- **WHEN** `windows-setup.exe` is started on Windows 7 or 8
- **THEN** the installer refuses to run because it requires Windows 10

#### Scenario: Legacy installer on Windows 7 SP1
- **WHEN** `windows7-setup.exe` is started on Windows 7 SP1
- **THEN** the setup wizard runs and installs the application

#### Scenario: Legacy installer on 32-bit and 64-bit Windows
- **WHEN** `windows7-setup.exe` is run on either a 32-bit or a 64-bit Windows 7 or 8
- **THEN** the installed application starts and processes images

### Requirement: Legacy Windows build uses a compatible runtime

The legacy Windows build SHALL be produced with Python 3.8.10 (32-bit), Pillow 10.4.0,
and PyInstaller 5.13.1, and SHALL be built in CI from the same source tree as the
modern build.

#### Scenario: CI legacy build
- **WHEN** the Windows legacy job runs on a `v*` tag
- **THEN** it installs the pinned Python 3.8-compatible packages, builds the executable,
  and produces the legacy Inno Setup installer

#### Scenario: Tests on Python 3.8
- **WHEN** the legacy job runs the test suite on Python 3.8.10
- **THEN** the suite passes without requiring newer Python syntax or runtime APIs

### Requirement: Project supports Python 3.8

The project SHALL declare Python 3.8 or newer in its package metadata and SHALL keep
source modules, tests, and dependency constraints compatible with Python 3.8. On Python
3.8, dependency resolution SHALL select a Pillow version below 11.

#### Scenario: Install on Python 3.8
- **WHEN** the project is installed with Python 3.8
- **THEN** installation succeeds and Pillow 10.x is selected

#### Scenario: Install on modern Python
- **WHEN** the project is installed with Python 3.9 or newer
- **THEN** the latest compatible Pillow version is selected

### Requirement: Update check offers the installer matching the Windows generation

On Windows, the update check SHALL offer `windows7-setup.exe` when the running system
is Windows 7, 8, or 8.1, and `windows-setup.exe` on Windows 10 and 11. When the release
has no installer matching the running generation, the download link SHALL fall back to
the release page.

#### Scenario: Windows 7 or 8 update
- **WHEN** the update check runs on Windows 7, 8, or 8.1 and both installers exist
- **THEN** the download link points at `windows7-setup.exe`

#### Scenario: Windows 10 or 11 update
- **WHEN** the update check runs on Windows 10 or 11 and both installers exist
- **THEN** the download link points at `windows-setup.exe`

#### Scenario: Missing legacy installer
- **WHEN** the update check runs on Windows 7 and the release has only the modern installer
- **THEN** the download link falls back to the release page

### Requirement: Documentation states legacy Windows prerequisites

The README SHALL state the supported Windows versions, which installer to download for
each, and that Windows 7 SP1 requires KB2533623 and the Universal C Runtime (KB2999226).

#### Scenario: Windows 7 prerequisites documented
- **WHEN** a user reads the download section of the README
- **THEN** the Windows 7 SP1 updates and the installer choice are listed
