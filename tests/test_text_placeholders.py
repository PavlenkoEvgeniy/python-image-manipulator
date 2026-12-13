"""Tests for date/time placeholders in the text overlay."""

from datetime import datetime

from PIL import Image

from image_manipulator.text_overlay import TextOverlay, expand_placeholders

MOMENT = datetime(2026, 12, 11, 8, 43, 5)


class TestExpandPlaceholders:
    def test_date_only(self):
        assert expand_placeholders("${DD/MM/YYYY}", now=MOMENT) == "11/12/2026"

    def test_date_and_time(self):
        assert (
            expand_placeholders("${DD/MM/YYYY HH:II}", now=MOMENT)
            == "11/12/2026 08:43"
        )

    def test_every_token(self):
        assert (
            expand_placeholders("${YYYY}-${YY}-${MM}-${DD} ${HH}:${II}:${SS}", now=MOMENT)
            == "2026-26-12-11 08:43:05"
        )

    def test_text_without_placeholders_is_unchanged(self):
        assert expand_placeholders("Hello world", now=MOMENT) == "Hello world"

    def test_unknown_placeholders_stay_literal(self):
        assert expand_placeholders("${NAME} ${}", now=MOMENT) == "${NAME} ${}"

    def test_multiple_and_surrounding_text(self):
        assert (
            expand_placeholders("Photo ${DD}.${MM}.${YYYY}", now=MOMENT)
            == "Photo 11.12.2026"
        )

    def test_defaults_to_the_current_time(self):
        expanded = expand_placeholders("${YYYY}")
        assert expanded == str(datetime.now().year)


class TestRenderedPlaceholders:
    def test_draws_the_expanded_date_instead_of_the_tokens(self):
        image = Image.new("RGB", (240, 80), "black")
        overlay = TextOverlay(
            text="${DD/MM/YYYY}",
            color="#FFFFFF",
            font_size=20,
            position="top left",
            offset_up=0,
            offset_left=0,
        )

        result = overlay.apply_text(image)

        assert result is not None
        assert result.tobytes() != image.tobytes()

    def test_italic_uses_the_expanded_text(self, monkeypatch):
        captured = {}

        def fake_italic(self, img, x, y, width, height, ox, oy, font, stroke, text):
            captured["text"] = text

        monkeypatch.setattr(TextOverlay, "_draw_italic_text", fake_italic)
        overlay = TextOverlay(text="${YYYY}", font_style="Italic", font_size=20)

        result = overlay.apply_text(Image.new("RGB", (80, 40), "black"))

        assert result is not None
        assert captured["text"] == str(datetime.now().year)
