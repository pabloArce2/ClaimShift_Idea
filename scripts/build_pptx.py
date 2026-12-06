"""Build an editable PowerPoint from the same drawing commands as the PDF deck.

Run from the repository root with: python scripts/build_pptx.py
Requires python-pptx, Pillow, and the dependencies of build_pdfs.py.
Every panel, label, paragraph line, and the demo photo is a PowerPoint object.
"""

from __future__ import annotations

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Pt

import build_pdfs as deck


OUTPUT = deck.PITCH / "ClaimShift_Pitch_Deck_Editable.pptx"


def ppt_color(color):
    return RGBColor(*(round(channel * 255) for channel in (color.red, color.green, color.blue)))


def pos(value):
    """ReportLab coordinates are points from the lower left of the slide."""
    return Pt(value)


class EditableCanvas:
    """The small ReportLab drawing API used by build_pdfs.make_deck()."""

    def __init__(self, _filename, pagesize, pageCompression=1):
        self.width, self.height = pagesize
        self.presentation = Presentation()
        self.presentation.slide_width = pos(self.width)
        self.presentation.slide_height = pos(self.height)
        self.slide = None
        self.fill_color = deck.WHITE
        self.stroke_color = deck.WHITE
        self.font_name = "CS"
        self.font_size = 18

    def _slide(self):
        if self.slide is None:
            self.slide = self.presentation.slides.add_slide(self.presentation.slide_layouts[6])
        return self.slide

    def setTitle(self, title):
        self.presentation.core_properties.title = title

    def setAuthor(self, author):
        self.presentation.core_properties.author = author

    def setFillColor(self, color):
        self.fill_color = color

    def setStrokeColor(self, color):
        self.stroke_color = color

    def setFont(self, name, size):
        self.font_name = name
        self.font_size = size

    def _shape(self, kind, x, y, width, height, fill):
        shape = self._slide().shapes.add_shape(
            kind, pos(x), pos(self.height - y - height), pos(width), pos(height)
        )
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = ppt_color(self.fill_color)
        else:
            shape.fill.background()
        shape.line.fill.background()
        return shape

    def rect(self, x, y, width, height, stroke=0, fill=1):
        return self._shape(MSO_SHAPE.RECTANGLE, x, y, width, height, fill)

    def roundRect(self, x, y, width, height, radius, stroke=0, fill=1):
        shape = self._shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, width, height, fill)
        # PPTX adjustment is relative to the shorter side, unlike ReportLab's points.
        try:
            shape.adjustments[0] = min(0.45, radius / min(width, height))
        except (IndexError, ValueError):
            pass
        return shape

    def circle(self, x, y, radius, stroke=0, fill=1):
        return self._shape(MSO_SHAPE.OVAL, x - radius, y - radius, radius * 2, radius * 2, fill)

    def line(self, x1, y1, x2, y2):
        shape = self._slide().shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            pos(x1), pos(self.height - y1), pos(x2), pos(self.height - y2)
        )
        shape.line.color.rgb = ppt_color(self.stroke_color)
        shape.line.width = Pt(1)
        return shape

    def drawString(self, x, baseline_y, value):
        # One editable text box per source line preserves the precise original wrap.
        font_size = self.font_size
        top = self.height - baseline_y - font_size * 0.94
        shape = self._slide().shapes.add_textbox(
            pos(x), pos(top), pos(self.width - x + 12), pos(font_size * 1.28)
        )
        frame = shape.text_frame
        frame.clear()
        frame.margin_left = frame.margin_right = Pt(0)
        frame.margin_top = frame.margin_bottom = Pt(0)
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.TOP
        paragraph = frame.paragraphs[0]
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = 1.0
        run = paragraph.add_run()
        run.text = value
        run.font.name = "Arial"
        run.font.size = Pt(font_size)
        run.font.bold = self.font_name.endswith("Bold")
        run.font.color.rgb = ppt_color(self.fill_color)
        return shape

    def drawImage(self, image_reader, x, y, width, height, preserveAspectRatio=False, anchor="c", mask=None):
        # The deck uses a single local demo photograph.
        photo = deck.ROOT / "Demo_Claims" / "CLM-002" / "damage-photo.png"
        with Image.open(photo) as image:
            image_width, image_height = image.size
        if preserveAspectRatio:
            scale = min(width / image_width, height / image_height)
            actual_width, actual_height = image_width * scale, image_height * scale
            if anchor == "c":
                x += (width - actual_width) / 2
                y += (height - actual_height) / 2
        else:
            actual_width, actual_height = width, height
        return self._slide().shapes.add_picture(
            str(photo), pos(x), pos(self.height - y - actual_height),
            width=pos(actual_width), height=pos(actual_height)
        )

    def linkURL(self, url, rect, relative=0):
        x1, y1, x2, y2 = rect
        area = self._shape(MSO_SHAPE.RECTANGLE, x1, y1, x2 - x1, y2 - y1, False)
        area.click_action.hyperlink.address = url

    def showPage(self):
        self._slide()
        self.slide = None

    def save(self):
        self.presentation.save(OUTPUT)


def main():
    # Reuse the deck's exact copy and coordinates; only the drawing surface changes.
    deck.canvas.Canvas = EditableCanvas
    deck.make_deck()
    print(OUTPUT)


if __name__ == "__main__":
    main()
