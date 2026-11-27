#!/usr/bin/env python3
"""Draw 'The World on Thursday' - a one-page newspaper front page that sums
up the world news of Thursday 26 November 2026 as a 1024x1024 PNG.

Everything is drawn with Pillow primitives: no photos, no network, no
randomness, so two runs produce byte-identical files.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# Canvas, colours, fonts
# --------------------------------------------------------------------------

PAGE = 1024
PAPER = (246, 241, 231)
CARD = (255, 253, 247)
INK = (26, 26, 26)
GREY = (96, 92, 84)
RULE = (26, 26, 26)

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_font(path, size):
    return ImageFont.truetype(path, size)


F_TITLE = None   # set in main, needs no draw context
F_DATE = None
F_KICKER = None
F_HEAD = None
F_BODY = None
F_FOOT = None


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def text_w(draw, s, font):
    return draw.textlength(s, font=font)


def centred(draw, cx, y, s, font, fill):
    draw.text((cx - text_w(draw, s, font) / 2, y), s, font=font, fill=fill)


def wrap(draw, s, font, width):
    """Greedy word wrap: return the list of lines that fit `width`."""
    lines = []
    current = ""
    for word in s.split():
        trial = word if not current else current + " " + word
        if text_w(draw, trial, font) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_lines(draw, x, y, lines, font, fill, leading):
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += leading
    return y


# --------------------------------------------------------------------------
# Pictograms. Each takes the draw context and the box (x, y, w, h) it may
# use, and draws one simple, recognisable symbol for its story.
# --------------------------------------------------------------------------

def pic_drone(d, x, y, w, h):
    """Quadcopter seen from the front, with an explosion burst below."""
    cx, cy = x + w // 2, y + 34
    # arms
    for dx, dy in ((-38, -16), (38, -16), (-38, 16), (38, 16)):
        d.line([cx, cy, cx + dx, cy + dy], fill=INK, width=5)
        # rotor disc at each arm end
        rx, ry = cx + dx, cy + dy
        d.ellipse([rx - 17, ry - 6, rx + 17, ry + 6], outline=INK, width=4)
    # body and camera eye
    d.rounded_rectangle([cx - 16, cy - 11, cx + 16, cy + 11], 6, fill=INK)
    d.ellipse([cx - 4, cy + 12, cx + 4, cy + 20], fill=INK)
    # burst: eight short rays around a core, just under the drone
    bx, by = cx + 8, y + h - 26
    for dx, dy in ((0, -13), (9, -9), (13, 0), (9, 9), (0, 13),
                   (-9, 9), (-13, 0), (-9, -9)):
        d.line([bx + dx * 0.45, by + dy * 0.45, bx + dx, by + dy],
               fill=(198, 74, 22), width=4)
    d.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=(232, 130, 30))


def pic_tanker(d, x, y, w, h):
    """Fuel tanker lorry with a flame above the tank."""
    base = y + h - 18
    # tank body
    d.rounded_rectangle([x + 4, base - 52, x + 82, base - 14], 16,
                        outline=INK, width=4)
    d.line([x + 20, base - 52, x + 20, base - 14], fill=INK, width=3)
    # cab
    d.polygon([(x + 86, base - 14), (x + 86, base - 40), (x + 100, base - 40),
               (x + 112, base - 26), (x + 112, base - 14)], outline=INK, width=4)
    d.rectangle([x + 90, base - 36, x + 99, base - 27], fill=(120, 170, 205))
    # wheels
    for wx in (x + 22, x + 62, x + 100):
        d.ellipse([wx - 9, base - 13, wx + 9, base + 5], fill=INK)
        d.ellipse([wx - 3, base - 7, wx + 3, base - 1], fill=CARD)
    # flame rooted on the tank roof: outer teardrop and inner core
    fx, fy = x + 44, base - 46
    d.polygon([(fx - 14, fy), (fx - 5, fy - 22), (fx + 2, fy - 34),
               (fx + 7, fy - 20), (fx + 14, fy)], fill=(224, 110, 25))
    d.polygon([(fx - 6, fy), (fx + 1, fy - 16), (fx + 7, fy)],
              fill=(245, 190, 60))


def pic_pylon(d, x, y, w, h):
    """Electricity pylon with a lightning bolt in front of it."""
    cx = x + w // 2
    top, base = y + 8, y + h - 8
    # legs and cross arms
    d.line([cx - 30, base, cx - 7, top], fill=INK, width=4)
    d.line([cx + 30, base, cx + 7, top], fill=INK, width=4)
    for t, half in ((0.30, 34), (0.52, 27), (0.74, 20)):
        yy = top + (base - top) * t
        d.line([cx - half, yy, cx + half, yy], fill=INK, width=4)
    # lattice braces
    for t0, t1 in ((0.30, 0.52), (0.52, 0.74), (0.74, 0.97)):
        ya = top + (base - top) * t0
        yb = top + (base - top) * t1
        xa = 30 - 23 * t0
        xb = 30 - 23 * t1
        d.line([cx - xa, ya, cx + xb, yb], fill=INK, width=2)
        d.line([cx + xa, ya, cx - xb, yb], fill=INK, width=2)
    # lightning bolt
    bx, by = cx + 16, y + 30
    d.polygon([(bx + 8, by), (bx - 8, by + 30), (bx + 1, by + 30),
               (bx - 6, by + 56), (bx + 14, by + 24), (bx + 4, by + 24)],
              fill=(245, 190, 40), outline=INK)


def pic_mine(d, x, y, w, h):
    """Hill with a dark mine entrance and flood water at its foot."""
    base = y + h - 26
    # hill
    d.polygon([(x + 4, base), (x + w // 2, y + 8), (x + w - 4, base)],
              fill=(148, 122, 84))
    # entrance arch
    ex, ew = x + w // 2, 34
    d.pieslice([ex - ew // 2, base - 44, ex + ew // 2, base - 10],
               180, 360, fill=(30, 26, 22))
    d.rectangle([ex - ew // 2, base - 27, ex + ew // 2, base - 8],
                fill=(30, 26, 22))
    # timber props at the mouth
    d.line([ex - ew // 2 + 3, base - 40, ex - ew // 2 + 3, base - 8],
           fill=(90, 64, 40), width=4)
    d.line([ex + ew // 2 - 3, base - 40, ex + ew // 2 - 3, base - 8],
           fill=(90, 64, 40), width=4)
    # flood water: three wavy strokes
    for i, wy in enumerate((base + 4, base + 13, base + 22)):
        pts = []
        for px in range(x + 8, x + w - 6, 6):
            pts.append((px, wy + (3 if (px // 6 + i) % 2 else -3)))
        d.line(pts, fill=(46, 110, 180), width=4)


def pic_balloon(d, x, y, w, h):
    """Parade balloon held down by strings, rain cloud beside it."""
    cx, cy = x + 66, y + 44
    # balloon envelope with stripes
    d.ellipse([cx - 32, cy - 34, cx + 32, cy + 34], fill=(206, 64, 74))
    d.line([cx - 14, cy - 31, cx - 14, cy + 31], fill=(246, 241, 231), width=4)
    d.line([cx + 14, cy - 31, cx + 14, cy + 31], fill=(246, 241, 231), width=4)
    # strings and basket
    d.line([cx - 18, cy + 30, cx - 6, cy + 58], fill=INK, width=3)
    d.line([cx + 18, cy + 30, cx + 6, cy + 58], fill=INK, width=3)
    d.polygon([(cx - 10, cy + 58), (cx + 10, cy + 58), (cx + 7, cy + 74),
               (cx - 7, cy + 74)], fill=(140, 96, 52))
    # storm cloud with rain, upper left, clear of the envelope
    gx, gy = x + 16, y + 12
    d.ellipse([gx - 20, gy - 10, gx + 8, gy + 10], fill=(110, 116, 124))
    d.ellipse([gx - 6, gy - 18, gx + 22, gy + 8], fill=(110, 116, 124))
    d.rectangle([gx - 20, gy, gx + 22, gy + 10], fill=(110, 116, 124))
    for rx in (gx - 12, gx + 1, gx + 14):
        d.line([rx, gy + 18, rx - 5, gy + 32], fill=(46, 110, 180), width=4)


def pic_chart(d, x, y, w, h):
    """Three falling bars with a down arrow: migration dropping."""
    base = y + h - 16
    left = x + 14
    d.line([left, y + 8, left, base], fill=INK, width=4)
    d.line([left, base, x + w - 8, base], fill=INK, width=4)
    heights = (66, 44, 22)
    for i, bh in enumerate(heights):
        bx = left + 16 + i * 30
        d.rectangle([bx, base - bh, bx + 20, base], fill=(70, 110, 160))
    # arrow sweeping down over the bars
    d.line([left + 20, y + 22, left + 52, y + 44, x + w - 22, base - 26],
           fill=(198, 74, 22), width=5)
    ax, ay = x + w - 22, base - 26
    d.polygon([(ax + 4, ay - 12), (ax + 6, ay + 6), (ax - 10, ay + 2)],
              fill=(198, 74, 22))


# --------------------------------------------------------------------------
# Page composition
# --------------------------------------------------------------------------

STORIES = [
    {
        "kicker": "KUWAIT · MIDDLE EAST",
        "colour": (140, 47, 27),
        "headline": "Drone strike kills two Italian technicians",
        "summary": "Kuwait downed several Iranian drones; Italy confirmed two "
                   "Rheinmetall technicians died. Tehran denies any role.",
        "pic": pic_drone,
    },
    {
        "kicker": "EGYPT · AFRICA",
        "colour": (163, 84, 10),
        "headline": "Tanker explosion kills 31 on Cairo ring road",
        "summary": "A car hit a fuel tanker in Giza; it exploded, burning 27 "
                   "vehicles. The driver was held; MPs demand answers.",
        "pic": pic_tanker,
    },
    {
        "kicker": "UKRAINE · EUROPE",
        "colour": (32, 81, 143),
        "headline": "Zelenskiy warns of new mass strike on grid",
        "summary": "President Zelenskiy said Russia is finishing preparations "
                   "for a huge strike on energy sites in the coming days.",
        "pic": pic_pylon,
    },
    {
        "kicker": "INDONESIA · ASIA",
        "colour": (30, 110, 82),
        "headline": "Search for miners trapped in flooded mine",
        "summary": "Rescuers search a flooded illegal gold mine in Bogor, "
                   "West Java, after a river overflowed amid torrential rain.",
        "pic": pic_mine,
    },
    {
        "kicker": "NEW YORK · AMERICAS",
        "colour": (106, 61, 153),
        "headline": "Macy's parade postponed, first time in 100 years",
        "summary": "A storm forced the 100th Macy's Thanksgiving Day Parade "
                   "to move to Saturday - the first postponement in its history.",
        "pic": pic_balloon,
    },
    {
        "kicker": "BRITAIN · EUROPE",
        "colour": (55, 71, 79),
        "headline": "Net migration falls to 77,000, lowest since 1997",
        "summary": "ONS: net migration in the year to June 2026 fell to "
                   "77,000 - the lowest since 1997 outside the pandemic.",
        "pic": pic_chart,
    },
]


def draw_panel(d, px, py, pw, ph, story):
    d.rounded_rectangle([px, py, px + pw, py + ph], 8, fill=CARD,
                        outline=INK, width=2)
    # kicker strip
    d.rounded_rectangle([px, py, px + pw, py + 34], 8, fill=story["colour"])
    d.rectangle([px, py + 20, px + pw, py + 34], fill=story["colour"])
    d.text((px + 14, py + 7), story["kicker"], font=F_KICKER,
           fill=(255, 255, 255))
    # headline, up to two lines
    lines = wrap(d, story["headline"], F_HEAD, pw - 28)
    draw_lines(d, px + 14, py + 46, lines[:2], F_HEAD, INK, 30)
    # divider
    d.line([px + 14, py + 112, px + pw - 14, py + 112], fill=GREY, width=2)
    # pictogram left, summary right
    story["pic"](d, px + 14, py + 122, 118, ph - 134)
    body = wrap(d, story["summary"], F_BODY, pw - 160)
    draw_lines(d, px + 146, py + 126, body[:5], F_BODY, INK, 25)


def build_image():
    global F_TITLE, F_DATE, F_KICKER, F_HEAD, F_BODY, F_FOOT
    F_TITLE = load_font(SERIF_BOLD, 64)
    F_DATE = load_font(SANS_BOLD, 30)
    F_KICKER = load_font(SANS_BOLD, 19)
    F_HEAD = load_font(SANS_BOLD, 25)
    F_BODY = load_font(SANS, 19)
    F_FOOT = load_font(SANS, 13)

    img = Image.new("RGB", (PAGE, PAGE), PAPER)
    d = ImageDraw.Draw(img)
    cx = PAGE // 2

    # masthead
    d.rectangle([32, 22, PAGE - 32, 25], fill=RULE)
    d.rectangle([32, 29, PAGE - 32, 30], fill=RULE)
    centred(d, cx, 40, "The World on Thursday", F_TITLE, INK)
    centred(d, cx, 116, "Six stories from around the globe, on one page",
            F_FOOT, GREY)
    # date band
    d.rectangle([32, 138, PAGE - 32, 184], fill=INK)
    centred(d, cx, 146, "THURSDAY, 26 NOVEMBER 2026", F_DATE,
            (255, 255, 255))

    # six panels, two columns by three rows
    margin, gap = 32, 16
    pw = (PAGE - 2 * margin - gap) // 2
    ph, vgap, top = 252, 14, 206
    for i, story in enumerate(STORIES):
        px = margin + (i % 2) * (pw + gap)
        py = top + (i // 2) * (ph + vgap)
        draw_panel(d, px, py, pw, ph, story)

    centred(d, cx, 998, "Drawn from reports by Reuters, AP and the ONS",
            F_FOOT, GREY)
    return img


def main(argv):
    if len(argv) > 1:
        out_path = argv[1]
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        out_path = os.path.join(out_dir, "entry.png")
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)
    img = build_image()
    img.save(out_path, format="PNG")
    print("wrote %s (%d bytes)" % (out_path, os.path.getsize(out_path)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
