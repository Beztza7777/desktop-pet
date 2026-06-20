#!/usr/bin/env python3
"""Generate sprites.py with kawaii blob pixel art.

Q版萌物 — round soft body, big sparkly eyes, blush cheeks, tiny arms.
32×32 pixel art with 12-color palette. 7 states × 4 frames = 24 frames + 2 offline.

Usage: python generate_sprites.py > sprites.py
"""


class Grid:
    """32×32 character grid."""
    SIZE = 32

    def __init__(self):
        self.g = [["." for _ in range(self.SIZE)] for _ in range(self.SIZE)]

    def set_px(self, x, y, c):
        if 0 <= x < self.SIZE and 0 <= y < self.SIZE:
            self.g[y][x] = c

    def fill_circle(self, cx, cy, r, c):
        for y in range(self.SIZE):
            for x in range(self.SIZE):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.g[y][x] = c

    def stroke_circle(self, cx, cy, r, c, t=1):
        for y in range(self.SIZE):
            for x in range(self.SIZE):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if (r - t) ** 2 < d2 <= r * r:
                    self.g[y][x] = c

    def fill_ellipse(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for y in range(self.SIZE):
            for x in range(self.SIZE):
                if (x - cx) ** 2 / rx ** 2 + (y - cy) ** 2 / ry ** 2 <= 1:
                    self.g[y][x] = c

    def stroke_ellipse(self, cx, cy, rx, ry, c, t=1):
        if rx <= 0 or ry <= 0:
            return
        for y in range(self.SIZE):
            for x in range(self.SIZE):
                v = (x - cx) ** 2 / rx ** 2 + (y - cy) ** 2 / ry ** 2
                if rx - t > 0 and ry - t > 0:
                    vi = (x - cx) ** 2 / (rx - t) ** 2 + (y - cy) ** 2 / (ry - t) ** 2
                else:
                    vi = 0
                if vi > 1 and v <= 1:
                    self.g[y][x] = c

    def fill_rect(self, x1, y1, x2, y2, c):
        for y in range(max(0, y1), min(32, y2 + 1)):
            for x in range(max(0, x1), min(32, x2 + 1)):
                self.g[y][x] = c

    def line_h(self, y, x1, x2, c):
        for x in range(x1, x2 + 1):
            self.set_px(x, y, c)

    def to_rows(self):
        return ["".join(row) for row in self.g]


# ── Drawing helpers ──────────────────────────────────────────────────

def draw_body(g: Grid):
    """Main kawaii blob body — soft pear/dumpling shape, wider at bottom."""
    # Body fill
    g.fill_ellipse(16, 18, 10, 12, "W")
    # Outline
    g.stroke_ellipse(16, 18, 10, 12, "K")
    # Bottom shadow
    g.fill_ellipse(16, 23, 7, 4, "S")
    g.stroke_ellipse(16, 23, 7, 4, "K")
    # Restore body color over shadow top
    g.fill_ellipse(16, 18, 9, 10, "W")
    # Re-draw outline upper
    g.stroke_ellipse(16, 18, 10, 12, "K")


def draw_eyes(g: Grid, etype="normal"):
    """Big kawaii eyes at (11,14) and (21,14)."""
    if etype == "closed":
        for ex, ey in [(11, 14), (21, 14)]:
            g.line_h(ey, ex - 2, ex + 2, "K")
    elif etype == "x_x":
        for ex, ey in [(11, 14), (21, 14)]:
            for d in range(-2, 3):
                g.set_px(ex + d, ey + d, "K")
                g.set_px(ex + d, ey - d, "K")
    elif etype == "wide":
        for ex, ey in [(11, 14), (21, 14)]:
            g.fill_ellipse(ex, ey, 3, 3, "O")
            g.fill_ellipse(ex, ey - 1, 1, 2, "Z")
    elif etype == "happy":
        for ex, ey in [(11, 15), (21, 15)]:
            g.set_px(ex - 1, ey - 1, "K")
            g.set_px(ex, ey, "K")
            g.set_px(ex + 1, ey - 1, "K")
    else:  # normal — big dark iris + sparkle
        for ex, ey in [(11, 14), (21, 14)]:
            g.fill_ellipse(ex, ey, 3, 3, "O")
            # Main sparkle
            g.fill_ellipse(ex, ey - 1, 1, 2, "Z")
            # Tiny extra sparkle
            g.set_px(ex + 1, ey - 2, "Z")


def draw_blush(g: Grid, intensity=1.0):
    """Pink blush circles at cheeks."""
    if intensity <= 0:
        return
    r = 3 if intensity >= 1.0 else 2
    for bx, by in [(7, 18), (25, 18)]:
        g.fill_ellipse(bx, by, r, 1, "P")


def draw_mouth(g: Grid, mtype="smile"):
    """Tiny mouth."""
    if mtype == "smile":
        g.set_px(15, 19, "K")
        g.set_px(16, 20, "K")
        g.set_px(17, 19, "K")
    elif mtype == "open":
        g.fill_ellipse(16, 20, 2, 2, "O")
    elif mtype == "o":
        g.stroke_ellipse(16, 19, 2, 2, "K")
    elif mtype == "line":
        g.line_h(19, 14, 18, "K")
    elif mtype == "frown":
        g.set_px(15, 20, "K")
        g.set_px(16, 19, "K")
        g.set_px(17, 20, "K")


def draw_arms(g: Grid, pose="down", frame=0):
    """Tiny nub arms."""
    if pose == "down":
        for ax, ay in [(5, 19), (27, 19)]:
            g.fill_ellipse(ax, ay, 2, 2, "W")
            g.stroke_ellipse(ax, ay, 2, 2, "K")
    elif pose == "up":
        for ax, ay in [(6, 12), (26, 12)]:
            g.fill_ellipse(ax, ay, 2, 3, "W")
            g.stroke_ellipse(ax, ay, 2, 3, "K")
    elif pose == "typing":
        for ax, ay in [(7, 21), (25, 21)]:
            g.fill_ellipse(ax, ay, 3, 2, "W")
            g.stroke_ellipse(ax, ay, 3, 2, "K")
    elif pose == "thinking":
        g.fill_ellipse(7, 19, 2, 2, "W")
        g.stroke_ellipse(7, 19, 2, 2, "K")
        g.fill_ellipse(26, 15, 2, 3, "W")
        g.stroke_ellipse(26, 15, 2, 3, "K")
    elif pose == "searching":
        g.fill_ellipse(5, 16, 2, 3, "W")
        g.stroke_ellipse(5, 16, 2, 3, "K")
    elif pose == "waving":
        left = frame % 2
        if left:
            g.fill_ellipse(6, 12, 2, 3, "W")
            g.stroke_ellipse(6, 12, 2, 3, "K")
            g.fill_ellipse(27, 19, 2, 2, "W")
            g.stroke_ellipse(27, 19, 2, 2, "K")
        else:
            g.fill_ellipse(5, 19, 2, 2, "W")
            g.stroke_ellipse(5, 19, 2, 2, "K")
            g.fill_ellipse(26, 12, 2, 3, "W")
            g.stroke_ellipse(26, 12, 2, 3, "K")


def draw_accessory(g: Grid, acc, frame=0):
    """State-specific accessories."""
    if acc == "question":
        g.set_px(16, 3, "K")
        g.set_px(16, 4, "K")
        g.set_px(17, 4, "K")
        g.set_px(17, 3, "K")
        g.set_px(16, 5, "K")
        g.set_px(15, 6, "K")
        g.set_px(14, 7, "K")
        g.set_px(14, 8, "K")
        g.set_px(15, 8, "K")
    elif acc == "zzz":
        bases = [(20, 9), (22, 11), (24, 13)]
        sz = ["Z", "Z", "Z"]
        for i, (bx, by) in enumerate(bases):
            x = bx + (frame if i == 0 else frame // 2)
            g.set_px(x, by, sz[i])
            g.set_px(x + 1, by, sz[i])
            g.set_px(x + 2, by, sz[i])
            g.set_px(x - 1, by - 1, sz[i])
            g.set_px(x + 1, by - 1, sz[i])
    elif acc == "sweat":
        g.fill_ellipse(26, 10, 2, 3, "C")
        g.stroke_ellipse(26, 10, 2, 3, "K")
    elif acc == "sparkle":
        spots = [(6, 8), (26, 10), (16, 5)]
        for i, (sx, sy) in enumerate(spots):
            if (frame + i) % 3 == 0:
                g.set_px(sx, sy, "Y")
                g.set_px(sx + 1, sy, "Y")
    elif acc == "lines":
        for i in range(3):
            x = 3 - (frame % 2)
            g.set_px(x, 14 + i * 4, "K")
    elif acc == "magnifier":
        g.stroke_circle(26, 10, 3, "K")
        g.set_px(28, 12, "K")
        g.set_px(29, 13, "K")
    elif acc == "code":
        spots = [(5, 9), (6, 12), (27, 8), (26, 11)]
        for i, (mx, my) in enumerate(spots):
            if (frame + i) % 2 == 0:
                g.set_px(mx, my, "C")
                g.set_px(mx + 1, my, "C")
    elif acc == "exclaim":
        g.set_px(16, 4, "R")
        g.set_px(16, 5, "R")
        g.set_px(16, 7, "R")


# ── Frame builders ───────────────────────────────────────────────────

def make_frame(eye="normal", mouth="smile", arms="down",
               blush=1.0, acc=None, acc_frame=0):
    """Build one 32×32 frame."""
    g = Grid()
    draw_body(g)
    draw_eyes(g, eye)
    draw_blush(g, blush)
    draw_mouth(g, mouth)
    draw_arms(g, arms, acc_frame)
    if acc:
        draw_accessory(g, acc, acc_frame)
    return g.to_rows()


# ── State generators ─────────────────────────────────────────────────

def gen_idle():
    return [
        make_frame(eye="normal", mouth="smile", arms="down", blush=0.7),
        make_frame(eye="normal", mouth="smile", arms="down", blush=0.7),
        make_frame(eye="closed", mouth="smile", arms="down", blush=0.7),  # blink
        make_frame(eye="normal", mouth="smile", arms="waving", blush=0.7, acc_frame=3),
    ]


def gen_thinking():
    return [
        make_frame(eye="normal", mouth="o", arms="thinking", blush=0.5, acc="question", acc_frame=0),
        make_frame(eye="normal", mouth="line", arms="thinking", blush=0.5, acc="question", acc_frame=1),
        make_frame(eye="closed", mouth="o", arms="thinking", blush=0.5, acc="question", acc_frame=2),
        make_frame(eye="normal", mouth="line", arms="thinking", blush=0.5, acc="question", acc_frame=3),
    ]


def gen_coding():
    return [
        make_frame(eye="normal", mouth="line", arms="typing", blush=0.3, acc="code", acc_frame=0),
        make_frame(eye="normal", mouth="line", arms="typing", blush=0.3, acc="code", acc_frame=1),
        make_frame(eye="closed", mouth="line", arms="typing", blush=0.3, acc="code", acc_frame=2),
        make_frame(eye="normal", mouth="line", arms="typing", blush=0.3, acc="code", acc_frame=3),
    ]


def gen_executing():
    return [
        make_frame(eye="wide", mouth="open", arms="up", blush=0.6, acc="sparkle", acc_frame=0),
        make_frame(eye="normal", mouth="open", arms="up", blush=0.6, acc="lines", acc_frame=1),
        make_frame(eye="wide", mouth="open", arms="waving", blush=0.6, acc="sparkle", acc_frame=2),
        make_frame(eye="normal", mouth="open", arms="up", blush=0.6, acc="lines", acc_frame=3),
    ]


def gen_searching():
    return [
        make_frame(eye="wide", mouth="o", arms="searching", blush=0.5, acc="magnifier", acc_frame=0),
        make_frame(eye="wide", mouth="o", arms="searching", blush=0.5, acc_frame=1),
        make_frame(eye="normal", mouth="o", arms="searching", blush=0.5, acc="magnifier", acc_frame=2),
        make_frame(eye="normal", mouth="o", arms="searching", blush=0.5, acc_frame=3),
    ]


def gen_error():
    return [
        make_frame(eye="x_x", mouth="frown", arms="up", blush=0.0, acc="sweat", acc_frame=0),
        make_frame(eye="x_x", mouth="open", arms="up", blush=0.0, acc="exclaim", acc_frame=1),
        make_frame(eye="wide", mouth="frown", arms="waving", blush=0.0, acc="sweat", acc_frame=2),
        make_frame(eye="x_x", mouth="open", arms="up", blush=0.0, acc="sweat", acc_frame=3),
    ]


def gen_offline():
    frames = []
    for fi in range(2):
        g = Grid()
        g.fill_ellipse(16, 21, 12, 7, "W")
        g.stroke_ellipse(16, 21, 12, 7, "K")
        g.line_h(20, 12, 14, "K")  # left eye closed
        g.line_h(20, 18, 20, "K")  # right eye closed
        g.set_px(16, 21, "K")
        g.set_px(17, 20, "K")
        g.set_px(15, 20, "K")       # tiny smile
        g.fill_ellipse(10, 21, 2, 1, "P")
        g.fill_ellipse(22, 21, 2, 1, "P")
        draw_accessory(g, "zzz", fi)
        frames.append(g.to_rows())
    return frames


# ── Output ───────────────────────────────────────────────────────────

def frames_to_code(name, frames):
    lines = [f"{name} = ["]
    for fi, frame in enumerate(frames):
        lines.append(f"    # Frame {fi}")
        lines.append("    [")
        for row in frame:
            lines.append(f'        "{row}",')
        lines.append("    ],")
    lines.append("]")
    return "\n".join(lines)


def main():
    header = '''"""Pixel art sprites for the kawaii blob desktop pet.

32x32 pixel art. Each character maps to a PALETTE color:
. = transparent, K = outline, W = body, P = blush, O = eyes,
Z = sparkle, Y = yellow, C = cyan, R = red, G = green, L = lavender, S = shadow.
"""

PALETTE = {
    ".": (0, 0, 0, 0),
    "K": (26, 26, 46, 255),
    "W": (245, 245, 250, 255),
    "R": (255, 107, 107, 255),
    "C": (78, 205, 196, 255),
    "Y": (255, 230, 109, 255),
    "G": (149, 225, 211, 255),
    "P": (255, 150, 150, 255),
    "L": (170, 150, 218, 255),
    "S": (180, 180, 190, 255),
    "O": (50, 50, 70, 255),
    "Z": (255, 255, 255, 255),
}
'''

    print(header)

    states = [
        ("IDLE_FRAMES", gen_idle),
        ("THINKING_FRAMES", gen_thinking),
        ("CODING_FRAMES", gen_coding),
        ("EXECUTING_FRAMES", gen_executing),
        ("SEARCHING_FRAMES", gen_searching),
        ("ERROR_FRAMES", gen_error),
        ("OFFLINE_FRAMES", gen_offline),
    ]

    for name, gen in states:
        frames = gen()
        print(frames_to_code(name, frames))
        print()

    print("SPRITES = {")
    for name, _ in states:
        key = name.replace("_FRAMES", "").lower()
        print(f'    "{key}": {name},')
    print("}")
    print()

    print('''
def build_rgba_surface(frames):
    """Convert string-based pixel frames to RGBA pixel arrays.

    Each frame is a list of 32 strings of 32 characters.
    Returns a list of 32x32 RGBA pixel grids.
    """
    results = []
    for frame in frames:
        pixels = []
        for y, row in enumerate(frame):
            pixel_row = []
            for x, ch in enumerate(row):
                color = PALETTE.get(ch, PALETTE["."])
                pixel_row.append(color)
            pixels.append(pixel_row)
        results.append(pixels)
    return results
''')


if __name__ == "__main__":
    main()
