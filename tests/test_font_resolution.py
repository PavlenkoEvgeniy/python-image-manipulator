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
        monkeypatch.setattr(
            ImageFont,
            "truetype",
            lambda name, size, index=0: sentinel,
        )

        assert TextOverlay._try_load_font("Arial", 20) is sentinel

    def test_stream_fallback_for_unreadable_paths(self, monkeypatch, tmp_path):
        path = tmp_path / "font.ttf"
        path.write_bytes(b"font data")
        sentinel = object()

        def fake_truetype(font, size, index=0):
            if isinstance(font, io.BytesIO):
                return sentinel
            raise OSError("bad path")

        monkeypatch.setattr(ImageFont, "truetype", fake_truetype)

        assert TextOverlay._try_load_font(path, 20) is sentinel

    def test_missing_path_returns_none(self, monkeypatch):
        monkeypatch.setattr(
            ImageFont, "truetype", lambda name, size, index=0: (_ for _ in ()).throw(OSError())
        )

        assert TextOverlay._try_load_font("missing.ttf", 20) is None

    def test_unreadable_file_returns_none(self, monkeypatch, tmp_path):
        path = tmp_path / "bad.ttf"
        path.write_bytes(b"not a font")
        monkeypatch.setattr(
            ImageFont, "truetype", lambda name, size, index=0: (_ for _ in ()).throw(OSError())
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

        font = Font()
        monkeypatch.setattr(
            TextOverlay,
            "_try_load_font",
            staticmethod(lambda name, size, index=0: font),
        )
        monkeypatch.setattr(
            TextOverlay,
            "_resolve_face_from_path",
            staticmethod(lambda path, family, style, size: (font, 0, None)),
        )
        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is font
        assert (
            text_overlay._FONT_PATH_CACHE[("Family", "Normal")]
            == ("/real/font.ttf", 0, None)
        )

    def test_a_cached_path_is_reused(self, monkeypatch):
        sentinel = object()
        text_overlay._FONT_PATH_CACHE[("Family", "Normal")] = ("/cached.ttf", 0, None)
        monkeypatch.setattr(
            TextOverlay,
            "_try_load_font",
            staticmethod(
                lambda name, size, index=0: sentinel if name == "/cached.ttf" else None
            ),
        )

        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is sentinel

    def test_a_cached_failure_returns_none(self, monkeypatch):
        text_overlay._FONT_PATH_CACHE[("Family", "Normal")] = None
        monkeypatch.setattr(
            TextOverlay,
            "_try_load_font",
            staticmethod(lambda name, size, index=0: None),
        )

        overlay = TextOverlay(font_family="Family", font_style="Normal")

        assert overlay._load_system_font(20) is None

    def test_a_cached_path_is_dropped_when_it_stops_loading(self, monkeypatch):
        sentinel = object()
        text_overlay._FONT_PATH_CACHE[("Font.ttf", "Normal")] = (
            "/cached.ttf",
            0,
            None,
        )
        calls = []

        def fake_load(name, size, index=0):
            calls.append(name)
            return None if name == "/cached.ttf" else sentinel

        monkeypatch.setattr(TextOverlay, "_try_load_font", staticmethod(fake_load))

        overlay = TextOverlay(font_family="Font.ttf", font_style="Normal")

        assert overlay._load_system_font(20) is sentinel
        assert calls[0] == "/cached.ttf"
        assert text_overlay._FONT_PATH_CACHE[("Font.ttf", "Normal")] == (
            "Font.ttf",
            0,
            None,
        )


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


class _FakeFont:
    def __init__(self, name, variations=(), fail_variation=False):
        self._name = name
        self._variations = list(variations)
        self._fail_variation = fail_variation
        self.variation = None

    def getname(self):
        return self._name

    def get_variation_names(self):
        return list(self._variations)

    def set_variation_by_name(self, name):
        if self._fail_variation:
            raise OSError("no variation support")
        self.variation = name


def _fake_loader(faces):
    """Return a _try_load_font replacement that yields ``faces`` by index."""

    def load(name, size, index=0):
        if index >= len(faces):
            return None
        return faces[index]

    return staticmethod(load)


class TestFamilyAliases:
    @pytest.mark.parametrize(
        ("family", "expected"),
        [
            ("@MS Gothic", "MS Gothic"),
            ("Arial CE", "Arial"),
            ("Times New Roman CYR", "Times New Roman"),
            ("Courier New Greek", "Courier New"),
            ("Arial TUR", "Arial"),
            ("Arial Baltic", "Arial"),
            ("Arial Black", "Arial Black"),
            (" CE", "CE"),
        ],
    )
    def test_strips_charset_and_vertical_prefixes(self, family, expected):
        assert text_overlay._strip_family_alias(family) == expected

    def test_family_tokens_split_camel_case_and_labels(self):
        assert text_overlay._family_tokens("Segoe UI SemiBold (TrueType)") == [
            "segoe",
            "ui",
            "semi",
            "bold",
        ]
        assert text_overlay._family_tokens("Bahnschrift") == ["bahnschrift"]


class TestTokenMatching:
    def test_exact_tokens_score_one_each(self):
        assert text_overlay._token_set_score(["display"], ["display"]) == 1.0

    def test_truncated_token_matches_longer_prefix(self):
        assert text_overlay._token_set_score(["semib"], ["semibold"]) == 0.8
        assert text_overlay._token_set_score(["semibold"], ["semi"]) == 0.8

    def test_short_tokens_do_not_prefix_match(self):
        assert text_overlay._token_set_score(["ab"], ["abc"]) is None

    def test_missing_token_returns_none(self):
        assert text_overlay._token_set_score(["display"], ["light"]) is None

    def test_neutral_and_noisy_extra_tokens(self):
        assert text_overlay._token_set_score(
            ["display"], ["regular", "display"]
        ) == 1.0
        assert text_overlay._token_set_score(["display"], ["display", "light"]) == 0.5

    def test_tokens_are_matched_in_any_order(self):
        assert text_overlay._token_set_score(
            ["display", "semib"], ["semibold", "display"]
        ) == 1.8


class TestVariationHelpers:
    def test_reads_byte_and_text_names(self):
        font = _FakeFont(("Family", "Regular"), [b"Light", "Bold"])

        assert text_overlay._variation_names(font) == ["Light", "Bold"]

    def test_static_font_has_no_variations(self):
        class Static:
            def get_variation_names(self):
                raise OSError("not variable")

        assert text_overlay._variation_names(Static()) == []

    def test_best_variation_prefers_the_closest_instance(self):
        names = ["Light", "Light Condensed", "Regular Display", "Light Display"]

        assert text_overlay._best_variation(["light"], names) == ("Light", 1.0)
        assert text_overlay._best_variation(["display"], names) == (
            "Regular Display",
            1.0,
        )

    def test_no_variation_matches(self):
        assert text_overlay._best_variation(["banner"], ["Light"]) == (None, None)


class TestPlatformFaceCandidates:
    def test_filters_by_the_first_token(self, tmp_path):
        sitka = tmp_path / "Sitka.ttf"
        bahnschrift = tmp_path / "bahnschrift.ttf"
        arial = tmp_path / "arial.ttf"
        files = [
            ("Sitka Text (TrueType)", sitka),
            ("Sitka Text Italic (TrueType)", sitka),
            ("Bahnschrift (TrueType)", bahnschrift),
            ("Arial (TrueType)", arial),
            ("", tmp_path / "empty.ttf"),
        ]

        assert text_overlay._platform_face_candidates(files, "Sitka Banner") == [
            str(sitka)
        ]
        assert text_overlay._platform_face_candidates(
            files, "Bahnschrift Light"
        ) == [str(bahnschrift)]
        assert text_overlay._platform_face_candidates(files, "Times New Roman") == []
        assert text_overlay._platform_face_candidates(files, "  ") == []

    def test_combined_labels_are_split(self, tmp_path):
        path = tmp_path / "msjh.ttc"

        assert text_overlay._platform_face_candidates(
            [("Microsoft JhengHei & Microsoft JhengHei UI (TrueType)", path)],
            "Microsoft JhengHei UI",
        ) == [str(path)]

    def test_short_first_tokens_do_not_prefix_match(self, tmp_path):
        path = tmp_path / "x.ttf"

        assert text_overlay._platform_face_candidates(
            [("AB Font (TrueType)", path)], "ABX Font"
        ) == []


class TestApplyVariation:
    def test_no_variation_is_a_no_op(self):
        font = _FakeFont(("Family", "Regular"))

        TextOverlay._apply_variation(font, None)

        assert font.variation is None

    def test_applies_the_named_instance(self):
        font = _FakeFont(("Family", "Regular"))

        TextOverlay._apply_variation(font, "Light")

        assert font.variation == "Light"

    def test_ignores_fonts_without_variation_support(self):
        font = _FakeFont(("Family", "Regular"), fail_variation=True)

        TextOverlay._apply_variation(font, "Light")

        assert font.variation is None


class TestResolveFaceFromPath:
    def test_exact_family_prefers_the_requested_style(self, monkeypatch):
        regular = _FakeFont(("Arial", "Regular"))
        bold = _FakeFont(("Arial", "Bold"))
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([regular, bold])
        )

        resolved = TextOverlay._resolve_face_from_path("arial.ttf", "Arial", "Bold", 20)

        assert resolved == (bold, 1, None)
        assert (
            TextOverlay._resolve_face_from_path("arial.ttf", "Arial", "Normal", 20)
            == (regular, 0, None)
        )

    def test_variable_instance_is_selected(self, monkeypatch):
        variable = _FakeFont(
            ("Bahnschrift", "Regular"),
            ["Light", "SemiLight", "Regular", "SemiBold"],
        )
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([variable]))

        resolved = TextOverlay._resolve_face_from_path(
            "bahnschrift.ttf", "Bahnschrift Light", "Normal", 20
        )

        assert resolved == (variable, 0, "Light")

    def test_truncated_instance_name_matches(self, monkeypatch):
        variable = _FakeFont(("Bahnschrift", "Regular"), ["SemiBold SemiCondensed"])
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([variable]))

        resolved = TextOverlay._resolve_face_from_path(
            "bahnschrift.ttf", "Bahnschrift SemiBold SemiConden", "Normal", 20
        )

        assert resolved == (variable, 0, "SemiBold SemiCondensed")

    def test_collection_face_is_selected_by_family(self, monkeypatch):
        regular = _FakeFont(("Microsoft JhengHei", "Regular"))
        ui = _FakeFont(("Microsoft JhengHei UI", "Regular"))
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([regular, ui])
        )

        resolved = TextOverlay._resolve_face_from_path(
            "msjh.ttc", "Microsoft JhengHei UI", "Normal", 20
        )

        assert resolved == (ui, 1, None)

    def test_collection_face_is_selected_by_style(self, monkeypatch):
        regular = _FakeFont(("Yu Gothic UI", "Regular"))
        semibold = _FakeFont(("Yu Gothic UI", "Semibold"))
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([regular, semibold])
        )

        resolved = TextOverlay._resolve_face_from_path(
            "YuGothB.ttc", "Yu Gothic UI Semibold", "Normal", 20
        )

        assert resolved == (semibold, 1, None)

    def test_equal_variation_and_style_prefers_the_variation(self, monkeypatch):
        variable = _FakeFont(("Sitka", "Text"), ["Text", "Banner"])
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([variable]))

        resolved = TextOverlay._resolve_face_from_path(
            "SitkaVF.ttf", "Sitka Text", "Normal", 20
        )

        assert resolved == (variable, 0, "Text")

    def test_style_match_wins_when_there_is_no_variation(self, monkeypatch):
        regular = _FakeFont(("Yu Gothic UI", "Regular"))
        semibold = _FakeFont(("Yu Gothic UI", "Semibold"))
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([regular, semibold])
        )

        resolved = TextOverlay._resolve_face_from_path(
            "YuGothB.ttc", "Yu Gothic UI Semibold", "Normal", 20
        )

        assert resolved == (semibold, 1, None)

    def test_unrelated_family_is_rejected(self, monkeypatch):
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([_FakeFont(("Arial", "Regular"))])
        )

        assert (
            TextOverlay._resolve_face_from_path(
                "arial.ttf", "Times New Roman", "Normal", 20
            )
            is None
        )

    def test_empty_family_is_rejected(self, monkeypatch):
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([_FakeFont(("Arial", "Regular"))])
        )

        assert TextOverlay._resolve_face_from_path("arial.ttf", "  ", "Normal", 20) is None

    def test_empty_internal_family_is_skipped(self, monkeypatch):
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([_FakeFont(("", ""))])
        )

        assert TextOverlay._resolve_face_from_path("x.ttf", "Arial", "Normal", 20) is None

    def test_name_failure_after_the_first_face_keeps_the_best(self, monkeypatch):
        good = _FakeFont(("Arial", "Regular"))

        class Broken:
            def getname(self):
                raise OSError("bad face")

        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([good, Broken()])
        )

        assert TextOverlay._resolve_face_from_path(
            "a.ttc", "Arial", "Normal", 20
        ) == (good, 0, None)

    def test_unloadable_file_returns_none(self, monkeypatch):
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([]))

        assert TextOverlay._resolve_face_from_path("a.ttf", "Arial", "Normal", 20) is None


class TestMoreCoverage:
    def test_multiple_prefix_matches_keep_the_first(self):
        assert text_overlay._token_set_score(
            ["semib"], ["semibold", "semiblack", "extra"]
        ) == pytest.approx(-0.2)

    def test_style_wins_over_a_worse_variation(self, monkeypatch):
        variable = _FakeFont(("Sitka", "Text"), ["Text Italic"])
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([variable]))

        resolved = TextOverlay._resolve_face_from_path(
            "SitkaVF.ttf", "Sitka Text", "Normal", 20
        )

        assert resolved == (variable, 0, None)

    def test_italic_mismatch_does_not_add_points(self, monkeypatch):
        regular = _FakeFont(("Arial", "Regular"))
        italic = _FakeFont(("Arial", "Italic"))
        monkeypatch.setattr(
            TextOverlay, "_try_load_font", _fake_loader([regular, italic])
        )

        resolved = TextOverlay._resolve_face_from_path(
            "arial.ttf", "Arial", "Normal", 20
        )

        assert resolved == (regular, 0, None)

    def test_eight_faces_exhaust_the_collection_search(self, monkeypatch):
        faces = [_FakeFont(("Arial", "Regular")) for _ in range(8)]
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader(faces))

        resolved = TextOverlay._resolve_face_from_path(
            "a.ttc", "Arial", "Normal", 20
        )

        assert resolved == (faces[0], 0, None)

    def test_load_system_font_caches_a_resolved_face(self, monkeypatch):
        font = _FakeFont(("Family", "Regular"))
        text_overlay._FONT_PATH_CACHE.clear()
        overlay = TextOverlay(font_family="Family", font_style="Normal")

        monkeypatch.setattr(
            TextOverlay,
            "_try_load_font",
            staticmethod(lambda name, size, index=0: None),
        )
        monkeypatch.setattr(
            TextOverlay,
            "_fontconfig_candidates",
            staticmethod(lambda family, style: ["/font.ttf"]),
        )
        monkeypatch.setattr(
            TextOverlay,
            "_resolve_face_from_path",
            staticmethod(lambda path, family, style, size: (font, 2, "Light")),
        )

        assert overlay._load_system_font(20) is font
        assert font.variation == "Light"
        assert text_overlay._FONT_PATH_CACHE[("Family", "Normal")] == (
            "/font.ttf",
            2,
            "Light",
        )

    def test_unresolved_candidate_path_is_rejected(self, monkeypatch):
        overlay = TextOverlay(font_family="Family", font_style="Normal")

        monkeypatch.setattr(
            TextOverlay, "_try_load_font", staticmethod(lambda name, size, index=0: None)
        )
        monkeypatch.setattr(
            TextOverlay,
            "_fontconfig_candidates",
            staticmethod(lambda family, style: ["/font.ttf"]),
        )
        monkeypatch.setattr(
            TextOverlay,
            "_resolve_face_from_path",
            staticmethod(lambda path, family, style, size: None),
        )

        assert overlay._load_system_font(20) is None
        assert text_overlay._FONT_PATH_CACHE[("Family", "Normal")] is None

    def test_fontconfig_opens_likely_files_for_instances(
        self, monkeypatch, tmp_path
    ):
        path = tmp_path / "Sitka.ttf"
        path.write_bytes(b"x")
        monkeypatch.setattr(
            text_overlay,
            "_platform_font_files",
            lambda: [("Sitka Text (TrueType)", path)],
        )
        monkeypatch.setattr(
            text_overlay,
            "_choose_platform_font",
            lambda files, family, style: [],
        )
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("fc-match runs")),
        )

        assert TextOverlay._fontconfig_candidates("Sitka Banner", "Regular") == [
            str(path)
        ]


class TestVariationTieBreaking:
    def test_exact_word_order_wins_a_tie(self):
        names = ["Bold SemiCondensed", "SemiBold Condensed"]

        assert text_overlay._best_variation(
            ["semi", "bold", "condensed"], names
        ) == ("SemiBold Condensed", 3.0)

    def test_weak_optical_size_match_uses_the_default_instance(self, monkeypatch):
        variable = _FakeFont(
            ("Segoe UI Variable", "Regular"), ["Light Text", "Semibold Text"]
        )
        monkeypatch.setattr(TextOverlay, "_try_load_font", _fake_loader([variable]))

        resolved = TextOverlay._resolve_face_from_path(
            "SegUIVar.ttf", "Segoe UI Variable Text", "Normal", 20
        )

        assert resolved == (variable, 0, None)


class TestCommonTokenCount:
    def test_counts_equal_and_truncated_tokens(self):
        assert text_overlay._common_token_count(
            ["bahnschrift", "semi"], ["bahnschrift", "semibold"]
        ) == 1.5
        assert text_overlay._common_token_count(
            ["segoe", "ui", "variable"], ["segoe", "ui", "variable", "display"]
        ) == 3.0

    def test_different_token_stops_the_count(self):
        assert text_overlay._common_token_count(
            ["segoe", "ui", "variable"], ["segoe", "fluent", "icons"]
        ) == 1.0
        assert text_overlay._common_token_count(["ab"], ["abc"]) == 0.0


class TestPlatformFaceOrdering:
    def test_regular_file_ranks_before_italic(self, tmp_path):
        regular = tmp_path / "SitkaVF.ttf"
        italic = tmp_path / "SitkaVF-Italic.ttf"
        files = [
            ("Sitka Text Italic (TrueType)", italic),
            ("Sitka Text (TrueType)", regular),
        ]

        assert text_overlay._platform_face_candidates(
            files, "Sitka Display Semibold"
        ) == [str(regular), str(italic)]
        assert text_overlay._platform_face_candidates(
            files, "Sitka Display Italic"
        ) == [str(italic), str(regular)]


class TestResolveFontFile:
    def test_custom_file_exists(self, tmp_path):
        path = tmp_path / "custom.ttf"
        path.write_bytes(b"x")

        assert TextOverlay(font_path=str(path)).resolve_font_file(20) == str(path)

    def test_custom_file_is_missing(self, tmp_path):
        overlay = TextOverlay(font_path=str(tmp_path / "gone.ttf"))

        assert overlay.resolve_font_file(20) is None

    def test_system_family_reports_its_file(self, monkeypatch):
        font = _FakeFont(("Arial", "Regular"))
        font.path = "/arial.ttf"
        monkeypatch.setattr(
            TextOverlay,
            "_load_system_font",
            lambda self, size: font,
        )

        assert TextOverlay(font_family="Arial").resolve_font_file(20) == "/arial.ttf"

    def test_unresolved_family_returns_none(self, monkeypatch):
        monkeypatch.setattr(
            TextOverlay, "_load_system_font", lambda self, size: None
        )

        assert TextOverlay(font_family="Missing").resolve_font_file(20) is None
