#!/usr/bin/env python3
"""news-image-20261203: sum up Thursday 3 December 2026 world news in one
1024x1024 PNG, drawn entirely by this program.

Pure Python 3 standard library only (struct + zlib + os). No network, no
clock, no randomness: two runs write byte-identical files.

Contents: big dated masthead, 3 numbered headlines, a six-line brief of the
day, a hand-drawn world map with hotspot dots, 13 hand-drawn scene panels,
40 one-line dated stories across 14 regions, a UTC timeline, a date-check
box and a CLAIM vs REPORTED legend. Every story was verified against
reporting dated 3 December 2026 (BBC, The Guardian, France 24, Al Jazeera,
TechCrunch, AP, GMA, UN). v2 fact pass: the Ukraine toll is stated as
nationwide (25 across Ukraine, 10 of them in Kyiv, per BBC/DSNS reporting
of 3 Dec), the third headline is the UN famine warning for Somalia
(Secretary-General's statement, reported 3 Dec), and the timeline is UTC
only (the Manila-time quake report no longer sits on the UTC axis).
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (250, 247, 238)
INK = (26, 26, 30)
RED = (178, 34, 34)
BLUE = (28, 68, 140)
MUTED = (110, 108, 100)
LIGHT = (232, 228, 216)
GOLD = (176, 141, 60)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def outline(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = t // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, t, t, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, pts, color, t=1):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], color, t)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((max(0, r * r - dy * dy)) ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = int(rx * (max(0.0, 1.0 - t * t)) ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def fill_poly(self, pts, color):
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                x0 = int(xs[k] + 0.5)
                x1 = int(xs[k + 1] + 0.5)
                if x1 >= x0:
                    self.fill_rect(x0, y, x1 - x0 + 1, 1, color)


# ---------------------------------------------------------------------------
# 5x7 dot-matrix font, written out by hand for this entry.
# '#' = ink, '.' = empty. Lowercase letters are true small forms.
# ---------------------------------------------------------------------------
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "&": (".###.", "#...#", "#...#", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "$": ("..#..", ".####", "#.#.#", ".#...", ".###.", "..#.#", "####.", "..#.."),
    "\u00b7": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
    "\u2014": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "\u2019": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(cv, text, x, y, scale, color):
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            cx += 6 * scale
            continue
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 scale, scale, color)
        cx += 6 * scale


def draw_centered(cv, text, cx, y, scale, color):
    draw_text(cv, text, cx - text_width(text, scale) // 2, y, scale, color)


def draw_wrapped(cv, text, x, y, max_w, scale, color, leading):
    """Draw text wrapped to max_w, return y after the last line."""
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    for ln in lines:
        draw_text(cv, ln, x, y, scale, color)
        y += leading
    return y


# ---------------------------------------------------------------------------
# News data: all verified against reporting dated 3 December 2026.
# tag: "" = reported fact, "REPORTED" = as reported, "CLAIM" = a claim.
# ---------------------------------------------------------------------------
HEADLINES = [
    ("1. 25 KILLED IN RUSSIAN STRIKES ACROSS UKRAINE", "REPORTED", RED),
    ("2. 17 KILLED IN PAPUA PROTEST VIOLENCE", "REPORTED", RED),
    ("3. UN: FAMINE WARNINGS FLASHING RED IN SOMALIA", "", BLUE),
]

# Six thumbnail-readable briefs under the headlines; every number below was
# verified against 3 Dec 2026 reporting (BBC/DSNS, AP, UN, OfS, PHIVOLCS).
BRIEFS = [
    "Kyiv toll 10 of 25 - German embassy and opera house damaged",
    "Papua: Jayapura fires kill 6 - 11 bodies found in Paniai",
    "Somalia: 1.5M people face emergency levels of hunger",
    "UN aid gap $2.8bn for Somalia, South Sudan and Sudan",
    "England unis: 1.4bn income drop in 2026-27 - OfS report",
    "Philippines: M5.0 quake off Balut Island, no damage seen",
]

# (region, headline, tag)
STORIES = [
    ("Ukraine", "25 killed in strikes across Ukraine, 10 in Kyiv", "REPORTED"),
    ("Indonesia", "At least 17 killed in Papua protest violence", "REPORTED"),
    ("UK", "Hospitals barred from paying hacker ransoms", ""),
    ("UK", "Prince Harry denied extra police protection", "REPORTED"),
    ("UK", "New UK-EU deal on food exports and youth mobility", ""),
    ("UK", "Petrol prices fall 16p, biggest monthly drop", ""),
    ("UK", "England universities face 1.4bn income drop in 2026-27", ""),
    ("UK", "Rosebank oil decision likely pushed to 2027", "REPORTED"),
    ("UK", "Historic 1.7bn rail fleet deal confirmed", ""),
    ("UK", "Nursery CCTV pilot to begin next year", ""),
    ("UK", "Arsenal lack killer instinct, striker swap fails", ""),
    ("UK", "Pochettino worst Man Utd start for 105 years", ""),
    ("UK", "48 goals in 12 games in Scottish chaos", ""),
    ("USA", "Afghans face deportation despite safety fears", ""),
    ("USA", "Fort Hood attacker appeals firing squad order", ""),
    ("USA", "Trump pardons boxer Joe Louis over tax debt", ""),
    ("USA", "Trump condemns airport renaming over John Wayne", ""),
    ("USA", "Ford recalls over 700,000 cars over gas leaks", ""),
    ("USA", "OpenAI reverses Cursor cutoff after SpaceX deal", ""),
    ("USA", "Pentagon confirms Chinese space weapon report", "CLAIM"),
    ("USA", "Nvidia chief Huang grilled again on China chips", ""),
    ("USA", "AI legal startup Manifest buys law firm", ""),
    ("USA", "Rights complaint targets OpenAI emissions", ""),
    ("USA", "Playwright Adrienne Kennedy dies aged 95", ""),
    ("USA", "Storm leaves mudslide threat in California", ""),
    ("China", "China clamps down on vulgar AI microdramas", ""),
    ("China", "Pentagon says China tested space weapon", "CLAIM"),
    ("Haiti", "Haiti deploys Salvadoran troops to retake areas", ""),
    ("Australia", "Largest coalmine expansion in NSW approved", ""),
    ("Australia", "Mussels urgently recalled across Woolworths", ""),
    ("New Zealand", "Hedgehog runs record 4km in one night", ""),
    ("Switzerland", "Glacier body mystery unsolved after 70 years", ""),
    ("Philippines", "Magnitude 5.0 quake jolts Balut Island", ""),
    ("Ecuador", "Heavy rain floods Babahoyo, blocks hospital", ""),
    ("Ecuador", "Trial ordered for 13 in hospital graft case", ""),
    ("Africa", "UN: famine warnings flashing red, 1.5M face emergency hunger", ""),
    ("Africa", "Cape Town housing crisis prices out locals", ""),
    ("India", "India approves urban projects worth 6,100 crore", ""),
    ("India", "Kraken fined 8.64 crore rupees over AML rules", ""),
    ("Europe", "UK to sanction Russia answer to Starlink", ""),
]

REGIONS = sorted({r for r, _, _ in STORIES})


# ---------------------------------------------------------------------------
# 13 drawn scenes: each draws inside a box (x, y, w, h) and returns a caption.
# ---------------------------------------------------------------------------
def scene_blast(cv, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    cv.fill_poly([(cx, cy - 20), (cx + 6, cy - 6), (cx + 20, cy - 8),
                  (cx + 9, cy + 2), (cx + 16, cy + 16), (cx + 2, cy + 9),
                  (cx - 6, cy + 20), (cx - 8, cy + 6), (cx - 20, cy + 4),
                  (cx - 10, cy - 6), (cx - 18, cy - 16), (cx - 4, cy - 8)],
                 RED)
    cv.disc(cx, cy, 5, GOLD)


def scene_crowd(cv, x, y, w, h):
    for i in range(5):
        px = x + 8 + i * 12
        cv.disc(px, y + 22, 5, INK)
        cv.fill_rect(px - 5, y + 28, 10, 18, BLUE if i % 2 else RED)
    cv.fill_rect(x + 6, y + 8, w - 12, 3, INK)


def scene_lock(cv, x, y, w, h):
    cx = x + w // 2
    cv.ellipse(cx, y + 16, 12, 10, INK)
    cv.fill_rect(cx - 12, y + 16, 24, 2, PAPER)
    cv.fill_rect(cx - 15, y + 26, 30, 20, RED)
    cv.disc(cx, y + 34, 3, PAPER)
    cv.fill_rect(cx - 1, y + 34, 3, 7, PAPER)


def scene_shield(cv, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    cv.fill_poly([(cx - 16, cy - 16), (cx + 16, cy - 16), (cx + 16, cy + 2),
                  (cx, cy + 20), (cx - 16, cy + 2)], BLUE)
    cv.line(cx - 8, cy, cx - 2, cy + 8, PAPER, 2)
    cv.line(cx - 2, cy + 8, cx + 10, cy - 10, PAPER, 2)


def scene_handshake(cv, x, y, w, h):
    cv.fill_rect(x + 8, y + 30, 22, 8, BLUE)
    cv.fill_rect(x + w - 30, y + 30, 22, 8, RED)
    cv.disc(x + w // 2, y + 34, 7, GOLD)
    cv.line(x + 10, y + 14, x + w - 10, y + 14, INK, 2)


def scene_pump(cv, x, y, w, h):
    cv.fill_rect(x + 14, y + 8, 24, 34, INK)
    cv.fill_rect(x + 18, y + 14, 16, 10, PAPER)
    cv.fill_rect(x + 18, y + 28, 16, 4, RED)
    cv.fill_rect(x + 38, y + 12, 4, 22, INK)
    cv.fill_rect(x + 10, y + 42, 32, 4, INK)


def scene_quake(cv, x, y, w, h):
    cv.line(x + 6, y + 40, x + 18, y + 26, INK, 2)
    cv.line(x + 18, y + 26, x + 26, y + 38, INK, 2)
    cv.line(x + 26, y + 38, x + 40, y + 20, INK, 2)
    cv.line(x + 40, y + 20, x + 52, y + 34, INK, 2)
    cv.fill_rect(x + 8, y + 8, 12, 12, RED)
    cv.fill_rect(x + 38, y + 6, 10, 10, BLUE)


def scene_flood(cv, x, y, w, h):
    for k in range(3):
        yy = y + 14 + k * 10
        cv.polyline([(x + 6, yy), (x + 16, yy - 4), (x + 26, yy),
                     (x + 36, yy - 4), (x + 46, yy)], BLUE, 2)
    cv.fill_rect(x + 10, y + 40, 34, 5, INK)


def scene_glacier(cv, x, y, w, h):
    cv.fill_poly([(x + 6, y + 44), (x + 14, y + 10), (x + 24, y + 30),
                  (x + 34, y + 8), (x + 46, y + 44)], (200, 220, 235))
    cv.outline(x + 6, y + 8, 42, 38, BLUE, 1)
    cv.disc(x + 26, y + 26, 3, RED)


def scene_hedgehog(cv, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2 + 4
    cv.ellipse(cx, cy, 20, 12, INK)
    for dx, dy in [(-12, -8), (-4, -11), (4, -11), (12, -8), (0, -12)]:
        cv.line(cx + dx, cy - 8, cx + dx, cy - 14, INK, 2)
    cv.disc(cx + 18, cy - 2, 2, RED)


def scene_mine(cv, x, y, w, h):
    cv.fill_poly([(x + 6, y + 44), (x + 28, y + 8), (x + 50, y + 44)], INK)
    cv.fill_rect(x + 22, y + 26, 12, 18, PAPER)
    cv.fill_rect(x + 10, y + 40, 8, 4, GOLD)
    cv.fill_rect(x + 38, y + 40, 8, 4, GOLD)


def scene_satellite(cv, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    cv.fill_rect(cx - 22, y + 14, 12, 8, BLUE)
    cv.fill_rect(cx + 10, y + 14, 12, 8, BLUE)
    cv.fill_rect(cx - 7, y + 10, 14, 16, INK)
    cv.disc(cx, y + 18, 3, GOLD)
    cv.line(cx, y + 30, cx + 6, y + 40, INK, 2)


def scene_mudslide(cv, x, y, w, h):
    cv.fill_poly([(x + 4, y + 10), (x + 52, y + 10), (x + 52, y + 44),
                  (x + 4, y + 44)], (222, 206, 170))
    cv.fill_poly([(x + 4, y + 22), (x + 30, y + 22), (x + 52, y + 44),
                  (x + 4, y + 44)], (160, 120, 70))
    cv.fill_rect(x + 8, y + 12, 10, 8, RED)


SCENES = [
    (scene_blast, "Kyiv"),
    (scene_crowd, "Papua"),
    (scene_lock, "Ransom"),
    (scene_shield, "Harry"),
    (scene_handshake, "UK-EU"),
    (scene_pump, "Petrol"),
    (scene_quake, "Quake"),
    (scene_flood, "Flood"),
    (scene_glacier, "Glacier"),
    (scene_hedgehog, "Hedgehog"),
    (scene_mine, "Coalmine"),
    (scene_satellite, "Space"),
    (scene_mudslide, "Mudslide"),
]


# ---------------------------------------------------------------------------
# World map: rough continent blobs in a 0..100 x 0..50 box, hotspot dots.
# ---------------------------------------------------------------------------
CONTINENTS = [
    [(4, 8), (16, 5), (26, 7), (24, 14), (18, 20), (12, 24), (6, 18)],
    [(26, 26), (32, 24), (36, 30), (33, 40), (29, 44), (26, 34)],
    [(50, 6), (58, 5), (60, 10), (56, 13), (51, 11)],
    [(50, 16), (62, 14), (66, 20), (62, 30), (55, 34), (50, 26)],
    [(66, 6), (92, 4), (96, 12), (88, 18), (78, 22), (70, 16), (66, 10)],
    [(82, 36), (92, 36), (94, 42), (86, 44), (81, 40)],
]
# (x, y in 0..100 / 0..50, label)
HOTSPOTS = [
    (55, 8, "Kyiv"), (90, 26, "Papua"), (49, 8, "London"),
    (14, 13, "USA"), (82, 13, "Beijing"), (23, 24, "Haiti"),
    (90, 40, "Sydney"), (95, 44, "NZ"), (52, 10, "Bern"),
    (88, 18, "Manila"), (29, 30, "Quito"), (60, 24, "Somalia"),
    (74, 12, "Delhi"), (26, 36, "Quito"),
]


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (228, 236, 242))
    cv.outline(x, y, w, h, INK, 1)
    for poly in CONTINENTS:
        pts = [(x + int(px * w / 100), y + int(py * h / 50)) for px, py in poly]
        cv.fill_poly(pts, (190, 200, 180))
        cv.polyline(pts + [pts[0]], INK, 1)
    for hx, hy, _lab in HOTSPOTS:
        dx = x + int(hx * w / 100)
        dy = y + int(hy * h / 50)
        cv.disc(dx, dy, 4, RED)
        cv.disc(dx, dy, 2, PAPER)


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------
def render():
    cv = Canvas(W, H, PAPER)
    cv.fill_rect(0, 0, W, 10, RED)
    cv.fill_rect(0, H - 10, W, 10, BLUE)
    cv.outline(8, 8, W - 16, H - 16, INK, 2)

    # Masthead
    draw_centered(cv, "WORLD NEWS IN ONE IMAGE", W // 2, 26, 1, MUTED)
    draw_centered(cv, "Thursday 3 December 2026", W // 2, 46, 4, INK)
    cv.fill_rect(W // 2 - 320, 82, 640, 3, RED)
    draw_centered(
        cv,
        "%d dated stories, %d regions, 13 drawn scenes, world map, "
        "UTC timeline and a date check" % (len(STORIES), len(REGIONS)),
        W // 2, 94, 1, INK)

    # Headlines
    y = 120
    for text, tag, color in HEADLINES:
        line = text + ("  [" + tag + "]" if tag else "")
        draw_text(cv, line, 24, y, 2, color)
        y += 24

    # Briefs: six thumbnail-readable lines under the headlines
    draw_text(cv, "IN BRIEF - THE DAY IN SIX LINES", 24, y + 6, 1, MUTED)
    byy = y + 18
    for b in BRIEFS:
        draw_text(cv, b, 24, byy, 2, INK)
        byy += 20
    cv.fill_rect(24, byy + 4, W - 48, 2, INK)

    # World map
    my = byy + 14
    draw_centered(cv, "WORLD MAP - HOTSPOTS MARKED IN RED", W // 2, my, 1, MUTED)
    draw_map(cv, 24, my + 14, W - 48, 84)

    # Scenes
    sy = my + 112
    draw_centered(cv, "13 DRAWN SCENES FROM TODAY", W // 2, sy, 1, MUTED)
    sw = (W - 48) // 13
    for i, (fn, cap) in enumerate(SCENES):
        bx = 24 + i * sw
        cv.outline(bx + 2, sy + 14, sw - 4, 46, INK, 1)
        fn(cv, bx + 2, sy + 14, sw - 4, 46)
        draw_centered(cv, cap, bx + sw // 2, sy + 64, 1, INK)

    # Story list
    ly = sy + 80
    draw_text(cv, "ALL %d STORIES - EVERY ONE DATED 3 DEC 2026"
              % len(STORIES), 24, ly, 1, RED)
    draw_text(cv, "red = CLAIM  blue = REPORTED", W - 24 - text_width(
        "red = CLAIM  blue = REPORTED", 1), ly, 1, MUTED)
    col_w = (W - 48 - 16) // 2
    rows = (len(STORIES) + 1) // 2
    for i, (region, text, tag) in enumerate(STORIES):
        col = i // rows
        row = i % rows
        x = 24 + col * (col_w + 16)
        yy = ly + 16 + row * 13
        line = "3 Dec \u00b7 %s - %s" % (region, text)
        if tag:
            line += " [%s]" % tag
        draw_text(cv, line, x, yy, 1,
                  RED if tag == "CLAIM" else (BLUE if tag == "REPORTED" else INK))
    ty = ly + 16 + rows * 13 + 12

    # UTC timeline
    draw_text(cv, "UTC TIMELINE - 3 DECEMBER 2026", 24, ty, 1, RED)
    tl_y = ty + 36
    cv.fill_rect(24, tl_y, W - 48, 2, INK)
    for hh in range(0, 25, 3):
        xx = 24 + int(hh * (W - 48) / 24)
        cv.fill_rect(xx, tl_y - 4, 2, 10, INK)
        draw_text(cv, "%02d" % hh, xx - 6, tl_y + 8, 1, MUTED)
    marks = [0.13, 0.28, 1.5, 2.05]
    for pos in marks:
        xx = 24 + int(pos * (W - 48) / 24)
        cv.disc(xx, tl_y, 5, RED)
    draw_text(cv, "00:08 Defence startups | 00:17 UK-EU deal | "
              "01:30 The Papers | 02:03 Afghans",
              24, tl_y - 16, 1, INK)
    draw_text(cv, "All times UTC.", 24, tl_y + 26, 1, MUTED)

    # Date check + legend
    by = tl_y + 44
    bw = (W - 48 - 16) // 2
    cv.outline(24, by, bw, 74, RED, 2)
    draw_text(cv, "DATE CHECK", 36, by + 8, 1, RED)
    draw_text(cv, "All %d stories checked against" % len(STORIES),
              36, by + 24, 1, INK)
    draw_text(cv, "reports published 3 Dec 2026.",
              36, by + 36, 1, INK)
    draw_text(cv, "Day: Thursday 3 December 2026.",
              36, by + 48, 1, INK)
    cv.outline(24 + bw + 16, by, bw, 74, BLUE, 2)
    draw_text(cv, "CLAIM vs REPORTED", 36 + bw + 16, by + 8, 1, BLUE)
    draw_text(cv, "REPORTED = as reported by the outlet.",
              36 + bw + 16, by + 24, 1, INK)
    draw_text(cv, "CLAIM = one side asserts it; not confirmed.",
              36 + bw + 16, by + 36, 1, INK)

    # Footer
    fy = by + 82
    draw_centered(cv, "Sources: BBC, The Guardian, France 24, Al Jazeera, "
                  "TechCrunch, AP, GMA, UN - all dated 3 Dec 2026",
                  W // 2, fy, 1, MUTED)
    draw_centered(cv, "Drawn by program - no photos - Thursday 3 December 2026",
                  W // 2, fy + 14, 1, MUTED)
    return cv


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b""))


def main():
    cv = render()
    data = png_bytes(cv)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(outdir, exist_ok=True)
        path = os.path.join(outdir, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    print("wrote %s (%d bytes), %d stories, %d regions"
          % (path, len(data), len(STORIES), len(REGIONS)))


if __name__ == "__main__":
    main()
