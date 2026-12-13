"""Tests for resolving system font families to font files."""

import io
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import ImageFont

from image_manipulator import text_overlay
from image_manipulator.text_overlay import (
    TextOverlay,
    _choose_platform_font,
    _font_style_flags,
    _macos_font_directories,
    _macos_font_files,
    _normalize_font_text,
    _platform_font_files,
    _windows_font_files,
)


class TestNormalization:
    def test_registry_labels(self):
        assert _normalize_font_text("Segoe UI Bold (TrueType)") == "segoeuibold"
        assert _normalize_font_text("HelveticaNeue-Bold.otf") == "helveticaneuebold"

    def test_style_flags(self):
        assert _font_style_flags("Arial Bold Italic") == (True, True, False)
        assert _font_style_flags("Arial Narrow") == (False, False, True)
        assert _font_style_flags("Arial Black") == (True, False, False)
        assert _font_style_flags("Arial") == (False, False, False)


def _platform_files(tmp_path):
    names = {
        "regular": "Segoe UI (TrueType)",
        "bold": "Segoe UI Bold (TrueType)",
        "italic": "Segoe UI Italic (TrueType)",
        "bold_italic": "Segoe UI Bold Italic (TrueType)",
        "condensed": "Segoe UI Condensed (TrueType)",
        "other": "Segoe UI Symbol (TrueType)",
    }
    files = []
    for key, display in names.items():
        path = tmp_path / f"{key}.ttf"
        path.write_bytes(b"font")
        files.append((display, path))
    return files


class TestChoosePlatformFont:
    @pytest.mark.parametrize(
        ("style", "expected"),
        [
            ("Regular", "regular"),
            ("Bold", "bold"),
            ("Italic", "italic"),
            ("Bold Italic", "bold_italic"),
        ],
    )
    def test_selects_the_requested_face(self, tmp_path, style, expected):
        files = _platform_files(tmp_path)

        assert _choose_platform_font(files, "Segoe UI", style) == [
            tmp_path / f"{expected}.ttf"
        ]

    def test_condensed_and_unrelated_faces_are_ignored(self, tmp_path):
        files = _platform_files(tmp_path)

        chosen = _choose_platform_font(files, "Segoe UI", "Regular")

        assert chosen == [tmp_path / "regular.ttf"]
        assert all("condensed" not in path.name for path in chosen)
        assert all("other" not in path.name for path in chosen)

    def test_an_explicitly_condensed_family_is_kept(self, tmp_path):
        path = tmp_path / "condensed.ttf"
        path.write_bytes(b"font")

        assert _choose_platform_font(
            [("Segoe UI Condensed (TrueType)", path)], "Segoe UI Condensed", "Regular"
        ) == [path]

    def test_unknown_family_has_no_match(self, tmp_path):
        files = _platform_files(tmp_path)

        assert _choose_platform_font(files, "Missing Family", "Regular") == []

    def test_suffix_that_is_not_a_style_is_ignored(self, tmp_path):
        path = tmp_path / "extra.ttf"
        path.write_bytes(b"font")

        assert _choose_platform_font(
            [("Segoe UI Extra Wide (TrueType)", path)], "Segoe UI", "Regular"
        ) == []

    def test_missing_file_path_is_still_returned(self, tmp_path):
        path = tmp_path / "gone.ttf"

        assert _choose_platform_font(
            [("Segoe UI (TrueType)", path)], "Segoe UI", "Regular"
        ) == [path]

    def test_combined_registry_labels_are_split(self, tmp_path):
        path = tmp_path / "yahei.ttf"
        path.write_bytes(b"font")

        assert _choose_platform_font(
            [("Microsoft YaHei & Microsoft YaHei UI (TrueType)", path)],
            "Microsoft YaHei UI",
            "Regular",
        ) == [path]


class _Key:
    def __init__(self, values):
        self.values = values

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestWindowsFontFiles:
    def test_reads_the_registry_and_user_fonts(self, tmp_path, monkeypatch):
        font_dir = tmp_path / "Fonts"
        font_dir.mkdir()
        (font_dir / "arial.ttf").write_bytes(b"font")
        (font_dir / "arialbd.ttf").write_bytes(b"font")
        (font_dir / "notes.txt").write_bytes(b"text")

        user_dir = (
            tmp_path / "Local" / "Microsoft" / "Windows" / "Fonts"
        )
        user_dir.mkdir(parents=True)
        (user_dir / "MyFont-Bold.ttf").write_bytes(b"font")
        (user_dir / "readme.txt").write_bytes(b"text")

        class FakeWinReg:
            HKEY_LOCAL_MACHINE = "machine"
            HKEY_CURRENT_USER = "user"

            def OpenKey(self, hive, name):
                if hive == self.HKEY_CURRENT_USER:
                    raise OSError("missing key")
                return _Key(
                    [
                        ("Arial (TrueType)", "arial.ttf", 0),
                        ("Arial Bold (TrueType)", "arialbd.ttf", 0),
                        ("Notes (TrueType)", "notes.txt", 0),
                        ("Absolute (TrueType)", str(font_dir / "arial.ttf"), 0),
                    ]
                )

            def EnumValue(self, key, index):
                if index >= len(key.values):
                    raise OSError("end")
                return key.values[index]

        monkeypatch.setitem(sys.modules, "winreg", FakeWinReg())
        monkeypatch.setenv("WINDIR", str(tmp_path))
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))

        entries = _windows_font_files()

        assert ("Arial (TrueType)", font_dir / "arial.ttf") in entries
        assert ("Arial Bold (TrueType)", font_dir / "arialbd.ttf") in entries
        assert ("Notes (TrueType)", font_dir / "notes.txt") not in entries
        assert ("MyFont-Bold", user_dir / "MyFont-Bold.ttf") in entries
        assert all("readme" not in name for name, _ in entries)

    def test_missing_registry_and_user_folder(self, tmp_path, monkeypatch):
        class FakeWinReg:
            HKEY_LOCAL_MACHINE = "machine"
            HKEY_CURRENT_USER = "user"

            def OpenKey(self, hive, name):
                raise OSError("missing key")

            def EnumValue(self, key, index):  # pragma: no cover - never called
                raise OSError("end")

        monkeypatch.setitem(sys.modules, "winreg", FakeWinReg())
        monkeypatch.setenv("WINDIR", str(tmp_path))
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "missing"))

        assert _windows_font_files() == []

    def test_without_the_winreg_module(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "winreg", None)

        assert _windows_font_files() == []


class TestMacosFontFiles:
    def test_reads_the_standard_directories(self, tmp_path, monkeypatch):
        present = tmp_path / "fonts"
        present.mkdir()
        (present / "Helvetica.ttf").write_bytes(b"font")
        (present / "notes.txt").write_bytes(b"text")
        nested = present / "nested"
        nested.mkdir()
        (nested / "Supplement.otf").write_bytes(b"font")

        monkeypatch.setattr(
            text_overlay,
            "_macos_font_directories",
            lambda: (present, tmp_path / "missing"),
        )

        assert _macos_font_files() == [
            ("Helvetica", present / "Helvetica.ttf"),
            ("Supplement", nested / "Supplement.otf"),
        ]

    def test_standard_directory_list(self):
        directories = _macos_font_directories()

        assert len(directories) == 4
        assert Path("/System/Library/Fonts") in directories


class TestPlatformFontFiles:
    def test_windows_list_is_cached(self, monkeypatch):
        expected = [("Font", Path("/font.ttf"))]
        text_overlay._PLATFORM_FONT_FILES = None
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(text_overlay, "_windows_font_files", lambda: expected)

        assert _platform_font_files() is expected

        monkeypatch.setattr(
            text_overlay,
            "_windows_font_files",
            lambda: (_ for _ in ()).throw(AssertionError("not cached")),
        )
        assert _platform_font_files() is expected

    def test_macos_list(self, monkeypatch):
        expected = [("Font", Path("/font.ttf"))]
        text_overlay._PLATFORM_FONT_FILES = None
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(text_overlay, "_macos_font_files", lambda: expected)

        assert _platform_font_files() == expected

    def test_other_platforms_have_no_list(self, monkeypatch):
        text_overlay._PLATFORM_FONT_FILES = None
        monkeypatch.setattr(sys, "platform", "linux")

        assert _platform_font_files() == []


class TestTryLoadFont:
    def test_pillow_loads_the_path_first(self, monkeypatch):
        sentinel = object()
        monkeypatch.setattr(ImageFont, "truetype", lambda name, size: sentinel)

        assert TextOverlay._try_load_font("Arial", 20) is sentinel

    def test_stream_fallback_for_unreadable_paths(self, monkeypatch, tmp_path):
        path = tmp_path / "font.ttf"
        path.write_bytes(b"font data")
        sentinel = object()

        def fake_truetype(font, size):
            if isinstance(font, io.BytesIO):
                return sentinel
            raise OSError("bad path")

        monkeypatch.setattr(ImageFont, "truetype", fake_truetype)

        assert TextOverlay._try_load_font(path, 20) is sentinel

    def test_missing_path_returns_none(self, monkeypatch):
        monkeypatch.setattr(
            ImageFont, "truetype", lambda name, size: (_ for _ in ()).throw(OSError())
        )

        assert TextOverlay._try_load_font("missing.ttf", 20) is None

    def test_unreadable_file_returns_none(self, monkeypatch, tmp_path):
        path = tmp_path / "bad.ttf"
        path.write_bytes(b"not a font")
        monkeypatch.setattr(
            ImageFont, "truetype", lambda name, size: (_ for _ in ()).throw(OSError())
        )

        assert TextOverlay._try_load_font(path, 20) is None


class TestDefaultFont:
    def test_prefers_a_sized_default(self, monkeypatch):
        sentinel = object()
        monkeypatch.setattr(ImageFont, "load_default", lambda size: sentinel)

        assert text_overlay._default_font(20) is sentinel

    def test_falls_back_to_the_unsized_default(self, monkeypatch):
        sentinel = object()
        monkeypatch.setattr(ImageFont, "load_default", lambda: sentinel)

        assert text_overlay._default_font(20) is sentinel


class TestSystemFontCache:
    def test_a_successful_load_caches_the_font_path(self, monkeypatch):
        class Font:
            path = "/real/font.ttf"

        monkeypatch.setattr(
            TextOverlay, "_try_load_font", staticmethod(lambda name, size: Font())
        )
        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert isinstance(overlay._load_system_font(20), Font)
        assert (
            text_overlay._FONT_PATH_CACHE[("Family", "Normal")]
            == "/real/font.ttf"
        )

    def test_a_cached_path_is_reused(self, monkeypatch):
        sentinel = object()
        text_overlay._FONT_PATH_CACHE[("Family", "Normal")] = "/cached.ttf"
        monkeypatch.setattr(
            TextOverlay,
            "_try_load_font",
            staticmethod(
                lambda name, size: sentinel if name == "/cached.ttf" else None
            ),
        )

        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is sentinel

    def test_a_cached_failure_returns_none(self, monkeypatch):
        text_overlay._FONT_PATH_CACHE[("Family", "Normal")] = None
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", staticmethod(lambda name, size: None)
        )

        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is None

    def test_a_cached_path_is_dropped_when_it_stops_loading(self, monkeypatch):
        sentinel = object()
        text_overlay._FONT_PATH_CACHE[("Family", "Normal")] = "/cached.ttf"
        calls = []

        def fake_load(name, size):
            calls.append(name)
            return None if name == "/cached.ttf" else sentinel

        monkeypatch.setattr(TextOverlay, "_try_load_font", staticmethod(fake_load))

        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is sentinel
        assert calls[0] == "/cached.ttf"
        assert text_overlay._FONT_PATH_CACHE[("Family", "Normal")] != "/cached.ttf"


class TestFontconfigCandidates:
    def test_platform_match_short_circuits_fontconfig(self, tmp_path, monkeypatch):
        path = tmp_path / "segoe.ttf"
        path.write_bytes(b"font")
        monkeypatch.setattr(
            text_overlay, "_platform_font_files", lambda: [("Segoe UI", path)]
        )
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("fc-match called")),
        )

        assert TextOverlay._fontconfig_candidates("Segoe UI", "Regular") == [str(path)]
        assert TextOverlay._fontconfig_candidates("Segoe UI", "Regular") == [str(path)]

    def test_fc_match_failure_is_cached(self, monkeypatch):
        monkeypatch.setattr(
            text_overlay, "_platform_font_files", lambda: []
        )
        monkeypatch.setattr(
            subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError())
        )

        assert TextOverlay._fontconfig_candidates("Gone", "Bold") == []
        assert ("Gone", "Bold") in text_overlay._FONT_CANDIDATE_CACHE
