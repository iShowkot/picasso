"""Builds docs/picasso-command-guide.pdf — run: python3 docs/make-guide.py

The mascot is picasso itself, drawn as an original Cubist-style painter in code (not a portrait of anyone).
"""
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

W, H = A4
M = 18 * mm
C = colors.HexColor
INK, MUTE, PAPER = C("#22252e"), C("#5d6573"), C("#fbf7ef")
BLUE, TEAL, OCHRE, TERRA, ROSE = C("#2f5bd8"), C("#16857a"), C("#e2a83a"), C("#c8553d"), C("#d97a9a")
GRN, AMB, RED = C("#1f8a4c"), C("#b7791f"), C("#c2412d")
LINE, SOFT, DARK = C("#e4dccb"), C("#ffffff"), C("#1e222b")
NAME = "mysite"  # placeholder shown in commands; explained in the name box on page 1


# ---------------------------------------------------------------- drawing helpers
def poly(k, pts, fill, stroke=INK, lw=1.4):
    p = k.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    k.setFillColor(fill)
    if stroke is None:
        k.drawPath(p, fill=1, stroke=0)
    else:
        k.setStrokeColor(stroke); k.setLineWidth(lw); k.setLineJoin(1)
        k.drawPath(p, fill=1, stroke=1)


def mascot(k, x, y, s=1.0, mood="happy"):
    """picasso's mascot, a Cubist painter: an original character, not a portrait of anyone.
    (x, y) = bottom-left of the body; about 125 x 140 units at s=1 (palette pokes ~12 units left)."""
    def P(a, b):
        return (x + a * s, y + b * s)

    lw = 1.5 * s

    def path(pts, fill, stroke=INK, width=None, close=True):
        """pts: list of points, or ('c', p1, p2, p3) tuples for curves."""
        p = k.beginPath(); p.moveTo(*P(*pts[0]))
        for q in pts[1:]:
            if q[0] == "c":
                p.curveTo(*P(*q[1]), *P(*q[2]), *P(*q[3]))
            else:
                p.lineTo(*P(*q))
        if close: p.close()
        k.setLineJoin(1); k.setLineCap(1)
        if fill is not None: k.setFillColor(fill)
        if stroke is not None: k.setStrokeColor(stroke); k.setLineWidth(width or lw)
        k.drawPath(p, fill=1 if fill is not None else 0, stroke=1 if stroke is not None else 0)

    SKIN_A, SKIN_B, SKIN_HI, SKIN_LO = C("#f0b44c"), C("#d8673f"), C("#f8d58a"), C("#b9502f")
    SMOCK, SMOCK_D = C("#3d63d6"), C("#2b49a8")
    # --- body: painter's smock with paint splats
    path([(6, 0), (94, 0), (86, 36), ("c", (74, 46), (28, 48), (16, 38))], SMOCK)
    path([(50, 0), (94, 0), (86, 36), ("c", (78, 42), (64, 45), (52, 46))], SMOCK_D, stroke=None)
    path([(6, 0), (94, 0), (86, 36), ("c", (74, 46), (28, 48), (16, 38))], None)
    for cx, cy, r, col in ((24, 14, 3.2, OCHRE), (31, 22, 1.8, TERRA), (70, 10, 2.6, ROSE), (78, 21, 1.6, OCHRE)):
        k.setFillColor(col); k.circle(*P(cx, cy), r * s, fill=1, stroke=0)
    # neckerchief: two triangles and a knot
    path([(34, 44), (50, 40), (40, 24)], TEAL)
    path([(50, 40), (68, 44), (60, 22)], ROSE)
    k.setFillColor(OCHRE); k.setStrokeColor(INK); k.setLineWidth(lw); k.circle(*P(50, 40), 4 * s, fill=1, stroke=1)
    # neck
    path([(42, 44), (58, 44), (57, 58), (43, 58)], SKIN_B)
    # --- head: a front plane and a profile plane that disagree, Cubist style
    path([(24, 64), ("c", (26, 56), (40, 52), (52, 54)), (54, 124), ("c", (40, 124), (28, 118), (24, 108))], SKIN_A)
    path([(52, 54), ("c", (66, 54), (80, 60), (84, 70)), (88, 96), (82, 118), ("c", (74, 124), (62, 125), (54, 124))], SKIN_B)
    path([(30, 104), (52, 112), (52, 122), ("c", (42, 122), (33, 118), (30, 112))], SKIN_HI, stroke=None)   # forehead light
    path([(52, 54), ("c", (62, 55), (70, 58), (74, 62)), (60, 66), (52, 64)], SKIN_LO, stroke=None)        # jaw shadow
    path([(24, 64), ("c", (26, 56), (40, 52), (52, 54)), (54, 124), ("c", (40, 124), (28, 118), (24, 108))], None)
    path([(52, 54), ("c", (66, 54), (80, 60), (84, 70)), (88, 96), (82, 118), ("c", (74, 124), (62, 125), (54, 124))], None)
    # ear
    path([(25, 96), ("c", (14, 98), (13, 80), (25, 80))], SKIN_B)
    k.setStrokeColor(INK); k.setLineWidth(1 * s); k.arc(*P(18, 84), *P(25, 93), 100, 160)
    # hair tufts peeking out under the beret
    path([(24, 108), (18, 114), (26, 113), (22, 120), (32, 116)], DARK, width=1 * s)
    # beret, tipped to one side, with its little stalk
    path([(14, 116), ("c", (16, 132), (60, 140), (90, 126)), ("c", (92, 120), (84, 116), (74, 117)),
          ("c", (56, 120), (32, 116), (14, 116))], C("#c2412d"))
    path([(30, 124), ("c", (46, 132), (66, 132), (82, 126))], None, stroke=C("#e06a4f"), width=2 * s, close=False)
    k.setFillColor(C("#c2412d")); k.setStrokeColor(INK); k.setLineWidth(lw); k.circle(*P(54, 136), 3 * s, fill=1, stroke=1)
    # --- eyes: one seen from the front, one from the side
    puzzled = mood != "happy"
    path([(30, 92), ("c", (34, 99), (44, 99), (48, 92)), ("c", (44, 86), (34, 86), (30, 92))], colors.white)
    k.setFillColor(TEAL); k.circle(*P(39, 92), 3.6 * s, fill=1, stroke=0)
    k.setFillColor(INK); k.circle(*P(39, 92), 1.8 * s, fill=1, stroke=0)
    k.setFillColor(colors.white); k.circle(*P(40.2, 93.3), 0.8 * s, fill=1, stroke=0)
    path([(60, 90), ("c", (66, 98), (74, 98), (78, 93)), (68, 88)], colors.white)
    k.setFillColor(BLUE); k.circle(*P(70, 92.5), 2.8 * s, fill=1, stroke=0)
    k.setFillColor(INK); k.circle(*P(70.6, 92.5), 1.4 * s, fill=1, stroke=0)
    # eyebrows
    if puzzled:
        path([(29, 101), (47, 104)], None, width=2.4 * s, close=False)
        path([(60, 106), (78, 99)], None, width=2.4 * s, close=False)
    else:
        path([(29, 101), ("c", (34, 107), (42, 107), (48, 102))], None, width=2.4 * s, close=False)
        path([(60, 102), ("c", (66, 107), (74, 106), (79, 101))], None, width=2.4 * s, close=False)
    # nose: a proud profile nose that steps right off the face
    path([(52, 96), (64, 74), (56, 73), (53, 76)], C("#f2a27f"))
    # cheek
    k.setFillColor(ROSE); k.circle(*P(33, 78), 4.2 * s, fill=1, stroke=0)
    # mouth
    if puzzled:
        path([(36, 66), ("c", (40, 70), (44, 62), (48, 66)), ("c", (52, 70), (56, 64), (60, 66))], None, width=2 * s, close=False)
    else:
        path([(34, 69), ("c", (40, 60), (54, 60), (64, 68))], C("#8f2f22"), width=1.8 * s)
        path([(40, 66), ("c", (46, 63), (52, 63), (58, 66))], colors.white, stroke=None)
    # --- left arm holding a palette
    path([(12, 8), ("c", (-12, 10), (-14, 40), (6, 42)), ("c", (20, 44), (26, 34), (18, 30)),
          ("c", (12, 27), (14, 20), (22, 20)), ("c", (32, 20), (30, 6), (12, 8))], C("#e8c79a"))
    k.setFillColor(PAPER); k.setStrokeColor(INK); k.setLineWidth(1 * s); k.ellipse(*P(7, 22), *P(13, 28), fill=1, stroke=1)
    for cx, cy, col in ((-3, 34, TERRA), (6, 37, BLUE), (-5, 22, TEAL), (0, 13, OCHRE), (16, 13, ROSE)):
        k.setFillColor(col); k.circle(*P(cx, cy), 2.8 * s, fill=1, stroke=0)
    # --- right arm raising a brush (tip colour changes with mood)
    path([(80, 30), (98, 56), (106, 51), (88, 24)], SMOCK)
    k.setFillColor(SKIN_A); k.setStrokeColor(INK); k.setLineWidth(lw); k.circle(*P(102, 56), 5 * s, fill=1, stroke=1)
    k.setStrokeColor(C("#8a5a2b")); k.setLineWidth(3.4 * s); k.setLineCap(1); k.line(*P(98, 50), *P(120, 92))
    path([(116, 88), ("c", (118, 96), (124, 100), (126, 104)), ("c", (127, 98), (125, 92), (121, 86))], TEAL if puzzled else TERRA)
    if puzzled:
        k.setFillColor(BLUE); k.setFont("Helvetica-Bold", 30 * s); k.drawString(*P(96, 116), "?")


def confetti(k, x, y, s=1.0):
    """A few Cubist shards for decoration."""
    for pts, col in [([(0, 0), (16, 4), (6, 14)], OCHRE), ([(22, 10), (34, 0), (36, 16)], BLUE),
                     ([(10, 20), (22, 24), (14, 34)], TERRA), ([(30, 24), (42, 28), (32, 36)], TEAL)]:
        poly(k, [(x + a * s, y + b * s) for a, b in pts], col, stroke=None)


def bubble(k, x, y, w, h, text, tail_x):
    # keep the tail on the straight part of the bottom edge, clear of the rounded corners
    tail_x = max(x + 5 * mm, min(tail_x, x + w - 14 * mm))
    k.setFillColor(colors.white); k.setStrokeColor(INK); k.setLineWidth(1.4)
    k.roundRect(x, y, w, h, 4 * mm, fill=1, stroke=1)
    p = k.beginPath(); p.moveTo(tail_x, y + 0.6); p.lineTo(tail_x + 8 * mm, y - 7 * mm); p.lineTo(tail_x + 9 * mm, y + 0.6); p.close()
    k.drawPath(p, fill=1, stroke=0)
    k.line(tail_x, y, tail_x + 8 * mm, y - 7 * mm); k.line(tail_x + 8 * mm, y - 7 * mm, tail_x + 9 * mm, y)
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 11)
    for i, t in enumerate(text):
        k.drawString(x + 4 * mm, y + h - 7 * mm - i * 5.2 * mm, t)


# ---------------------------------------------------------------- layout helpers
def page_bg(k):
    k.setFillColor(PAPER); k.rect(0, 0, W, H, fill=1, stroke=0)


def footer(k, n):
    k.setFont("Helvetica", 8); k.setFillColor(MUTE)
    k.drawString(M, 10 * mm, "picasso  |  github.com/iShowkot/picasso")
    k.drawRightString(W - M, 10 * mm, "Page %d of 3" % n)


def heading(k, y, t, col=INK):
    k.setFillColor(col); k.rect(M, y - 1 * mm, 3 * mm, 6 * mm, fill=1, stroke=0)
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 15); k.drawString(M + 5.5 * mm, y, t)


def fit(t, font, size, maxw):
    while stringWidth(t, font, size) > maxw and size > 7:
        size -= 0.25
    return size


def card(k, y, cmd, say, col, h=13 * mm, cmdw=70 * mm):
    k.setFillColor(SOFT); k.setStrokeColor(LINE); k.setLineWidth(0.8)
    k.roundRect(M, y - h, W - 2 * M, h, 3 * mm, fill=1, stroke=1)
    k.setFillColor(col); k.roundRect(M, y - h, 2.6 * mm, h, 1.2 * mm, fill=1, stroke=0)
    base, name = (cmd[: -len(NAME)], NAME) if cmd.endswith(" " + NAME) else (cmd, "")
    k.setFillColor(INK); k.setFont("Courier-Bold", 12.5); k.drawString(M + 7 * mm, y - h / 2 - 1.5 * mm, base)
    if name:
        k.setFillColor(TERRA); k.drawString(M + 7 * mm + stringWidth(base, "Courier-Bold", 12.5), y - h / 2 - 1.5 * mm, name)
        k.setFillColor(INK)
    sz = fit(say, "Helvetica", 11, W - 2 * M - cmdw - 10 * mm)
    k.setFont("Helvetica", sz); k.drawString(M + cmdw + 6 * mm, y - h / 2 - 1.5 * mm, say)
    return y - h - 2.2 * mm


def name_box(k, top):
    """Explains the placeholder: it's the name you invent for your site."""
    h = 20.5 * mm
    k.setFillColor(C("#fdeee6")); k.setStrokeColor(TERRA); k.setLineWidth(1.2)
    k.roundRect(M, top - h, W - 2 * M, h, 3 * mm, fill=1, stroke=1)
    x, y = M + 5 * mm, top - 6.5 * mm
    k.setFillColor(TERRA); k.setFont("Courier-Bold", 12); k.drawString(x, y, NAME)
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 11)
    k.drawString(x + stringWidth(NAME + " ", "Courier-Bold", 12), y, "= the name of your site. You make it up, like naming a painting.")
    y -= 5.5 * mm
    k.setFont("Helvetica", 10); k.drawString(x, y, "Example:")
    k.setFont("Courier-Bold", 10); ex = "picasso rise wp kirki-test"
    k.drawString(x + 16 * mm, y, "picasso rise wp ")
    k.setFillColor(TERRA); k.drawString(x + 16 * mm + stringWidth("picasso rise wp ", "Courier-Bold", 10), y, "kirki-test")
    k.setFillColor(INK)
    k.setFont("Helvetica", 10); k.drawString(x + 16 * mm + stringWidth(ex + "  ", "Courier-Bold", 10), y, "makes a WordPress site called kirki-test.")
    y -= 5 * mm
    k.setFillColor(MUTE); k.setFont("Helvetica", 9.5)
    k.drawString(x, y, "Then use that same name to open, pause or delete it. Small letters, numbers and dashes only. No spaces.")
    return top - h - 3 * mm


def step(k, y, n, text, mono=None):
    k.setFillColor(TERRA); k.circle(M + 4 * mm, y + 1.3 * mm, 4 * mm, fill=1, stroke=0)
    k.setFillColor(colors.white); k.setFont("Helvetica-Bold", 11); k.drawCentredString(M + 4 * mm, y, str(n))
    k.setFillColor(INK); k.setFont("Helvetica", 11); k.drawString(M + 12 * mm, y, text)
    if mono:
        k.setFillColor(DARK); k.roundRect(M + 12 * mm, y - 12 * mm, W - 2 * M - 12 * mm, 9 * mm, 2 * mm, fill=1, stroke=0)
        sz = fit(mono, "Courier-Bold", 9, W - 2 * M - 18 * mm)
        k.setFillColor(colors.white); k.setFont("Courier-Bold", sz); k.drawString(M + 15 * mm, y - 8.8 * mm, mono)
        return y - 19 * mm
    return y - 9.5 * mm


def pill(k, x, y, w, t, col):
    k.setFillColor(colors.white); k.setStrokeColor(col); k.setLineWidth(1.6)
    k.roundRect(x, y, w, 12 * mm, 6 * mm, fill=1, stroke=1)
    k.setFillColor(col); k.setFont("Helvetica-Bold", 11); k.drawCentredString(x + w / 2, y + 4.2 * mm, t)


def arrow(k, x1, x2, y, label, col, below=False):
    k.setStrokeColor(col); k.setFillColor(col); k.setLineWidth(1.6); k.line(x1, y, x2, y)
    d = 1 if x2 > x1 else -1
    p = k.beginPath(); p.moveTo(x2, y); p.lineTo(x2 - d * 2.6 * mm, y + 1.4 * mm); p.lineTo(x2 - d * 2.6 * mm, y - 1.4 * mm); p.close()
    k.drawPath(p, fill=1, stroke=0)
    k.setFont("Courier-Bold", 10.5); k.drawCentredString((x1 + x2) / 2, y - 4.5 * mm if below else y + 2 * mm, label)


# ---------------------------------------------------------------- pages
def page_one(k):
    page_bg(k)
    # header panel: title on the left, the mascot standing on the panel's bottom edge on the right
    top, bot = H - 12 * mm, H - 56 * mm
    k.setFillColor(C("#f3e9d6")); k.setStrokeColor(LINE); k.setLineWidth(1)
    k.roundRect(M, bot, W - 2 * M, top - bot, 5 * mm, fill=1, stroke=1)
    tx = M + 7 * mm
    k.setFillColor(BLUE); k.setFont("Helvetica-Bold", 40); k.drawString(tx, H - 31 * mm, "picasso")
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 13); k.drawString(tx, H - 40.5 * mm, "Paint a test website. Admire it. Set it on fire.")
    k.setFillColor(MUTE); k.setFont("Helvetica", 11); k.drawString(tx, H - 47 * mm, "Practice sites on your computer. One command each.")
    mascot(k, W - M - 44 * mm, bot, 0.27 * mm)
    bubble(k, W - M - 104 * mm, H - 32 * mm, 52 * mm, 15.5 * mm, ["Hi, I'm picasso,", "your easy site installer."], W - M - 62 * mm)

    y = H - 67 * mm; heading(k, y, "Set up your studio (once)", TERRA); y -= 10 * mm
    y = step(k, y, 1, "Open Terminal: press Cmd + Space, type Terminal, press Enter.")
    y = step(k, y, 2, "Paste this line, press Enter, wait for it to finish. No art degree needed.",
             "curl -fsSL https://raw.githubusercontent.com/iShowkot/picasso/main/install.sh | bash")
    y = step(k, y, 3, "Open a new Terminal tab. That's it. You're an artist now.")

    y -= 2 * mm; heading(k, y, "Your brushes", BLUE); y -= 6 * mm
    y = name_box(k, y + 2 * mm)
    y = card(k, y, "picasso rise jm mysite", "Paint a Joomla site", GRN, h=12.5 * mm)
    y = card(k, y, "picasso rise wp mysite", "Paint a WordPress site", GRN, h=12.5 * mm)
    y = card(k, y, "picasso roll", "Show all my masterpieces", BLUE, h=12.5 * mm)
    y = card(k, y, "picasso peek mysite", "Open it in the browser, already logged in", BLUE, h=12.5 * mm)
    y = card(k, y, "picasso sleep mysite", "Let it nap (nothing is lost)", AMB, h=12.5 * mm)
    y = card(k, y, "picasso wake mysite", "Wake it up again", AMB, h=12.5 * mm)
    y = card(k, y, "picasso burn mysite", "Delete it forever. No undo. No regrets.", RED, h=12.5 * mm)

    y -= 4 * mm
    k.setFillColor(TEAL); k.setFont("Helvetica-Bold", 11.5)
    k.drawRightString(W - M, y, "How does a site live and die? Turn the page  \u2192")
    footer(k, 1)


# ---------------------------------------------------------------- page 2 art: easels
WOOD, WOOD_D = C("#a8703a"), C("#7a4e24")


def easel(k, cx, by, cw, ch, paint):
    """An easel standing on y=by, canvas (cw x ch) centred on cx. paint(k, x, y, w, h) fills the canvas."""
    cy = by + 9 * mm
    k.setLineCap(1)
    k.setStrokeColor(WOOD_D); k.setLineWidth(2.2); k.line(cx, by + 2 * mm, cx, cy + ch + 4 * mm)            # back leg
    k.setStrokeColor(WOOD); k.setLineWidth(3)
    k.line(cx - cw * 0.42, by, cx - 2 * mm, cy + ch + 4 * mm)                                                   # front legs
    k.line(cx + cw * 0.42, by, cx + 2 * mm, cy + ch + 4 * mm)
    k.setFillColor(WOOD); k.rect(cx - cw / 2 - 3 * mm, cy - 2.2 * mm, cw + 6 * mm, 2.2 * mm, fill=1, stroke=0)  # ledge
    x, y = cx - cw / 2, cy
    k.setFillColor(colors.white); k.setStrokeColor(INK); k.setLineWidth(1.3); k.rect(x, y, cw, ch, fill=1, stroke=1)
    paint(k, x, y, cw, ch)
    k.setStrokeColor(INK); k.setLineWidth(1.3); k.rect(x, y, cw, ch, fill=0, stroke=1)


def clip_rect(k, x, y, w, h):
    p = k.beginPath(); p.rect(x, y, w, h); k.clipPath(p, stroke=0, fill=0)


def paint_blank(k, x, y, w, h):
    k.setStrokeColor(C("#ece6da")); k.setLineWidth(0.6)
    for i in range(1, 6):
        k.line(x + 2 * mm, y + h * i / 6, x + w - 2 * mm, y + h * i / 6 - 2 * mm)
    k.setFillColor(C("#b9b2a5")); k.setFont("Helvetica-Oblique", 9); k.drawCentredString(x + w / 2, y + h / 2 - 1 * mm, "your site here")


def cubist_art(k, x, y, w, h):
    k.saveState(); clip_rect(k, x, y, w, h)
    def P(a, b): return (x + a * w, y + b * h)
    poly(k, [P(0, 0), P(1, 0), P(1, 1), P(0, 1)], C("#f6e3b8"), stroke=None)
    poly(k, [P(0, 0), P(0.55, 0), P(0.3, 0.75)], BLUE, lw=1)
    poly(k, [P(0.35, 0), P(1, 0), P(1, 0.45), P(0.62, 0.6)], TERRA, lw=1)
    poly(k, [P(0.3, 0.75), P(0.62, 0.6), P(0.85, 1), P(0.2, 1)], TEAL, lw=1)
    poly(k, [P(0.62, 0.6), P(1, 0.45), P(1, 1), P(0.85, 1)], OCHRE, lw=1)
    k.setFillColor(ROSE); k.setStrokeColor(INK); k.setLineWidth(1); k.circle(*P(0.7, 0.78), 0.11 * h, fill=1, stroke=1)
    k.restoreState()


def paint_awake(k, x, y, w, h):
    cubist_art(k, x, y, w, h)
    bx, bw, bh = x + w - 15 * mm, 13 * mm, 5 * mm
    k.setFillColor(GRN); k.roundRect(bx, y + h - bh - 1.5 * mm, bw, bh, 2.5 * mm, fill=1, stroke=0)
    k.setFillColor(colors.white); k.circle(bx + 2.6 * mm, y + h - bh / 2 - 1.5 * mm, 0.9 * mm, fill=1, stroke=0)
    k.setFont("Helvetica-Bold", 8); k.drawString(bx + 4.5 * mm, y + h - bh / 2 - 2.6 * mm, "LIVE")


def paint_asleep(k, x, y, w, h):
    cubist_art(k, x, y, w, h)
    # a cloth thrown over the painting, hanging a little past the bottom
    cloth = C("#9d8fd0")
    p = k.beginPath(); p.moveTo(x - 1.5 * mm, y + h + 1 * mm); p.lineTo(x + w + 1.5 * mm, y + h + 1 * mm)
    p.lineTo(x + w + 2.5 * mm, y - 3 * mm)
    p.curveTo(x + w * 0.8, y - 1 * mm, x + w * 0.7, y - 5 * mm, x + w * 0.5, y - 3 * mm)
    p.curveTo(x + w * 0.35, y - 1 * mm, x + w * 0.2, y - 5 * mm, x - 2.5 * mm, y - 3 * mm); p.close()
    k.setFillColor(cloth); k.setStrokeColor(INK); k.setLineWidth(1.2); k.drawPath(p, fill=1, stroke=1)
    k.setStrokeColor(C("#7d6fb3")); k.setLineWidth(1)
    for fx in (0.25, 0.5, 0.75):
        k.line(x + w * fx, y + h - 2 * mm, x + w * fx + (fx - 0.5) * 6 * mm, y - 1 * mm)
    k.setFillColor(C("#4a3f7a")); k.setFont("Helvetica-Bold", 9); k.drawCentredString(x + w / 2, y + h / 2, "shh...")


def flame(k, x, y, w, h, col):
    p = k.beginPath(); p.moveTo(x - w / 2, y)
    p.curveTo(x - w / 2, y + h * 0.45, x - w * 0.1, y + h * 0.55, x, y + h)
    p.curveTo(x + w * 0.15, y + h * 0.6, x + w / 2, y + h * 0.5, x + w / 2, y)
    p.close(); k.setFillColor(col); k.drawPath(p, fill=1, stroke=0)


def paint_burned(k, x, y, w, h):
    k.saveState(); clip_rect(k, x, y, w, h)
    k.setFillColor(C("#3b3a3f")); k.rect(x, y, w, h, fill=1, stroke=0)
    p = k.beginPath(); p.moveTo(x, y + h); p.lineTo(x + w, y + h); p.lineTo(x + w, y + h * 0.62)
    for i, f in enumerate([0.85, 0.7, 0.55, 0.4, 0.25, 0.1, 0.0]):
        p.lineTo(x + w * f, y + h * (0.72 if i % 2 else 0.6))
    p.close(); k.setFillColor(colors.white); k.drawPath(p, fill=1, stroke=0)
    k.restoreState()
    for fx, sc in ((0.25, 0.8), (0.55, 1.15), (0.82, 0.7)):
        cx, base = x + w * fx, y + 1 * mm
        flame(k, cx, base, 11 * mm * sc, 22 * mm * sc, RED)
        flame(k, cx, base, 7.5 * mm * sc, 15 * mm * sc, C("#f08a24"))
        flame(k, cx, base, 4 * mm * sc, 8 * mm * sc, C("#ffd54a"))
    k.setFillColor(C("#c9c6cf"))
    for dx, dy, r in ((0.45, 1.08, 1.6), (0.52, 1.18, 2.2), (0.47, 1.3, 1.4)):
        k.circle(x + w * dx, y + h * dy, r * mm, fill=1, stroke=0)


def moon(k, x, y, r):
    k.setFillColor(OCHRE); k.circle(x, y, r, fill=1, stroke=0)
    k.setFillColor(colors.white); k.circle(x + r * 0.45, y + r * 0.3, r * 0.9, fill=1, stroke=0)
    k.setFillColor(C("#7d6fb3")); k.setFont("Helvetica-Bold", 8); k.drawString(x + r * 1.1, y - r * 0.2, "z")
    k.setFont("Helvetica-Bold", 10); k.drawString(x + r * 1.6, y + r * 0.5, "z")
    k.setFont("Helvetica-Bold", 12); k.drawString(x + r * 2.3, y + r * 1.3, "Z")


def chip(k, cx, y, cmd):
    """Command chip with the site name highlighted."""
    base, name = (cmd[: -len(NAME)], NAME) if cmd.endswith(" " + NAME) else (cmd, "")
    sz = 9.5; tw = stringWidth(cmd, "Courier-Bold", sz)
    k.setFillColor(DARK); k.roundRect(cx - tw / 2 - 3 * mm, y, tw + 6 * mm, 6.5 * mm, 1.8 * mm, fill=1, stroke=0)
    k.setFont("Courier-Bold", sz); k.setFillColor(colors.white); k.drawString(cx - tw / 2, y + 2.1 * mm, base)
    if name:
        k.setFillColor(C("#ff9b80")); k.drawString(cx - tw / 2 + stringWidth(base, "Courier-Bold", sz), y + 2.1 * mm, name)


def state_card(k, x, top, w, h, n, title, col, paint, lines, cmd, extra=None):
    k.setFillColor(SOFT); k.setStrokeColor(col); k.setLineWidth(1.8); k.roundRect(x, top - h, w, h, 4 * mm, fill=1, stroke=1)
    k.setFillColor(col); k.circle(x + 7 * mm, top - 7.5 * mm, 4 * mm, fill=1, stroke=0)
    k.setFillColor(colors.white); k.setFont("Helvetica-Bold", 11); k.drawCentredString(x + 7 * mm, top - 9.2 * mm, str(n))
    k.setFillColor(col); k.setFont("Helvetica-Bold", 15); k.drawString(x + 13.5 * mm, top - 9.5 * mm, title)
    easel(k, x + w / 2, top - 55 * mm, 36 * mm, 27 * mm, paint)
    if extra: extra(k, x, top, w)
    k.setFillColor(INK); k.setFont("Helvetica", 9.5)
    for i, t in enumerate(lines):
        k.drawCentredString(x + w / 2, top - 61 * mm - i * 4.6 * mm, t)
    chip(k, x + w / 2, top - h + 3 * mm, cmd)


def curved_label(k, x, y, t, col, align="c"):
    k.setFillColor(col); k.setFont("Courier-Bold", 12.5)
    {"c": k.drawCentredString, "l": k.drawString, "r": k.drawRightString}[align](x, y, t)


def big_arrow(k, x1, y1, x2, y2, col, dashed=False):
    import math
    k.setStrokeColor(col); k.setFillColor(col); k.setLineWidth(2.4); k.setLineCap(1)
    if dashed: k.setDash(4, 3)
    a = math.atan2(y2 - y1, x2 - x1); hl = 3.4 * mm
    k.line(x1, y1, x2 - math.cos(a) * hl * 0.6, y2 - math.sin(a) * hl * 0.6)
    k.setDash()
    p = k.beginPath(); p.moveTo(x2, y2)
    for da in (2.6, -2.6):
        p.lineTo(x2 - math.cos(a + da / 6) * hl, y2 - math.sin(a + da / 6) * hl)
    p.close(); k.drawPath(p, fill=1, stroke=0)


def page_circle(k):
    page_bg(k)
    k.setFillColor(TEAL); k.setFont("Helvetica-Bold", 28); k.drawString(M, H - 28 * mm, "The circle of site life")
    k.setFillColor(MUTE); k.setFont("Helvetica", 11)
    k.drawString(M, H - 35.5 * mm, "Every site goes round the same loop. Follow the arrows.")

    w, h, gx, gy = 68 * mm, 86 * mm, 38 * mm, 30 * mm
    xl, xr = M, W - M - w
    t1 = H - 44 * mm; t2 = t1 - h - gy
    state_card(k, xl, t1, w, h, 1, "Blank canvas", MUTE, paint_blank,
               ["Nothing here yet.", "Every site starts like this."], "picasso rise wp " + NAME)
    state_card(k, xr, t1, w, h, 2, "Awake", GRN, paint_awake,
               ["Your site is running.", "Open it with  peek."], "picasso peek " + NAME)
    state_card(k, xr, t2, w, h, 3, "Asleep", AMB, paint_asleep,
               ["Paused to save memory.", "Nothing is lost. Wake it any time."], "picasso sleep " + NAME,
               extra=lambda k, x, top, w: moon(k, x + w - 15 * mm, top - 16 * mm, 3.2 * mm))
    state_card(k, xl, t2, w, h, 4, "Burned", RED, paint_burned,
               ["Site, database and files: gone.", "You type the name to confirm."], "picasso burn " + NAME)

    # 1 -> 2  rise
    ym = t1 - 30 * mm
    big_arrow(k, xl + w + 3 * mm, ym, xr - 3 * mm, ym, GRN); curved_label(k, W / 2, ym + 3 * mm, "rise", GRN)
    # 2 -> 3  sleep, 3 -> 2  wake
    xs, xw = xr + w / 2 - 9 * mm, xr + w / 2 + 9 * mm
    big_arrow(k, xs, t1 - h - 3 * mm, xs, t2 + 3 * mm, AMB); curved_label(k, xs - 3 * mm, t1 - h - gy / 2 - 1.5 * mm, "sleep", AMB, "r")
    big_arrow(k, xw, t2 + 3 * mm, xw, t1 - h - 3 * mm, GRN); curved_label(k, xw + 3 * mm, t1 - h - gy / 2 - 1.5 * mm, "wake", GRN, "l")
    # 3 -> 4  burn
    yb = t2 - 30 * mm
    big_arrow(k, xr - 3 * mm, yb, xl + w + 3 * mm, yb, RED); curved_label(k, W / 2, yb + 3 * mm, "burn", RED)
    # 2 -> 4  burn works while awake too (dashed, through the middle)
    big_arrow(k, xr - 2 * mm, t1 - h - 2 * mm, xl + w + 2 * mm, t2 + 2 * mm, RED, dashed=True)
    import math
    ang = math.degrees(math.atan2((t1 - h) - t2, xr - (xl + w)))
    k.saveState(); k.translate(W / 2 - 2.2 * mm, t2 + gy / 2 + 2.2 * mm); k.rotate(ang)
    k.setFillColor(RED); k.setFont("Helvetica-Oblique", 8.5); k.drawCentredString(0, 0, "burn works here too")
    k.restoreState()
    # 4 -> 1  back to blank
    xa = xl + w / 2
    big_arrow(k, xa, t2 + 3 * mm, xa, t1 - h - 3 * mm, MUTE)
    k.setFillColor(MUTE); k.setFont("Helvetica-Bold", 9.5)
    k.drawString(xa + 4 * mm, t1 - h - gy / 2 + 0.5 * mm, "the name is free")
    k.drawString(xa + 4 * mm, t1 - h - gy / 2 - 4 * mm, "to use again")

    # bottom strip: picasso's advice
    by = 15 * mm
    mascot(k, M, by, 0.2 * mm)
    k.setFillColor(colors.white); k.setStrokeColor(INK); k.setLineWidth(1.3)
    bx, bw, bh = M + 30 * mm, W - 2 * M - 30 * mm, 21 * mm
    k.roundRect(bx, by + 4 * mm, bw, bh, 4 * mm, fill=1, stroke=1)
    p = k.beginPath(); p.moveTo(bx + 0.6, by + 10 * mm); p.lineTo(bx - 5 * mm, by + 7 * mm); p.lineTo(bx + 0.6, by + 14 * mm); p.close()
    k.drawPath(p, fill=1, stroke=0); k.line(bx, by + 10 * mm, bx - 5 * mm, by + 7 * mm); k.line(bx - 5 * mm, by + 7 * mm, bx, by + 14 * mm)
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 11); k.drawString(bx + 5 * mm, by + bh - 2.5 * mm, "picasso's tip: sleep is free, burn is forever.")
    k.setFont("Helvetica", 9.5)
    k.drawString(bx + 5 * mm, by + bh - 8 * mm, "Not sure which state a site is in? Run  picasso roll  and look at the STATE column.")
    k.drawString(bx + 5 * mm, by + bh - 12.5 * mm, "Restarted your computer? Your sites are asleep. Wake them with  picasso wake " + NAME + ".")
    footer(k, 2)


def page_two(k):
    page_bg(k)
    k.setFillColor(BLUE); k.setFont("Helvetica-Bold", 28); k.drawString(M, H - 30 * mm, "The fancy brushes")
    k.setFillColor(MUTE); k.setFont("Helvetica", 11); k.drawString(M, H - 37 * mm, "Skip this page on day one. picasso won't tell anyone.")
    confetti(k, W - M - 20 * mm, H - 34 * mm, 0.9)

    y = H - 48 * mm; heading(k, y, "More commands", BLUE); y -= 6 * mm
    for cmd, say, col in [
        ("picasso rise dr mysite", "Paint a Drupal site (you finish setup in the browser)", GRN),
        ("picasso live", "A site list that keeps itself up to date", BLUE),
        ("picasso guide", "Open this guide", BLUE),
        ("picasso stock mysite", "Fill a WordPress shop with US products and orders", TEAL),
        ("picasso update", "Get the newest picasso and guide", BLUE),
        ("picasso help", "Show every command and option", BLUE),
        ("picasso scorch", "Burn EVERY site (it asks first, thankfully)", RED),
    ]:
        y = card(k, y, cmd, say, col, h=11 * mm)

    y -= 7 * mm; heading(k, y, "Studio rules", TERRA); y -= 8.5 * mm
    for b, t in [
        ("Site address", "Sites live at mysite.picasso. Your Mac asks for its password the first time."),
        ("Login", "Sites open already logged in.   User: admin   Password: Admin#Test12345"),
        ("Product zips", "Leave them anywhere in Downloads. picasso uses the newest build."),
        ("Pro plugins", "Tutor LMS, Kirki and Growfund also install their Pro zip."),
        ("Ready-made shops", "WooCommerce and Kirki eCommerce start with US products and orders."),
        ("WordPress menu", "picasso asks which plugins you want. Type the numbers, press Enter."),
        ("After a restart", "Your sites are asleep. Use  wake  to bring them back."),
        ("One name, one site", "Two sites can't share a name, even if one is Joomla and one is WordPress."),
    ]:
        k.setFillColor(INK); k.setFont("Helvetica-Bold", 10.5); k.drawString(M, y, b)
        sz = fit(t, "Helvetica", 10.5, W - 2 * M - 40 * mm)
        k.setFont("Helvetica", sz); k.drawString(M + 40 * mm, y, t); y -= 6.5 * mm

    y -= 3 * mm; heading(k, y, "Oops, wrong brush", RED); y -= 9 * mm
    mascot(k, W - M - 40 * mm, y - 62 * mm, 0.27 * mm, mood="puzzled")
    textw = W - 2 * M - 52 * mm
    for a, b in [
        ("\"Docker isn't running\"", "Open the Docker app, wait a minute, try again."),
        ("\"Installing Docker...\"", "Nothing to do. picasso installs it. Docker asks for your Mac password once."),
        ("\"lowercase letters, numbers and dashes only\"", "Use a plainer name:  nike  not  Nike.  No spaces."),
        ("\"already exists\"", "Pick another name, or burn the old site first."),
        ("\"command not found\"", "Open a new Terminal tab. Still stuck? Redo step 2 on page 1."),
    ]:
        k.setFillColor(RED); k.setFont("Helvetica-Bold", 10.5); k.drawString(M, y, a)
        sz = fit(b, "Helvetica", 10.5, textw - 6 * mm)
        k.setFillColor(INK); k.setFont("Helvetica", sz); k.drawString(M + 6 * mm, y - 5.2 * mm, b); y -= 11.5 * mm
    footer(k, 3)


def build(path):
    k = canvas.Canvas(path, pagesize=A4)
    k.setTitle("picasso - command guide"); k.setAuthor("picasso")
    page_one(k); k.showPage()
    page_circle(k); k.showPage()
    page_two(k); k.save()


build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "picasso-command-guide.pdf"))
