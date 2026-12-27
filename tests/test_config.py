"""Tests for Application configuration."""

from image_manipulator.config import AppConfig, config


class TestPresets:
    """Tests for preset resolution."""

    def test_known_preset(self):
        assert config.get_preset_dimensions("1920x1080") == (1920, 1080)

    def test_unknown_preset(self):
        assert config.get_preset_dimensions("nope") == (0, 0)

    def test_custom_is_zero(self):
        assert config.get_preset_dimensions("Custom") == (0, 0)


class TestDefaults:
    """Tests for shared defaults."""

    def test_supported_extensions_include_webp(self):
        assert ".webp" in config.valid_extensions

    def test_output_formats_match_enum(self):
        assert set(config.output_formats) == {"JPEG", "PNG", "WEBP", "BMP"}

    def test_default_output_dir(self):
        assert config.default_output_dir == "processed_images"

    def test_portrait_rotation_is_off_by_default(self):
        assert config.default_rotate_portrait_to_landscape is False

    def test_resize_is_on_and_size_limit_is_off_by_default(self):
        assert config.default_resize_enabled is True
        assert config.default_limit_file_size is False

    def test_fresh_install_defaults(self):
        assert config.default_width == 640
        assert config.default_height == 480
        assert config.default_color == "#FFA500"
        assert config.default_text == "${DD/MM/YYYY}"
        assert config.default_font_family == "Arial"
        assert config.default_font_size == 26
        assert config.default_offset_up == 40
        assert config.default_offset_left == 40

    def test_config_is_an_appconfig(self):
        assert isinstance(AppConfig(), AppConfig)


class TestDefaultOutputDirectory:
    """Results land in a visible folder on the user's Desktop."""

    def test_desktop_folder_is_preferred(self, tmp_path):
        desktop = tmp_path / "Desktop"
        desktop.mkdir()

        result = config.default_output_directory(home=str(tmp_path))

        assert result == str(desktop / "processed_images")

    def test_falls_back_to_home_without_desktop(self, tmp_path):
        result = config.default_output_directory(home=str(tmp_path))

        assert result == str(tmp_path / "processed_images")
