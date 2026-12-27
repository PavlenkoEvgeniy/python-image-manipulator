"""Tests for the resize → text → save pipeline."""

import os
from pathlib import Path

from PIL import Image

from image_manipulator import pipeline
from image_manipulator.pipeline import (
    ImageManipulator,
    _encode_image,
    _encode_within_limit,
    load_image,
)
from image_manipulator.resize import OutputFormat
from image_manipulator.text_overlay import TextOverlay


# EXIF orientation tag id
ORIENTATION_TAG = 0x0112


def _make_image(path, size=(400, 200), color="red"):
    Image.new("RGB", size, color).save(path)
    return Path(path)


class TestRender:
    """Tests for the in-memory pipeline."""

    def test_resizes_before_drawing_text(self):
        image = Image.new("RGB", (400, 200), "red")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            text_overlay=TextOverlay(text="Hi", color="#FFFFFF", font_size=20),
        )

        result = manipulator.render(image)

        assert result.size == (200, 100)
        # Text is present on the resized result
        assert result.tobytes() != image.resize(
            (200, 100), Image.Resampling.LANCZOS
        ).tobytes()

    def test_without_text_only_resizes(self):
        image = Image.new("RGB", (400, 200), "red")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            text_overlay=TextOverlay(text="   ", font_size=20),
        )

        result = manipulator.render(image)

        assert result.size == (200, 100)
        assert manipulator.has_text() is False

    def test_maintains_aspect_ratio(self):
        image = Image.new("RGB", (400, 200), "red")
        manipulator = ImageManipulator(target_width=200, target_height=200)

        assert manipulator.render(image).size == (200, 100)

    def test_can_ignore_aspect_ratio(self):
        image = Image.new("RGB", (400, 200), "red")
        manipulator = ImageManipulator(
            target_width=150,
            target_height=150,
            maintain_aspect=False,
        )

        assert manipulator.render(image).size == (150, 150)


class TestPortraitRotation:
    """Optional rotation of portrait images to landscape before resizing."""

    def test_rotates_portrait_before_resize(self):
        image = Image.new("RGB", (200, 400), "red")
        manipulator = ImageManipulator(
            target_width=400,
            target_height=400,
            rotate_portrait_to_landscape=True,
        )

        assert manipulator.render(image).size == (400, 200)

    def test_rotation_happens_before_aspect_ratio_calculation(self):
        image = Image.new("RGB", (200, 400), "red")
        manipulator = ImageManipulator(
            target_width=100,
            target_height=100,
            rotate_portrait_to_landscape=True,
        )

        # Rotated 400x200 then scaled by 0.25; without rotation it would be 50x100.
        assert manipulator.render(image).size == (100, 50)

    def test_landscape_image_is_untouched(self):
        image = Image.new("RGB", (400, 200), "red")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=200,
            rotate_portrait_to_landscape=True,
        )

        assert manipulator.render(image).size == (200, 100)

    def test_square_image_is_untouched(self):
        image = Image.new("RGB", (300, 300), "red")
        manipulator = ImageManipulator(
            target_width=300,
            target_height=300,
            rotate_portrait_to_landscape=True,
        )

        assert manipulator.render(image).size == (300, 300)

    def test_rotation_is_off_by_default(self):
        image = Image.new("RGB", (200, 400), "red")
        manipulator = ImageManipulator(target_width=400, target_height=400)

        assert manipulator.render(image).size == (200, 400)


class TestProcessPath:
    """Tests for loading from and saving to disk."""

    def test_writes_expected_filename_and_size(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        output_dir = tmp_path / "out"
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            output_format=OutputFormat.JPEG,
            text_overlay=TextOverlay(text="Hi", color="#FFFFFF", font_size=20),
        )

        result = manipulator.process_path(source, output_dir)

        assert result.success is True
        assert result.output_path == output_dir / "photo_200x100.jpg"
        assert result.output_path.is_file()
        with Image.open(result.output_path) as saved:
            assert saved.size == (200, 100)

    def test_no_text_suffix_when_text_is_blank(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            output_format=OutputFormat.PNG,
            text_overlay=TextOverlay(text=" "),
        )

        result = manipulator.process_path(source, tmp_path / "out")

        assert result.output_path.name == "photo_200x100.png"

    def test_without_dimensions_suffix(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            output_format=OutputFormat.PNG,
            add_dimensions_to_filename=False,
            text_overlay=TextOverlay(text="Hi", font_size=20),
        )

        result = manipulator.process_path(source, tmp_path / "out")

        assert result.output_path.name == "photo.png"

    def test_overwrite_keeps_original_path_and_format(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            output_format=OutputFormat.JPEG,
        )

        result = manipulator.process_path(source, tmp_path / "unused", overwrite=True)

        assert result.success is True
        assert result.output_path == source
        with Image.open(source) as saved:
            assert saved.format == "PNG"
            assert saved.size == (200, 100)

    def test_missing_file_fails(self, tmp_path):
        manipulator = ImageManipulator(target_width=100, target_height=100)
        result = manipulator.process_path(tmp_path / "missing.png", tmp_path)

        assert result.success is False
        assert "not found" in result.error

    def test_unsupported_format_fails(self, tmp_path):
        source = tmp_path / "notes.txt"
        source.write_text("hello", encoding="utf-8")
        manipulator = ImageManipulator(target_width=100, target_height=100)

        result = manipulator.process_path(source, tmp_path)

        assert result.success is False
        assert "Unsupported" in result.error

    def test_does_not_overwrite_existing_results(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        output_dir = tmp_path / "out"
        output_dir.mkdir()
        existing = output_dir / "photo_200x100.jpg"
        existing.write_bytes(b"previous result")

        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            text_overlay=TextOverlay(text="Hi", font_size=20),
        )
        result = manipulator.process_path(source, output_dir)

        assert result.success is True
        assert result.output_path == output_dir / "photo_200x100_1.jpg"
        assert existing.read_bytes() == b"previous result"

    def test_output_directory_is_created(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        nested = tmp_path / "a" / "b" / "c"
        manipulator = ImageManipulator(target_width=100, target_height=100)

        result = manipulator.process_path(source, nested)

        assert result.success is True
        assert nested.is_dir()

    def test_transparent_png_becomes_rgb_jpeg(self, tmp_path):
        source = tmp_path / "alpha.png"
        image = Image.new("RGBA", (100, 50), (0, 0, 0, 0))
        image.save(source)

        manipulator = ImageManipulator(
            target_width=100,
            target_height=50,
            output_format=OutputFormat.JPEG,
        )
        result = manipulator.process_path(source, tmp_path / "out")

        assert result.success is True
        with Image.open(result.output_path) as saved:
            assert saved.mode == "RGB"


class TestOrientation:
    """The display orientation must be baked into the output pixels."""

    def test_load_image_transposes_pixels(self, tmp_path):
        source = tmp_path / "sideways.jpg"
        image = Image.new("RGB", (400, 200), "red")
        exif = image.getexif()
        exif[ORIENTATION_TAG] = 6  # rotate 90° CW for display
        image.save(source, exif=exif)

        loaded, _ = load_image(source)

        assert loaded.size == (200, 400)

    def test_pipeline_uses_display_orientation(self, tmp_path):
        source = tmp_path / "sideways.jpg"
        image = Image.new("RGB", (400, 200), "red")
        exif = image.getexif()
        exif[ORIENTATION_TAG] = 6
        image.save(source, exif=exif)

        manipulator = ImageManipulator(
            target_width=1000,
            target_height=1000,
            output_format=OutputFormat.PNG,
        )
        result = manipulator.process_path(source, tmp_path / "out")

        assert result.success is True
        with Image.open(result.output_path) as saved:
            # Display orientation is portrait: 200x400 scaled by 2.5
            assert saved.size == (500, 1000)


class TestResizeDisabled:
    """With resizing off the original pixel size is kept."""

    def test_keeps_original_size_and_does_not_mutate_input(self):
        image = Image.new("RGB", (40, 30), "red")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=200,
            rotate_portrait_to_landscape=True,
            resize_enabled=False,
        )

        result = manipulator.render(image)

        assert result.size == (40, 30)
        assert result is not image

    def test_portrait_is_not_rotated(self):
        image = Image.new("RGB", (30, 40), "red")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=200,
            rotate_portrait_to_landscape=True,
            resize_enabled=False,
        )

        assert manipulator.render(image).size == (30, 40)

    def test_text_is_still_drawn(self):
        image = Image.new("RGB", (120, 80), "red")
        manipulator = ImageManipulator(
            target_width=400,
            target_height=400,
            resize_enabled=False,
            text_overlay=TextOverlay(text="Hi", color="#FFFFFF", font_size=20),
        )

        result = manipulator.render(image)

        assert result.size == (120, 80)
        assert result.tobytes() != image.tobytes()

    def test_no_dimensions_suffix_in_filename(self, tmp_path):
        source = _make_image(tmp_path / "photo.png")
        manipulator = ImageManipulator(
            target_width=200,
            target_height=100,
            output_format=OutputFormat.PNG,
            add_dimensions_to_filename=True,
            resize_enabled=False,
        )

        result = manipulator.process_path(source, tmp_path / "out")

        assert result.success is True
        assert result.output_path.name == "photo.png"

    def test_text_scales_with_original_when_larger_than_target(self):
        image = Image.new("RGB", (400, 300), "red")
        overlay = TextOverlay(
            text="Hi",
            color="#FFFFFF",
            font_size=20,
            offset_up=5,
            offset_left=5,
        )
        manipulator = ImageManipulator(
            target_width=100,
            target_height=75,
            resize_enabled=False,
            text_overlay=overlay,
        )

        result = manipulator.render(image)

        expected = overlay.with_scale(4).apply_text(image.copy())
        assert result.size == (400, 300)
        assert result.tobytes() == expected.tobytes()


class TestFileSizeLimit:
    """The option keeps output files no larger than their sources."""

    def test_lowers_quality_to_fit_the_source_size(self, tmp_path):
        source = tmp_path / "noise.jpg"
        noise = Image.frombytes("RGB", (64, 64), os.urandom(64 * 64 * 3))
        noise.save(source, quality=60)
        max_bytes = source.stat().st_size
        manipulator = ImageManipulator(
            target_width=64,
            target_height=64,
            resize_enabled=False,
            output_format=OutputFormat.JPEG,
            jpeg_quality=95,
            limit_file_size=True,
        )

        result = manipulator.process_path(source, tmp_path / "out")

        assert result.success is True
        assert result.output_path.stat().st_size <= max_bytes

    def test_falls_back_to_original_bytes_when_nothing_fits(self, tmp_path, caplog):
        source = tmp_path / "tiny.jpg"
        Image.new("RGB", (2, 2), "red").save(source)
        original = source.read_bytes()
        manipulator = ImageManipulator(
            target_width=200,
            target_height=200,
            output_format=OutputFormat.BMP,
            limit_file_size=True,
        )

        with caplog.at_level("WARNING", logger=pipeline.logger.name):
            result = manipulator.process_path(source, tmp_path / "out")

        assert result.success is True
        assert result.output_path.read_bytes() == original
        assert "Could not fit" in caplog.text

    def test_keeps_requested_quality_when_it_fits(self, tmp_path):
        image = Image.new("RGB", (10, 10), "red")
        data = _encode_image(image, "JPEG", 95, None)

        assert _encode_within_limit(image, "JPEG", 95, None, len(data)) == data

    def test_quality_one_is_not_reduced_further(self):
        image = Image.new("RGB", (10, 10), "red")

        assert _encode_within_limit(image, "JPEG", 1, None, 0) == _encode_image(
            image, "JPEG", 1, None
        )

    def test_returns_lowest_quality_when_it_is_still_too_large(self, monkeypatch):
        monkeypatch.setattr(
            pipeline, "_encode_image", lambda *a, **k: b"x" * 100
        )
        image = Image.new("RGB", (1, 1))

        assert len(_encode_within_limit(image, "WEBP", 95, None, 10)) == 100

    def test_binary_search_picks_the_highest_fitting_quality(self, monkeypatch):
        qualities = []

        def fake_encode(image, pil_format, jpeg_quality=95, icc_profile=None):
            qualities.append(jpeg_quality)
            return b"x" * jpeg_quality

        monkeypatch.setattr(pipeline, "_encode_image", fake_encode)
        image = Image.new("RGB", (1, 1))

        data = _encode_within_limit(image, "JPEG", 95, None, 30)

        assert len(data) == 30
        assert qualities[0] == 95
        assert qualities[1] == 1
        assert qualities[-1] == 31  # last probed quality above the fit boundary

    def test_fits_without_reencoding_when_already_small(self, monkeypatch):
        monkeypatch.setattr(pipeline, "_encode_image", lambda *a, **k: b"x" * 5)
        image = Image.new("RGB", (1, 1))

        assert _encode_within_limit(image, "PNG", 95, None, 10) == b"x" * 5
