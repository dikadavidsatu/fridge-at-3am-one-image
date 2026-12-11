#!/usr/bin/env python3
"""Draw the one image for make.fun "One Image: The Fridge at 3 A.M.".

A single 1024x1024 PNG, drawn from scratch with Pillow: the inside of a
fridge at 3 a.m. where the food is living its secret night life.

The joke, readable at thumbnail size in one frame:
  * centre shelf -- the leftovers are holding a meeting, one tub on a
    podium addressing the circle;
  * right -- the milk carton stands guard with a flashlight;
  * bottom left -- the cake, a big bite taken out of it, pretending
    it was never touched;
  * bottom right -- the pickles are playing poker in their jar.
No words carry the joke; the only text is the clock face reading 3:00.

Deterministic: fixed seed, no clock, no network, no input files.
Run:  python3 draw_fridge.py   (writes entry.png next to this file)
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W = H = 1024
OUT = Path(__file__).resolve().parent / "entry.png"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

rng = random.Random(20261211)


# ---------------------------------------------------------------- palette
INK = (8, 18, 30)            # near-black outline
WALL_TOP = (23, 52, 74)
WALL_BOT = (7, 17, 29)
SHELF_TOP = (52, 96, 120)
SHELF_FACE = (30, 60, 79)
SHELF_EDGE = (126, 178, 199)
BULB = (255, 214, 130)
BULB_CORE = (255, 244, 200)
BEAM = (255, 216, 140)
MIST = (190, 220, 235)

FONT_BOLD = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 34)


# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(size, top, bottom):
    """Vertical gradient image."""
    img = Image.new("RGB", size)
    px = img.load()
    h = size[1]
    for y in range(h):
        c = lerp(top, bottom, y / max(1, h - 1))
        for x in range(size[0]):
            px[x, y] = c
    return img


def glow_layer(size, cx, cy, radius, color, peak=200):
    """Radial glow, brightest at the centre, fading to transparent."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(peak * (1 - i / steps) ** 1.6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(18))


def soft_shadow(base, box, blur=10, alpha=110):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=(0, 0, 0, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def eyes(d, cx, cy, dx, dy, r=11, look=(0, 0), lids=None):
    """A pair of eyes. ``look`` shifts the pupils; ``lids`` (0..1) lowers lids."""
    for sx in (-1, 1):
        ex = cx + sx * dx
        d.ellipse([ex - r, cy - r, ex + r, cy + r], fill=(255, 255, 255),
                  outline=INK, width=3)
        px, py = ex + look[0], cy + look[1]
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=INK)
        d.ellipse([px - 2, py - 3, px + 1, py], fill=(255, 255, 255))
        if lids:
            d.ellipse([ex - r - 2, cy - r - 4, ex + r + 2,
                       cy - r + 2 * r * lids], fill=(0, 0, 0, 0))


def brow(d, cx, cy, dx, r=13, angry=False, sad=False):
    for sx in (-1, 1):
        x0 = cx + sx * dx - r
        x1 = cx + sx * dx + r
        if angry:      # inner ends down
            d.line([x0, cy - 4, x1, cy + 8] if sx < 0 else [x0, cy + 8, x1, cy - 4],
                   fill=INK, width=5)
        elif sad:      # inner ends up
            d.line([x0, cy + 6, x1, cy - 4] if sx < 0 else [x0, cy - 4, x1, cy + 6],
                   fill=INK, width=5)


def mouth(d, cx, cy, w=26, kind="smile"):
    if kind == "smile":
        d.arc([cx - w, cy - 12, cx + w, cy + 22], 15, 165, fill=INK, width=5)
    elif kind == "open":       # talking / gasping
        d.ellipse([cx - 11, cy - 6, cx + 11, cy + 16], fill=(90, 20, 25),
                  outline=INK, width=3)
    elif kind == "flat":
        d.line([cx - w, cy, cx + w, cy], fill=INK, width=5)
    elif kind == "sheepish":   # small crooked smile
        d.arc([cx - w, cy - 16, cx + w, cy + 14], 30, 170, fill=INK, width=5)
        d.line([cx + w - 4, cy - 2, cx + w + 8, cy - 10], fill=INK, width=4)
    elif kind == "smirk":
        d.arc([cx - w, cy - 14, cx + w, cy + 12], 20, 160, fill=INK, width=5)


def arm(d, x0, y0, x1, y1, color, width=9):
    d.line([x0, y0, x1, y1], fill=color, width=width + 4)
    d.line([x0, y0, x1, y1], fill=INK, width=width + 4)  # placeholder
    d.line([x0, y0, x1, y1], fill=color, width=width)


def rounded(d, box, rad, fill, outline=None, width=4):
    d.rounded_rectangle(box, radius=rad, fill=fill,
                        outline=outline if outline else INK, width=width)


# ---------------------------------------------------------------- scene
img = vgrad((W, H), WALL_TOP, WALL_BOT).convert("RGBA")
d = ImageDraw.Draw(img)

# --- fridge walls: side panels + ceiling + back-wall shading -------------
d.rectangle([0, 0, 64, H], fill=(10, 26, 40, 255))
d.rectangle([W - 64, 0, W, H], fill=(10, 26, 40, 255))
d.rectangle([64, 0, W - 64, 46], fill=(13, 32, 48, 255))
d.line([64, 0, 64, H], fill=(70, 110, 135), width=3)
d.line([W - 64, 0, W - 64, H], fill=(70, 110, 135), width=3)
# faint vertical ribs on the back wall
for x in (300, 700):
    d.line([x, 46, x, H], fill=(16, 38, 55), width=6)
# cold blue wash at the bottom
img.alpha_composite(glow_layer((W, H), 512, 1080, 700, (40, 90, 130), 70))

# --- clock on the back wall: 3:00 a.m. ------------------------------------
cx, cy, cr = 168, 128, 46
d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(232, 238, 240),
          outline=INK, width=4)
d.ellipse([cx - cr + 8, cy - cr + 8, cx + cr - 8, cy + cr - 8],
          outline=(120, 130, 135), width=2)
for ang, num in ((90, "12"), (0, "3"), (270, "6"), (180, "9")):
    a = math.radians(ang)
    tx = cx + int(math.cos(a) * (cr - 18)) - 8
    ty = cy - int(math.sin(a) * (cr - 18)) - 9
    d.text((tx, ty), num, font=ImageFont.truetype(
        str(FONT_DIR / "DejaVuSans-Bold.ttf"), 17), fill=INK)
d.line([cx, cy, cx + cr - 16, cy], fill=INK, width=5)   # hour hand -> 3
d.line([cx, cy, cx, cy - cr + 14], fill=INK, width=4)   # minute hand -> 12
d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=INK)

# --- bulb + light ----------------------------------------------------------
img.alpha_composite(glow_layer((W, H), 512, 64, 420, (255, 200, 100), 150))
img.alpha_composite(glow_layer((W, H), 512, 64, 180, (255, 230, 160), 170))
d = ImageDraw.Draw(img)
# light cone down the middle
cone = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(cone)
cd.polygon([(470, 78), (554, 78), (760, 940), (264, 940)], fill=BEAM + (26,))
cone = cone.filter(ImageFilter.GaussianBlur(30))
img.alpha_composite(cone)
d = ImageDraw.Draw(img)
# bulb housing + bulb
d.rounded_rectangle([476, 46, 548, 74], radius=8, fill=(60, 70, 80),
                    outline=INK, width=3)
d.ellipse([484, 66, 540, 122], fill=BULB_CORE, outline=INK, width=3)
d.ellipse([500, 78, 524, 104], fill=(255, 255, 255))
d.line([492, 118, 532, 118], fill=INK, width=3)

# --- shelves ---------------------------------------------------------------
def shelf(y, x0=70, x1=954):
    d.rectangle([x0, y, x1, y + 16], fill=SHELF_FACE, outline=INK, width=3)
    d.rectangle([x0, y, x1, y + 6], fill=SHELF_TOP)
    d.line([x0, y + 2, x1, y + 2], fill=SHELF_EDGE, width=2)
    d.rectangle([x0, y + 16, x1, y + 30], fill=(0, 0, 0, 70))


SHELF1, SHELF2, SHELF3 = 330, 606, 862

# =====================================================================
# TOP SHELF (y 90..330): sleepy background food, softly lit
# =====================================================================
# egg carton: eggs asleep under a blanket of calm
soft_shadow(img, [150, 268, 330, 292], blur=8, alpha=90)
d = ImageDraw.Draw(img)
d.rounded_rectangle([150, 226, 336, 282], radius=14, fill=(176, 140, 96),
                    outline=INK, width=4)
for i, ex in enumerate((180, 226, 272, 312)):
    d.ellipse([ex - 15, 196, ex + 15, 232], fill=(245, 238, 220),
              outline=INK, width=3)
    # closed sleepy eyes
    d.arc([ex - 8, 206, ex + 1, 216], 200, 340, fill=INK, width=3)
    d.arc([ex - 1, 206, ex + 8, 216], 200, 340, fill=INK, width=3)
# jam jar with a dozing face
soft_shadow(img, [380, 268, 470, 292], blur=8, alpha=90)
d = ImageDraw.Draw(img)
d.rounded_rectangle([392, 176, 462, 282], radius=16, fill=(196, 74, 74),
                    outline=INK, width=4)
d.rectangle([398, 158, 456, 182], fill=(212, 175, 120), outline=INK, width=3)
d.ellipse([404, 210, 450, 246], fill=(240, 214, 180), outline=INK, width=3)
eyes(d, 427, 222, 12, 0, r=6, lids=0.9)
mouth(d, 427, 240, w=8, kind="flat")
# tall condiment bottles, one peeking
for bx, bc, bh in ((500, (214, 128, 52), 128), (560, (190, 60, 60), 108),
                   (618, (90, 140, 80), 118)):
    soft_shadow(img, [bx - 4, 268, bx + 44, 290], blur=8, alpha=90)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([bx, 282 - bh, bx + 40, 282], radius=12, fill=bc,
                        outline=INK, width=4)
    d.rectangle([bx + 8, 282 - bh - 18, bx + 32, 282 - bh + 2],
                fill=(40, 40, 44), outline=INK, width=3)
    eyes(d, bx + 20, 282 - bh + 52, 9, 0, r=5, lids=0.9)
# butter dish, lid ajar, butter asleep
soft_shadow(img, [700, 268, 850, 292], blur=8, alpha=90)
d = ImageDraw.Draw(img)
d.rounded_rectangle([706, 238, 842, 282], radius=10, fill=(220, 228, 235),
                    outline=INK, width=4)
d.rounded_rectangle([722, 214, 826, 244], radius=8, fill=(250, 222, 120),
                    outline=INK, width=3)
d.arc([748, 222, 758, 230], 200, 340, fill=INK, width=3)
d.arc([768, 222, 778, 230], 200, 340, fill=INK, width=3)
# a wedge of cheese, wide awake, watching the meeting below
soft_shadow(img, [872, 268, 950, 292], blur=8, alpha=90)
d = ImageDraw.Draw(img)
d.polygon([(868, 282), (868, 214), (946, 282)], fill=(248, 205, 80),
          outline=INK)
d.polygon([(868, 282), (868, 214), (946, 282)], outline=INK, width=4)
for hx, hy in ((890, 262), (908, 244), (922, 268)):
    d.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=(210, 160, 40),
              outline=INK, width=2)
eyes(d, 894, 240, 8, 0, r=5)
shelf(SHELF1)

# =====================================================================
# MIDDLE SHELF (y 346..606): THE LEFTOVERS' MEETING
# =====================================================================
# little flip chart behind the speaker: a doodle of the moon + a fork
d.polygon([(296, 352), (436, 352), (420, 442), (312, 442)], fill=(238, 232, 210),
          outline=INK, width=4)
d.ellipse([330, 366, 358, 394], fill=(250, 222, 120), outline=INK, width=3)
d.line([392, 368, 392, 414], fill=INK, width=4)
d.line([384, 380, 400, 380], fill=INK, width=4)
d.line([386, 370, 398, 370], fill=INK, width=3)
d.line([386, 414, 398, 414], fill=INK, width=3)

def tub(cx, base_y, w, h, body, lid, face_cy, look=(0, 0), mood="smile",
        arms=None):
    """A leftover tub standing on the shelf; base_y is its bottom."""
    x0, x1 = cx - w // 2, cx + w // 2
    y0 = base_y - h
    soft_shadow(img, [x0 - 6, base_y - 6, x1 + 6, base_y + 4], blur=7, alpha=95)
    d = ImageDraw.Draw(img)
    # body, slightly tapered
    d.polygon([(x0 + 4, y0 + 16), (x1 - 4, y0 + 16), (x1 - 10, base_y),
               (x0 + 10, base_y)], fill=body, outline=INK)
    d.polygon([(x0 + 4, y0 + 16), (x1 - 4, y0 + 16), (x1 - 10, base_y),
               (x0 + 10, base_y)], outline=INK, width=4)
    d.rounded_rectangle([x0 - 6, y0, x1 + 6, y0 + 22], radius=10, fill=lid,
                        outline=INK, width=4)
    # label patch
    d.rounded_rectangle([cx - 26, face_cy + 26, cx + 26, face_cy + 52],
                        radius=6, fill=(245, 240, 225), outline=INK, width=2)
    eyes(d, cx, face_cy, 17, 0, r=10, look=look)
    mouth(d, cx, face_cy + 16, w=20, kind=mood)
    if arms == "up":
        arm(d, x0 + 8, y0 + 46, x0 - 22, y0 + 6, body)
        arm(d, x1 - 8, y0 + 46, x1 + 22, y0 + 6, body)
    elif arms == "side":
        arm(d, x0 + 8, y0 + 50, x0 - 16, y0 + 78, body)
        arm(d, x1 - 8, y0 + 50, x1 + 16, y0 + 78, body)
    return (x0, y0, x1, base_y)


# the circle, all eyes on the speaker at centre-left
tub(210, SHELF2, 96, 96, (146, 196, 130), (90, 150, 90), 500, look=(6, -2))
tub(300, SHELF2, 88, 84, (240, 170, 110), (200, 120, 60), 516, look=(5, -2))
tub(560, SHELF2, 92, 90, (150, 170, 220), (90, 120, 180), 508, look=(-6, -2))
tub(652, SHELF2, 84, 80, (235, 150, 160), (190, 100, 115), 520, look=(-6, -2))
# the speaker, on a jam-jar podium, arms raised
d = ImageDraw.Draw(img)
d.rounded_rectangle([392, 540, 468, 606], radius=8, fill=(196, 74, 74),
                    outline=INK, width=4)
d.rectangle([398, 526, 462, 544], fill=(212, 175, 120), outline=INK, width=3)
tub(430, 526, 108, 104, (250, 210, 90), (220, 160, 40), 448, look=(0, -3),
    mood="open", arms="up")
# a couple of crumbs / a dropped lid on the shelf, mid-meeting chaos
d.ellipse([330, 592, 344, 600], fill=(200, 170, 90), outline=INK, width=2)
d.ellipse([600, 596, 610, 602], fill=(200, 170, 90), outline=INK, width=2)
shelf(SHELF2)

# --- MILK CARTON, standing guard at the right ------------------------------
# it stands on the middle shelf's right end, flashlight sweeping left
mx0, mx1 = 760, 872
my1 = SHELF2  # feet on the shelf
my0 = my1 - 218
soft_shadow(img, [mx0 - 8, my1 - 6, mx1 + 8, my1 + 4], blur=8, alpha=100)
d = ImageDraw.Draw(img)
# flashlight beam first (behind the carton), sweeping left across the meeting
beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(beam)
bd.polygon([(770, 462), (768, 506), (540, 552), (540, 452)], fill=BEAM + (72,))
beam = beam.filter(ImageFilter.GaussianBlur(12))
img.alpha_composite(beam)
d = ImageDraw.Draw(img)
# carton body
d.polygon([(mx0 + 6, my0 + 52), (mx1 - 6, my0 + 52), (mx1, my1),
           (mx0, my1)], fill=(244, 246, 248), outline=INK)
d.polygon([(mx0 + 6, my0 + 52), (mx1 - 6, my0 + 52), (mx1, my1),
           (mx0, my1)], outline=INK, width=4)
# gable top
d.polygon([(mx0 + 6, my0 + 52), (mx0 + 28, my0), (mx1 - 28, my0),
           (mx1 - 6, my0 + 52)], fill=(226, 234, 240), outline=INK)
d.polygon([(mx0 + 6, my0 + 52), (mx0 + 28, my0), (mx1 - 28, my0),
           (mx1 - 6, my0 + 52)], outline=INK, width=4)
d.line([mx0 + 28, my0, mx1 - 28, my0], fill=INK, width=4)
# blue label band
d.rectangle([mx0 + 2, my0 + 118, mx1 - 2, my0 + 168], fill=(52, 110, 190))
milk_font = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 30)
tw = d.textlength("MILK", font=milk_font)
d.text((816 - tw / 2, my0 + 128), "MILK", font=milk_font,
       fill=(255, 255, 255))
# stern face above the label
eyes(d, 816, my0 + 88, 20, 0, r=12, look=(-4, 0))
brow(d, 816, my0 + 66, 20, angry=True)
mouth(d, 816, my0 + 108, w=18, kind="flat")
# guard arm akimbo + flashlight arm
arm(d, mx1 - 4, my0 + 150, mx1 + 26, my0 + 196, (244, 246, 248))
arm(d, mx0 + 4, my0 + 150, mx0 - 26, my0 + 178, (244, 246, 248))
# flashlight in the left hand
d.rounded_rectangle([mx0 - 62, my0 + 164, mx0 - 24, my0 + 196], radius=9,
                    fill=(60, 64, 70), outline=INK, width=3)
d.ellipse([mx0 - 68, my0 + 168, mx0 - 52, my0 + 192], fill=BULB_CORE,
          outline=INK, width=3)
# little cap
d.rounded_rectangle([mx0 + 44, my0 - 16, mx0 + 68, my0 + 2], radius=5,
                    fill=(52, 110, 190), outline=INK, width=3)

# =====================================================================
# BOTTOM SHELF (y 622..862): CAKE (left) + PICKLES' POKER (right)
# =====================================================================
# --- the cake, pretending it was never touched ---------------------------
# plate
soft_shadow(img, [130, 820, 420, 852], blur=9, alpha=100)
d = ImageDraw.Draw(img)
d.ellipse([128, 800, 428, 850], fill=(228, 234, 238), outline=INK, width=4)
d.ellipse([158, 812, 398, 838], fill=(200, 210, 216), outline=INK, width=2)
# cake slice: a wedge with pink frosting, a bite out of the top corner
cx0, cx1 = 185, 365
cy_top, cy_bot = 700, 812
d.polygon([(cx0, cy_bot), (cx0, cy_top + 16), (cx1, cy_top + 52),
           (cx1, cy_bot)], fill=(250, 214, 170), outline=INK)
d.polygon([(cx0, cy_bot), (cx0, cy_top + 16), (cx1, cy_top + 52),
           (cx1, cy_bot)], outline=INK, width=4)
# frosting along the sloped top
d.polygon([(cx0, cy_top + 16), (cx1, cy_top + 52), (cx1, cy_top + 70),
           (cx0, cy_top + 34)], fill=(240, 130, 165), outline=INK)
d.polygon([(cx0, cy_top + 16), (cx1, cy_top + 52), (cx1, cy_top + 70),
           (cx0, cy_top + 34)], outline=INK, width=4)
# frosting drips
for dx, dl in ((208, 24), (248, 30), (290, 20), (326, 26)):
    d.rounded_rectangle([dx, cy_top + 40, dx + 15, cy_top + 40 + dl],
                        radius=7, fill=(240, 130, 165), outline=INK, width=3)
# THE BITE: a small chunk missing from the top-right corner only
d.ellipse([cx1 - 34, cy_top + 44, cx1 + 2, cy_top + 80], fill=WALL_BOT)
d.ellipse([cx1 - 34, cy_top + 44, cx1 + 2, cy_top + 80], outline=INK, width=4)
d.ellipse([cx1 - 24, cy_top + 62, cx1 - 2, cy_top + 82], fill=(250, 214, 170))
# cherry on top, looking nervous
d.ellipse([238, cy_top - 6, 272, cy_top + 28], fill=(200, 30, 50),
          outline=INK, width=3)
d.arc([258, cy_top - 22, 282, cy_top + 2], 200, 340, fill=INK, width=3)
eyes(d, 255, cy_top + 12, 6, 0, r=4)
# cake's guilty face on the front: eyes slid sideways, sheepish smile
eyes(d, 262, cy_top + 92, 22, 0, r=12, look=(9, 0))
brow(d, 262, cy_top + 70, 22, sad=True)
mouth(d, 262, cy_top + 118, w=20, kind="sheepish")
# crumbs + the fork, leaning on the plate
for crx, cry in ((386, 836), (402, 824), (372, 846), (418, 838)):
    d.ellipse([crx, cry, crx + 8, cry + 6], fill=(240, 130, 165),
              outline=INK, width=2)
# fork: handle + head with three tines, leaning on the plate's right edge
d.line([436, 706, 398, 806], fill=INK, width=11)
d.line([436, 706, 398, 806], fill=(210, 214, 218), width=6)
d.polygon([(428, 700), (452, 692), (442, 716), (436, 720), (430, 712)],
          fill=(210, 214, 218), outline=INK)
for k, off in enumerate((-7, 0, 7)):
    d.line([440 + off, 694, 434 + off, 676], fill=(210, 214, 218), width=4)

# --- the pickles' poker game ----------------------------------------------
# jar on the right
jx0, jx1 = 640, 830
jy0, jy1 = 664, 856
soft_shadow(img, [jx0 - 8, jy1 - 8, jx1 + 8, jy1 + 4], blur=9, alpha=100)
d = ImageDraw.Draw(img)
d.rounded_rectangle([jx0, jy0, jx1, jy1], radius=18,
                    fill=(190, 220, 190, 210), outline=INK, width=4)
# brine
d.rounded_rectangle([jx0 + 6, jy0 + 34, jx1 - 6, jy1 - 6], radius=14,
                    fill=(150, 190, 110, 170))
# pickle players peeking over the rim, holding cards
for px, py, tilt in ((688, jy0 + 6, -1), (742, jy0 - 2, 0), (792, jy0 + 8, 1)):
    d.ellipse([px - 24, py - 26, px + 24, py + 34], fill=(96, 160, 70),
              outline=INK, width=4)
    # pickle bumps
    for bx, by in ((-12, -8), (10, 4), (-4, 16)):
        d.ellipse([px + bx - 4, py + by - 4, px + bx + 4, py + by + 4],
                  fill=(80, 140, 58), outline=INK, width=2)
    eyes(d, px, py - 2, 10, 0, r=6, look=(tilt * 3, 0))
    mouth(d, px, py + 12, w=9, kind="smirk")
# two tiny playing cards fanned in the middle pickle's "hands"
d.rounded_rectangle([726, jy0 - 46, 752, jy0 - 8], radius=4,
                    fill=(250, 250, 245), outline=INK, width=3)
d.rounded_rectangle([748, jy0 - 42, 772, jy0 - 4], radius=4,
                    fill=(250, 250, 245), outline=INK, width=3)
d.text((732, jy0 - 40), "A", font=ImageFont.truetype(
    str(FONT_DIR / "DejaVuSans-Bold.ttf"), 20), fill=(200, 30, 50))
d.text((754, jy0 - 36), "K", font=ImageFont.truetype(
    str(FONT_DIR / "DejaVuSans-Bold.ttf"), 20), fill=INK)
# poker chips: pickle slices stacked on the shelf beside the jar
for i, (chx, chy) in enumerate(((856, 838), (880, 838), (868, 822))):
    d.ellipse([chx, chy, chx + 30, chy + 16], fill=(110, 175, 80),
              outline=INK, width=3)
    d.ellipse([chx + 8, chy + 4, chx + 22, chy + 12], fill=(80, 140, 58))
# jar lid, flipped off and lying beside it
d.ellipse([600, 840, 648, 856], fill=(212, 175, 120), outline=INK, width=3)
shelf(SHELF3)

# =====================================================================
# FRIDGE FLOOR (y 878..1024): a carrot asleep under a lettuce blanket
# =====================================================================
soft_shadow(img, [200, 960, 560, 992], blur=10, alpha=110)
d = ImageDraw.Draw(img)
# carrot lying down
d.polygon([(220, 936), (520, 936), (540, 952), (220, 968)], fill=(240, 130, 50),
          outline=INK)
d.polygon([(220, 936), (520, 936), (540, 952), (220, 968)], outline=INK, width=4)
d.line([540, 952, 570, 944], fill=(90, 160, 70), width=5)
d.line([540, 952, 566, 962], fill=(90, 160, 70), width=5)
# lettuce blanket over its middle
d.polygon([(330, 930), (430, 930), (440, 972), (320, 972)], fill=(120, 190, 100),
          outline=INK)
d.polygon([(330, 930), (430, 930), (440, 972), (320, 972)], outline=INK, width=3)
# sleepy face at the carrot's left end
d.arc([238, 940, 248, 948], 200, 340, fill=INK, width=3)
d.arc([258, 940, 268, 948], 200, 340, fill=INK, width=3)
# a cucumber, also asleep, on the right
d.rounded_rectangle([640, 930, 900, 962], radius=16, fill=(70, 140, 80),
                    outline=INK, width=4)
for sx in (680, 740, 800, 860):
    d.ellipse([sx - 4, 940, sx + 4, 950], fill=(40, 100, 55))
d.arc([660, 938, 670, 946], 200, 340, fill=INK, width=3)
d.arc([678, 938, 688, 946], 200, 340, fill=INK, width=3)

# =====================================================================
# ATMOSPHERE: mist, condensation, vignette, grain
# =====================================================================
# cold mist wisps near the floor and around the bulb
for mx, my, mr, ma in ((300, 980, 180, 26), (760, 960, 200, 22),
                       (512, 150, 260, 18), (180, 700, 120, 16)):
    img.alpha_composite(glow_layer((W, H), mx, my, mr, (200, 225, 240), ma))
d = ImageDraw.Draw(img)
# condensation droplets on the walls
for _ in range(46):
    dx = rng.choice([rng.randint(78, 120), rng.randint(904, 946),
                     rng.randint(140, 880)])
    dy = rng.randint(60, 1000)
    r = rng.randint(2, 5)
    d.ellipse([dx - r, dy - r, dx + r, dy + r],
              fill=(200, 225, 240, 90), outline=(255, 255, 255, 60))
# vignette: darken the corners
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse([-260, -260, W + 260, H + 260], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(120))
black = Image.new("RGBA", (W, H), (4, 8, 14, 255))
img = Image.composite(img, black, vig)
# grain
grain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(grain)
for _ in range(2600):
    gx, gy = rng.randint(0, W - 1), rng.randint(0, H - 1)
    v = rng.randint(0, 255)
    gd.point((gx, gy), fill=(v, v, v, 14))
img.alpha_composite(grain)

img.convert("RGB").save(OUT, "PNG", optimize=True)
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
