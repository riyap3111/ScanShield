"""Cartoon metaphor GIFs for the ScanShield deck. Flat vector-ish art, drawn 2x and downsampled."""
from PIL import Image, ImageDraw, ImageFont
import math, os, sys

S = 2                       # supersample factor
W, H = 640, 300
OUT = os.path.dirname(os.path.abspath(__file__))

INK   = (11, 16, 32)
NAVY  = (21, 35, 61)
ICE   = (237, 241, 247)
RED   = (226, 62, 87)
BLUE  = (42, 120, 181)
GREEN = (76, 159, 112)
AMBER = (232, 163, 61)
GREY  = (122, 134, 154)
WHITE = (255, 255, 255)
PALE  = (214, 223, 235)

FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"
def f(size, bold=True):
    return ImageFont.truetype(FB if bold else FR, int(size * S))

def canvas():
    im = Image.new("RGB", (W * S, H * S), ICE)
    return im, ImageDraw.Draw(im)

def done(im):
    return im.resize((W, H), Image.LANCZOS)

def text(d, xy, s, size=20, col=INK, bold=True, anchor="lm"):
    d.text((xy[0] * S, xy[1] * S), s, font=f(size, bold), fill=col, anchor=anchor)

def rrect(d, box, r, fill, outline=None, width=2):
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=r * S, fill=fill,
                        outline=outline, width=int(width * S))

def ell(d, box, fill, outline=None, width=2):
    x0, y0, x1, y1 = [v * S for v in box]
    d.ellipse([x0, y0, x1, y1], fill=fill, outline=outline, width=int(width * S))

def line(d, pts, col, w=3):
    d.line([(p[0] * S, p[1] * S) for p in pts], fill=col, width=int(w * S), joint="curve")

# ---------------------------------------------------------------- scenery
def corridor(d, floor=250, wall=WHITE):
    rrect(d, (0, 0, W, floor), 0, wall)
    rrect(d, (0, floor, W, H), 0, PALE)
    line(d, [(0, floor), (W, floor)], GREY, 2)

def door(d, cx, floor, label=None, state="shut", w=58, h=96, lab_col=GREY):
    """state: shut | tried | open | flagged"""
    x0, y0 = cx - w / 2, floor - h
    body = WHITE if state == "shut" else (255, 244, 228) if state == "tried" else \
           (231, 245, 236) if state == "open" else (253, 231, 235)
    edge = PALE if state == "shut" else AMBER if state == "tried" else \
           GREEN if state == "open" else RED
    rrect(d, (x0, y0, x0 + w, floor), 4, body, edge, 2.5 if state != "shut" else 2)
    if state == "open":                      # door swung inward
        rrect(d, (x0 + 6, y0 + 6, x0 + w * 0.42, floor - 4), 2, NAVY)
    ell(d, (x0 + w - 16, y0 + h * 0.52, x0 + w - 9, y0 + h * 0.52 + 7), edge)
    if label:
        text(d, (cx, floor + 16), label, 13, lab_col, True, "mm")

def person(d, x, floor, col, phase=0.0, s=1.0, hat=False, mask=False,
           reach=0.0, arms="swing", face=1, frozen=False):
    """x = centre, floor = feet line. phase drives the walk cycle."""
    hr = 13 * s                                  # head radius
    bob = 0 if frozen else math.sin(phase * 2) * 1.6 * s
    hipy = floor - 34 * s + bob
    shy  = floor - 56 * s + bob
    heady = shy - hr - 2 * s
    # legs
    sw = 0 if frozen else math.sin(phase) * 10 * s
    line(d, [(x, hipy), (x - 3 * s + sw, floor)], col, 5 * s)
    line(d, [(x, hipy), (x + 3 * s - sw, floor)], col, 5 * s)
    # torso
    rrect(d, (x - 9 * s, shy, x + 9 * s, hipy + 2 * s), 7 * s, col)
    # arms
    if arms == "reach":
        line(d, [(x, shy + 6 * s), (x + 20 * s * face, shy + 2 * s - reach * 6 * s)], col, 4.5 * s)
        line(d, [(x, shy + 6 * s), (x - 11 * s * face, hipy)], col, 4.5 * s)
    elif arms == "up":
        line(d, [(x, shy + 6 * s), (x + 15 * s, shy - 14 * s)], col, 4.5 * s)
        line(d, [(x, shy + 6 * s), (x - 15 * s, shy - 14 * s)], col, 4.5 * s)
    else:
        a = 0 if frozen else math.sin(phase + math.pi) * 9 * s
        line(d, [(x, shy + 6 * s), (x + 9 * s + a, hipy + 4 * s)], col, 4.5 * s)
        line(d, [(x, shy + 6 * s), (x - 9 * s - a, hipy + 4 * s)], col, 4.5 * s)
    # head
    ell(d, (x - hr, heady - hr, x + hr, heady + hr), col)
    if hat:
        rrect(d, (x - hr - 4 * s, heady - hr - 3 * s, x + hr + 4 * s, heady - hr + 1 * s), 2 * s, INK)
        rrect(d, (x - hr + 2 * s, heady - hr - 13 * s, x + hr - 2 * s, heady - hr - 2 * s), 3 * s, INK)
    if mask:
        rrect(d, (x - hr + 1 * s, heady - 4 * s, x + hr - 1 * s, heady + 3 * s), 2 * s, INK)
    else:
        ex = sorted([x + 2 * face * s, x + 6 * face * s])
        ell(d, (ex[0], heady - 5 * s, ex[1], heady - 1 * s), WHITE)
    return (x, heady, hr)

def guard(d, x, floor, alert=False, s=1.0, body=NAVY):
    col = GREEN if not alert else RED
    person(d, x, floor, body, phase=0, s=s, arms="swing", face=-1, frozen=True)
    # shield held in front
    cx, cy = x - 24 * s, floor - 48 * s
    sw, sh = 26 * s, 32 * s
    d.polygon([((cx - sw / 2) * S, (cy - sh / 2) * S), ((cx + sw / 2) * S, (cy - sh / 2) * S),
               ((cx + sw / 2) * S, (cy + sh * 0.18) * S), (cx * S, (cy + sh / 2) * S),
               ((cx - sw / 2) * S, (cy + sh * 0.18) * S)], fill=col)
    text(d, (cx, cy - 1 * s), "S", 15 * s, WHITE, True, "mm")

def bubble(d, x, y, msg, size=17, col=NAVY, fg=WHITE, tail="down", pad=10, w=None):
    fnt = f(size)
    tw = d.textlength(msg, font=fnt) / S
    bw = (w or tw + pad * 2)
    bh = size + pad * 1.6
    rrect(d, (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2), bh / 2, col)
    text(d, (x, y), msg, size, fg, True, "mm")
    if tail == "down":
        d.polygon([((x - 6) * S, (y + bh / 2 - 1) * S), ((x + 6) * S, (y + bh / 2 - 1) * S),
                   (x * S, (y + bh / 2 + 9) * S)], fill=col)
    return bw

def banner(d, msg, col=NAVY, y=28, size=22):
    rrect(d, (0, 0, W, y * 2), 0, col)
    text(d, (W / 2, y), msg, size, WHITE, True, "mm")

def save(frames, name, ms=70):
    frames[0].save(os.path.join(OUT, name), save_all=True, append_images=frames[1:],
                   duration=ms, loop=0, optimize=True)
    print(name, len(frames), "frames", round(os.path.getsize(os.path.join(OUT, name)) / 1024), "KB")

DOORS = [78, 180, 282, 384, 486, 588]
FLOOR = 250

# ============================================================ 1. the problem
def gif_problem():
    frames = []
    for i in range(78):
        im, d = canvas()
        corridor(d)
        banner(d, "A break-in starts with someone trying every door")
        states = ["shut"] * 6
        # the scanner walks right, tapping each knob
        t = i / 78
        x = 20 + t * 600
        for k, cx in enumerate(DOORS):
            if x > cx + 8:
                states[k] = "tried"
            if k == 4 and x > DOORS[4] + 8:
                states[k] = "open"
        for k, cx in enumerate(DOORS):
            door(d, cx, FLOOR, f"door {21+k*22}", states[k])
        near = min(range(6), key=lambda k: abs(DOORS[k] - x))
        touching = abs(DOORS[near] - x) < 26
        person(d, x, FLOOR, RED, phase=i * 0.55, hat=True, mask=True,
               arms="reach" if touching else "swing",
               reach=1 if touching else 0)
        if touching:
            text(d, (x + 30, FLOOR - 70), "locked?", 15, GREY, False, "lm")
        if states[4] == "open":
            bubble(d, DOORS[4], FLOOR - 126, "this one is open", 16, GREEN)
        frames.append(done(im))
    for _ in range(14):
        frames.append(frames[-1])
    save(frames, "01_problem.gif")

# ============================================= 2. normal visitor vs scanner
def gif_contrast():
    frames = []
    top, bot = 140, 292
    for i in range(96):
        im, d = canvas()
        rrect(d, (0, 0, W, 160), 0, WHITE)
        rrect(d, (0, 160, W, H), 0, (248, 250, 253))
        line(d, [(0, 160), (W, 160)], PALE, 2)
        text(d, (18, 20), "A normal visit", 19, BLUE, True, "lm")
        text(d, (18, 180), "A scan", 19, RED, True, "lm")
        dd = [120, 240, 360, 480]
        # --- normal: walks to one door, knocks, goes in, stays
        for k, cx in enumerate(dd):
            st = "open" if (k == 1 and i > 30) else "shut"
            door(d, cx, top, None, st, 44, 70)
        if i < 26:
            person(d, 40 + i * 7.3, top, BLUE, phase=i * 0.5, s=0.8)
        elif i < 32:
            person(d, 230, top, BLUE, phase=0, s=0.8, arms="reach", reach=1, frozen=True)
            text(d, (272, top - 58), "knock", 14, GREY, False, "lm")
        else:
            bubble(d, 240, top - 92, "inside, talking for a while", 15, BLUE)
        # --- scan: sprints past all of them, touches each, enters none
        for k, cx in enumerate(dd):
            st = "tried" if (20 + i * 7.6) > cx + 6 else "shut"
            door(d, cx, bot, None, st, 44, 70)
        sx = 20 + i * 7.6
        if sx < 620:
            near = min(dd, key=lambda c: abs(c - sx))
            tch = abs(near - sx) < 22
            person(d, sx, bot, RED, phase=i * 0.8, s=0.8, hat=True, mask=True,
                   arms="reach" if tch else "swing", reach=1 if tch else 0)
        else:
            bubble(d, 420, bot - 92, "gone again in a flash", 15, RED)
        frames.append(done(im))
    save(frames, "02_contrast.gif")

# ============================================================ 3. the shield
def gif_shield():
    frames = []
    for i in range(86):
        im, d = canvas()
        corridor(d)
        banner(d, "ScanShield watches how a visitor behaves", GREEN)
        sx = min(20 + i * 7.0, 410)
        states = ["tried" if sx > c + 8 else "shut" for c in DOORS[:4]]
        for k, cx in enumerate(DOORS[:4]):
            door(d, cx, FLOOR, None, states[k])
        caught = i > 58
        guard(d, 560, FLOOR, alert=caught)
        near = min(DOORS[:4], key=lambda c: abs(c - sx))
        tch = abs(near - sx) < 26 and not caught
        person(d, sx, FLOOR, RED, phase=i * 0.6, hat=True, mask=True,
               arms="up" if caught else ("reach" if tch else "swing"),
               reach=1 if tch else 0, frozen=caught)
        if caught:
            ring = 44 + (i - 58) * 2.2
            d.ellipse([(sx - ring) * S, (FLOOR - 56 - ring) * S,
                       (sx + ring) * S, (FLOOR - 56 + ring) * S], outline=RED, width=int(3 * S))
            bubble(d, sx, FLOOR - 128, "same door-rattling pattern", 16, RED)
            rrect(d, (398, 42, 628, 104), 10, WHITE, RED, 2.5)
            text(d, (414, 62), "ALERT  ·  port scan", 15, RED, True, "lm")
            text(d, (414, 84), "sent to the analyst queue", 13, GREY, False, "lm")
        elif i > 40:
            bubble(d, 560, FLOOR - 120, "hmm...", 15, GREEN)
        frames.append(done(im))
    for _ in range(16):
        frames.append(frames[-1])
    save(frames, "03_shield.gif")

# ====================================================== 4. disguise -> fixed
def gif_disguise():
    frames = []
    def scene(d, title, col):
        corridor(d)
        banner(d, title, col)
        for cx in DOORS[:4]:
            door(d, cx, FLOOR, None, "shut")
    # phase A: slow, padded sneaker slips by the first version
    for i in range(44):
        im, d = canvas()
        scene(d, "We tried to sneak past it on purpose", AMBER)
        guard(d, 560, FLOOR, alert=False)
        sx = 20 + i * 5.0
        person(d, sx, FLOOR, AMBER, phase=i * 0.22, hat=True, mask=True, s=1.0)
        text(d, (sx - 4, FLOOR - 112), "slowly...", 15, AMBER, False, "mm")
        if i > 26:
            bubble(d, 548, FLOOR - 120, "nothing to see", 15, GREY)
        frames.append(done(im))
    # phase B: training montage
    for i in range(22):
        im, d = canvas()
        corridor(d)
        banner(d, "So we trained it on those tricks", BLUE)
        guard(d, 250, FLOOR, alert=False)
        rrect(d, (356, 104, 614, 196), 10, WHITE, BLUE, 2.5)
        text(d, (376, 128), "slow, patient probes", 15, NAVY, True, "lm")
        text(d, (376, 152), "padded packets", 15, NAVY, True, "lm")
        text(d, (376, 176), "fake handshakes", 15, NAVY, True, "lm")
        for k in range(3):
            if i > 4 + k * 5:
                ell(d, (352, 122 + k * 24, 366, 136 + k * 24), BLUE)
        frames.append(done(im))
    # phase C: same trick, now caught
    for i in range(46):
        im, d = canvas()
        scene(d, "Now the same trick gets caught", GREEN)
        sx = min(20 + i * 5.6, 430)
        caught = i > 32
        guard(d, 560, FLOOR, alert=caught)
        person(d, sx, FLOOR, AMBER, phase=i * 0.22, hat=True, mask=True,
               arms="up" if caught else "swing", frozen=caught)
        if caught:
            ring = 44 + (i - 32) * 2.4
            d.ellipse([(sx - ring) * S, (FLOOR - 56 - ring) * S,
                       (sx + ring) * S, (FLOOR - 56 + ring) * S], outline=RED, width=int(3 * S))
            bubble(d, sx, FLOOR - 128, "caught anyway", 16, GREEN)
        frames.append(done(im))
    for _ in range(14):
        frames.append(frames[-1])
    save(frames, "04_disguise.gif")

# =================================================== 5. haystack / rarity
def gif_haystack():
    frames = []
    import random
    random.seed(7)
    crowd = [(random.uniform(30, 610), random.uniform(112, 282), random.uniform(0.48, 0.70))
             for _ in range(52)]
    crowd.sort(key=lambda p: p[1])
    for i in range(56):
        im, d = canvas()
        rrect(d, (0, 0, W, H), 0, WHITE)
        banner(d, "...and it looks exactly like everybody else", NAVY)
        for n, (x, y, s) in enumerate(crowd):
            person(d, x, y, PALE if i < 30 else (228, 234, 243), phase=n * 1.7, s=s)
        bx, by = 404, 232
        person(d, bx, by, RED if i > 28 else (205, 212, 224), phase=2.0, s=0.72,
               hat=True, mask=True)
        if i > 34:
            r = 26 + min((i - 34) * 1.8, 18)
            d.ellipse([(bx - r) * S, (by - 46 - r) * S, (bx + r) * S, (by - 46 + r) * S],
                      outline=RED, width=int(3 * S))
            bubble(d, bx, by - 98, "found it", 16, RED)
        frames.append(done(im))
    for _ in range(16):
        frames.append(frames[-1])
    save(frames, "05_haystack.gif")

# ================================================= 6. alert -> analyst -> action
def png_response():
    im, d = canvas()
    rrect(d, (0, 0, W, H), 0, WHITE)
    cols = [(104, "1", "ScanShield flags it", RED), (320, "2", "An analyst looks", BLUE),
            (536, "3", "Rate-limit or allow", GREEN)]
    for cx, num, cap, col in cols:
        ell(d, (cx - 17, 24, cx + 17, 58), col)
        text(d, (cx, 42), num, 17, WHITE, True, "mm")
        text(d, (cx, 258), cap, 15, NAVY, True, "mm")
    # 1 - screen with an alert row
    rrect(d, (28, 86, 180, 190), 8, WHITE, PALE, 2)
    rrect(d, (28, 86, 180, 106), 8, NAVY)
    for k in range(3):
        c = RED if k == 0 else PALE
        rrect(d, (40, 118 + k * 22, 168, 132 + k * 22), 4, (253, 231, 235) if k == 0 else (240, 243, 248))
        ell(d, (44, 119 + k * 22, 56, 131 + k * 22), c)
    rrect(d, (84, 190, 124, 206), 3, PALE)
    # 2 - analyst at a desk
    person(d, 300, 206, BLUE, phase=0, s=1.0, arms="reach", reach=0.4, frozen=True, face=1)
    rrect(d, (330, 118, 414, 174), 6, NAVY)
    rrect(d, (336, 124, 408, 168), 3, WHITE)
    line(d, [(344, 136), (382, 136)], PALE, 3); line(d, [(344, 148), (396, 148)], RED, 3)
    line(d, [(344, 160), (374, 160)], PALE, 3)
    rrect(d, (364, 174, 380, 196), 3, NAVY); rrect(d, (344, 196, 400, 202), 3, NAVY)
    # 3 - two outcomes
    rrect(d, (452, 94, 620, 144), 8, (253, 231, 235), RED, 2)
    ell(d, (466, 106, 492, 132), RED); text(d, (479, 119), "!", 14, WHITE, True, "mm")
    text(d, (504, 112), "outside scanner", 14, NAVY, True, "lm")
    text(d, (504, 130), "rate-limit at the edge", 13, GREY, False, "lm")
    rrect(d, (452, 158, 620, 208), 8, (231, 245, 236), GREEN, 2)
    ell(d, (466, 170, 492, 196), GREEN)
    line(d, [(472, 183), (478, 189), (487, 176)], WHITE, 3)
    text(d, (504, 176), "our own IT scan", 14, NAVY, True, "lm")
    text(d, (504, 194), "add to the allow-list", 13, GREY, False, "lm")
    for ax in (196, 424):
        line(d, [(ax, 140), (ax + 26, 140)], PALE, 4)
        d.polygon([((ax + 24) * S, 133 * S), ((ax + 36) * S, 140 * S), ((ax + 24) * S, 147 * S)], fill=PALE)
    done(im).save(os.path.join(OUT, "06_response.png"))
    print("06_response.png")

# =========================================================== 7. hero banner
def png_hero():
    global W
    w0 = W; W = 1280
    im = Image.new("RGB", (W * S, 300 * S), ICE); d = ImageDraw.Draw(im)
    rrect(d, (0, 0, W, 300), 0, NAVY)
    rrect(d, (0, 246, W, 300), 0, (28, 45, 76))
    line(d, [(0, 246), (W, 246)], (46, 66, 100), 2)
    for k in range(9):
        cx = 92 + k * 124
        x0, y0, w, h = cx - 37, 246 - 116, 74, 116
        hit = (k == 6)
        st = (231, 245, 236) if hit else (36, 54, 88)
        rrect(d, (x0, y0, x0 + w, 246), 4, st, (56, 78, 116), 2)
        ell(d, (x0 + w - 18, y0 + 56, x0 + w - 9, y0 + 65), GREEN if hit else (90, 112, 150))
    person(d, 836, 246, RED, phase=1.2, hat=True, mask=True, arms="reach", reach=1, s=1.15)
    guard(d, 1128, 246, alert=True, s=1.2, body=(226, 233, 244))
    im.resize((W, 300), Image.LANCZOS).save(os.path.join(OUT, "07_hero.png"))
    W = w0
    print("07_hero.png")

if __name__ == "__main__":
    jobs = sys.argv[1:] or ["gif_problem", "gif_contrast", "gif_shield", "gif_disguise",
                            "gif_haystack", "png_response", "png_hero"]
    for w in jobs:
        globals()[w]()
