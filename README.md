<p align="center">
  <img src="assets/icon.png" alt="Image Manipulator icon" width="128">
</p>

# 🖼️ Image Manipulator

Combines two tools — **Image Resizer Pro** and **Image Text Overlay** — into a
single application. Batch-process images in one pass:

**load → resize → add text → save**

## ✨ Features

- 📦 **Batch processing** — every loaded image is processed with the same settings
- 🖱️ **Drag & drop** — drop image files or whole folders onto the window (requires `tkinterdnd2`)
- 📏 **Resizing** — width/height, presets, aspect-ratio preservation, or turn resizing off completely
- 🔄 **Portrait rotation** — optionally turn portrait images into landscape before resizing
- 🎨 **Custom icon** — the window, About dialog, and executables share one icon
- 🔤 **Text** — content, color, position, offsets, font family, style, and size
- 🎨 **Fonts** — system font families or a custom `.ttf`/`.otf` file
- 👁️ **Live preview** — the result and output size update as settings change
- 💾 **Output formats** — JPEG, PNG, WEBP, BMP; transparency is flattened onto white for JPEG/BMP
- 📉 **File size limit** — optionally never let an output file grow larger than its source
- 🧭 **Orientation** — EXIF rotation is baked into the pixels before resizing
- 💽 **Settings persistence** — all settings are restored on the next launch
- 📊 **Progress and errors** — processing runs in a background thread with a batch summary
- 🌍 **Interface languages** — 16 languages, selectable in File → Language
- 🔄 **Update check** — optional check for a newer release at every launch, with a direct download for your OS

## 🖼️ Screenshot

<p align="center">
  <img src="assets/screenshot.png" alt="Image Manipulator" width="1000">
</p>

## 🔑 Key Behavior

**Order matters:** an image is resized first, and the text is then drawn on the
resulting size. Font size is therefore measured in pixels of the **output**
image, not the source image.

**Turning resizing off:** clear “Resize images” on the Resize tab to keep every
image at its original pixel size. Width, height, preset, aspect ratio, portrait
rotation, and “Add size to filename” controls are disabled while the switch is
off; the size suffix is not added to filenames. The text overlay and output
settings still apply. When the original image is larger than the configured
target size, the font size and text offsets are scaled up with the image so the
text keeps the relative size and placement it would have had after resizing.

**Cancelling a batch:** while “Process All” is running, “Cancel” becomes
available. It stops the batch after the image currently being processed; images
already saved are kept and the status bar reports how many were processed.

**File size limit:** with “Never make output files larger than originals”
enabled, JPEG and WEBP quality is reduced as far as needed (down to 1) so the
result is not larger than the source file. PNG is saved with maximum
compression; if a format cannot be made small enough this way, the original
file is kept unchanged.

**Portrait images:** with “Rotate portrait images to landscape” enabled,
images taller than they are wide are rotated 90° clockwise **before**
resizing. EXIF orientation has already been baked in by that point, so the
real display orientation is used. Square and landscape images are left
unchanged.

**Filenames:** `<name>_<width>x<height>.<ext>` — the size part is optional:

| Setting | Filename part |
|---------|---------------|
| “Add size to filename” (with resizing on) | `_<width>x<height>` |

For example: `photo_800x600.jpg`. If a file with that name already exists
in the output folder, a numeric suffix is added: `photo_800x600_1.jpg`.

**Text overlay:** the Text tab has an “Enable text overlay” switch. Turn it
off when you only need resizing; the text fields are disabled and no text is
drawn. Date and time can be inserted into the text with `${...}` placeholders:
`${DD/MM/YYYY}` expands to today's date (for example `11/12/2026`) and
`${DD/MM/YYYY HH:II}` adds the current time. Supported tokens are `YYYY`,
`YY`, `MM` (month), `DD`, `HH` (24-hour), `II` (minutes) and `SS`.

**Fonts:** system fonts are matched by family and style, including Windows
variable-font instances (“Segoe UI Variable Text”, “Bahnschrift Light”) and
font-collection faces (“Microsoft JhengHei UI”, “Cambria Math”). If a selected
family cannot be resolved, the status bar says so and uses a fallback font;
details are written to `app.log` in the settings folder
(`~/.config/image-manipulator/` on Linux,
`%APPDATA%\image-manipulator\` on Windows,
`~/Library/Application Support/image-manipulator/` on macOS).

**Overwriting:** with “Overwrite original files” enabled, the result replaces
the original file and keeps its original format. Otherwise, results are written
to the output folder in the selected format.

**Output folder:** by default results go to `processed_images` on the Desktop
(`~/Desktop/processed_images` on Linux and macOS,
`%USERPROFILE%\Desktop\processed_images` on Windows). If there is no Desktop
folder, the home directory is used.

## 🌍 Interface Languages

The interface is available in English, Russian, Spanish, French, German,
Portuguese (Brazil), Italian, Chinese (Simplified), Japanese, Korean, Tagalog
(Filipino), Turkish, Dutch, Polish, Ukrainian, and Indonesian.
Choose a language under **File → Language**; it applies after the application
is restarted. On the first launch the language is taken from the OS locale and
falls back to English.

Output filenames and the default output folder stay language-neutral
(`processed_images`). Translations other than English and Russian are
best-effort drafts and may need native review.

## 🔄 Update Check

When enabled (the default), the application asks the GitHub Releases API at
every startup whether a newer version exists. Only public release metadata is
read — no personal data or usage information is sent. If a newer version is
found, a dialog shows the direct download link for the running OS (Linux,
Windows 7/8, Windows 10/11, or macOS); on Windows the legacy `windows7`
installer is selected on Windows 7/8/8.1 and the modern installer on Windows
10/11. The button opens it in the default browser. When the matching platform
asset is missing, the release page is used instead.

Turn the automatic check off under **Help → Check for Updates Automatically**.
**Help → Check for Updates…** runs a check on demand. Automatic failures are
silent; manual failures are reported.

## 📦 Download

Installers are published with every release:

| Platform | Installer | Install |
|----------|-----------|---------|
| Debian / Ubuntu | `ImageManipulator-<version>-linux-amd64.deb` | `sudo apt install ./<file>.deb` |
| Fedora / RHEL / openSUSE | `ImageManipulator-<version>-linux-<arch>.rpm` | `sudo dnf install ./<file>.rpm` or `sudo zypper install ./<file>.rpm` |
| Windows 10/11 (64-bit) | `ImageManipulator-<version>-windows-setup.exe` | Run the wizard |
| Windows 7 SP1 / 8 / 8.1 | `ImageManipulator-<version>-windows7-setup.exe` | Run the wizard (32-bit build; works on 32-bit and 64-bit Windows) |
| macOS | `ImageManipulator-<version>-macos.dmg` | Open and drag to Applications |

| Platform | Uninstall |
|----------|-----------|
| Debian / Ubuntu | `sudo apt remove image-manipulator` |
| Fedora / RHEL / openSUSE | `sudo dnf remove image-manipulator` or `sudo zypper remove image-manipulator` |
| Windows | Settings → Apps → Image Manipulator → Uninstall |
| macOS | Move Image Manipulator from Applications to the Trash |

Windows 7 SP1 also needs update **KB2533623** and the **Universal C Runtime**
(**KB2999226**), which is present on up-to-date Windows installations. The
Windows 10/11 installer refuses to run on Windows 7/8; use the `windows7`
installer there. The update check offers the installer that matches the running
Windows version.

The installers are unsigned. Windows SmartScreen, Smart App Control, and macOS
Gatekeeper may warn or block them; Smart App Control has to be turned off
temporarily in Windows Security to run an unsigned installer. On macOS,
right-click the app and choose **Open** the first time. The application itself
runs without administrator rights after installation.

## 📥 Installation

```bash
git clone <repo-url> image-manipulator
cd image-manipulator
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
pip install -e ".[dev,dnd,multimonitor]"
```

Requires Python 3.8 or newer. Minimum dependency: `Pillow>=10` (Pillow 10.x is
selected automatically on Python 3.8; newer Python gets the latest Pillow).
Optional: `tkinterdnd2` (drag & drop) and `screeninfo` (centering the window on
the monitor under the pointer).

## 🚀 Running

```bash
python main.py
```

Or, after installation:

```bash
python -m image_manipulator
image-manipulator
```

### How to Use

1. Click **Add Images…** or drag image files or folders onto the window (folders
   are scanned recursively).
2. On the **Resize** tab, set the dimensions, preset, and aspect ratio — or clear
   **Resize images** to keep the original size.
3. On the **Text** tab, set the text, color, position, and font.
4. In the **Output** section, choose the folder, format, overwrite behavior, and
   optionally **Never make output files larger than originals**.
5. Click **Process All** to process and save every image; use **Cancel** to
   stop a running batch after the current image.

Settings are saved automatically. `File → Reset Settings` restores the defaults
and deletes the settings file.

## 📁 Supported Formats

- **Input:** PNG, JPEG, BMP, GIF, TIFF, WEBP
- **Output:** JPEG, PNG, WEBP, BMP (when overwriting, the original format is kept, including GIF/TIFF)

## 🏗️ Project Structure

```
src/image_manipulator/
├── app.py             # application bootstrap and root window
├── config.py          # constants and default values
├── resize.py          # dimension calculation and resampling (Pillow)
├── text_overlay.py    # font selection, styles, and text drawing
├── pipeline.py        # load → resize → text → save
├── settings_store.py  # versioned JSON settings
├── positioning.py     # centering the window and dialogs
├── dialogs.py         # About and modal messages
└── ui.py              # Tkinter main window
```

Processing logic is independent of Tkinter: `resize.py`, `text_overlay.py`, and
`pipeline.py` do not import the GUI and are covered by tests.

## 🧪 Tests

```bash
make test
# or
python -m pytest -v
```

## 🔨 Building

Portable executable for the current platform:

```bash
make pyinstaller
```

The icon is selected automatically by platform: `assets/icon.ico` on Windows,
`assets/icon.icns` on macOS, and `assets/icon.png` on Linux. The result is
`dist/ImageManipulator`.

Installers are built by CI (`.github/workflows/build.yml`):

| Platform | Packaging |
|----------|-----------|
| Linux | `packaging/linux/build_packages.sh` builds `.deb` and `.rpm` |
| Windows 10/11 (64-bit) | Python 3.14 + `packaging/windows/image-manipulator.iss` builds `windows-setup.exe` |
| Windows 7 SP1 / 8 / 8.1 | Python 3.8.10 (32-bit) + Pillow 10.4.0 + PyInstaller 5.13.1 + `packaging/windows/image-manipulator-legacy.iss` builds `windows7-setup.exe` |
| macOS | `hdiutil` wraps `Image Manipulator.app` into a `.dmg` |

Regenerate every icon variant (PNG 1024, ICO with sizes 16–256, ICNS, and a
256 px PNG for the window):

```bash
python tools/generate_icon.py
```

## ⚙️ Settings File

The path depends on the platform:

| OS | Path |
|----|------|
| Linux | `$XDG_CONFIG_HOME/image-manipulator/settings.json` (defaults to `~/.config/...`) |
| macOS | `~/Library/Application Support/image-manipulator/settings.json` |
| Windows | `%APPDATA%\image-manipulator\settings.json` |

A corrupt file is ignored; an invalid individual field falls back to its
default while the remaining settings load as-is.

## ℹ️ About

- **Version:** 1.13.1
- **License:** MIT
- **Author:** Pavlenko Evgeniy
- **Email:** [pavlenkoevgeniy85@gmail.com](mailto:pavlenkoevgeniy85@gmail.com)

Copyright © 2026
