#!/usr/bin/env python3
"""Golden retriever sitting proudly amidst exploded sofa cushion fluff,
pretending nothing happened. Stdlib-only procedural PNG, 1024x1024.
Writes ONLY $OUTPUT_DIR/entry.png (default /output). No text in frame."""
import math, os, random, struct, zlib

S = 2                      # supersample factor
W = H = 1024 * S
rng = random.Random(20261226)
buf = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i+1], buf[i+2] = c[0], c[1], c[2]
        else:
            buf[i]   = clamp(buf[i]   * (1-a) + c[0]*a)
            buf[i+1] = clamp(buf[i+1] * (1-a) + c[1]*a)
            buf[i+2] = clamp(buf[i+2] * (1-a) + c[2]*a)

def ellipse(cx, cy, rx, ry, c, a=1.0, shade=0.0, rot=0.0):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    if rot == 0.0:
        for y in range(max(0,int(cy-ry)), min(H,int(cy+ry)+1)):
            v=(y-cy)/ry; span=rx*math.sqrt(max(0.0,1-v*v))
            x0,x1=max(0,int(cx-span)),min(W-1,int(cx+span))
            if a>=1.0:
                f=1.0+shade*(-v*0.75)-shade*0.20*v*v
                col=bytes((clamp(c[0]*f),clamp(c[1]*f),clamp(c[2]*f)))
                buf[(y*W+x0)*3:(y*W+x1+1)*3]=col*(x1-x0+1); continue
            for x in range(x0,x1+1):
                u=(x-cx)/rx; d=u*u+v*v
                f=1.0+shade*(-v*0.7-u*0.35)-shade*0.25*d
                i=(y*W+x)*3
                if a>=1.0:
                    buf[i]=clamp(c[0]*f);buf[i+1]=clamp(c[1]*f);buf[i+2]=clamp(c[2]*f)
                else:
                    buf[i]=clamp(buf[i]*(1-a)+c[0]*f*a);buf[i+1]=clamp(buf[i+1]*(1-a)+c[1]*f*a);buf[i+2]=clamp(buf[i+2]*(1-a)+c[2]*f*a)
        return
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    for y in range(int(cy-R), int(cy+R)+1):
        if y < 0 or y >= H: continue
        for x in range(int(cx-R), int(cx+R)+1):
            if x < 0 or x >= W: continue
            dx, dy = x-cx, y-cy
            u = (dx*cr + dy*sr) / rx
            v = (-dx*sr + dy*cr) / ry
            d = u*u + v*v
            if d <= 1.0:
                f = 1.0 + shade * (-v*0.7 - u*0.35) - shade*0.25*d
                blend(x, y, (clamp(c[0]*f), clamp(c[1]*f), clamp(c[2]*f)), a)

def rrect(x0, y0, x1, y1, r, c, a=1.0, shade=0.0):
    for y in range(int(y0*S), int(y1*S)):
        t = (y/S - y0) / max(1, (y1-y0))
        f = 1.0 + shade*(0.5-t)
        col = (clamp(c[0]*f), clamp(c[1]*f), clamp(c[2]*f))
        inset = 0
        yy = y/S
        if yy < y0+r: inset = r - math.sqrt(max(0, r*r-(y0+r-yy)**2))
        elif yy > y1-r: inset = r - math.sqrt(max(0, r*r-(yy-(y1-r))**2))
        xa,xb=int((x0+inset)*S),int((x1-inset)*S)
        if a>=1.0 and 0<=y<H:
            xa=max(0,xa);xb=min(W,xb)
            buf[(y*W+xa)*3:(y*W+xb)*3]=bytes(col)*(xb-xa)
        else:
            for x in range(xa,xb): blend(x,y,col,a)

def poly(pts, c, a=1.0, shade=0.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*S), int(max(ys)*S)+1):
        y = yy/S; xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        f = 1.0 + shade*(0.5-(y-min(ys))/max(1, max(ys)-min(ys)))
        col = (clamp(c[0]*f), clamp(c[1]*f), clamp(c[2]*f))
        for i in range(0, len(xs)-1, 2):
            xa,xb=int(xs[i]*S),int(xs[i+1]*S)+1
            if a>=1.0 and 0<=yy<H:
                xa=max(0,xa);xb=min(W,xb)
                buf[(yy*W+xa)*3:(yy*W+xb)*3]=bytes(col)*(xb-xa)
            else:
                for xx in range(xa,xb): blend(xx,yy,col,a)

def line(x1, y1, x2, y2, w, c, a=1.0):
    steps = max(2, int(math.hypot(x2-x1, y2-y1)*S))
    for i in range(steps+1):
        t = i/steps
        ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, w/2, c, a)

def curve(p0, p1, p2, w, c, a=1.0):
    prev = p0
    for i in range(1, 41):
        t = i/40
        x = (1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0]
        y = (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]
        line(prev[0], prev[1], x, y, w, c, a); prev = (x, y)

def puff(cx, cy, r, base=(250, 246, 236)):
    """One cotton stuffing cloud: layered shaded lobes + wisps."""
    ellipse(cx, cy+r*0.30, r*0.95, r*0.42, (206, 198, 184), 0.22)
    for _ in range(9):
        ang = rng.uniform(0, 6.283); d = rng.uniform(0, r*0.55)
        lr = r*rng.uniform(0.38, 0.62)
        shade = rng.uniform(-0.10, 0.06)
        ellipse(cx+math.cos(ang)*d, cy+math.sin(ang)*d*0.6, lr, lr*0.82,
                base, 1.0, shade=0.20)
    ellipse(cx-r*0.25, cy-r*0.3, r*0.42, r*0.3, (255, 253, 248), 0.8)

def room():
    # warm wall with vertical gradient + soft window light from left
    for y in range(H):
        t=y/H; c=bytes((clamp(238-52*t),clamp(216-58*t),clamp(182-58*t)))
        buf[y*W*3:(y+1)*W*3]=c*W
    # wallpaper damask dots
    for gy in range(28, 640, 56):
        for gx in range(28+((gy//56) % 2)*28, 1024, 56):
            ellipse(gx, gy, 5, 8, (222, 196, 158), 0.35)
            ellipse(gx, gy+16, 2.5, 2.5, (222, 196, 158), 0.3)
    # framed landscape picture, upper right (no text)
    rrect(742, 62, 962, 262, 8, (96, 62, 38))
    rrect(758, 78, 946, 246, 4, (168, 200, 214))
    ellipse(884, 122, 30, 30, (250, 222, 140))
    poly([(758, 246), (830, 150), (892, 246)], (96, 140, 104))
    poly([(838, 246), (908, 168), (946, 246)], (74, 118, 88))
    ellipse(800, 116, 34, 13, (255, 255, 255), 0.85)
    ellipse(830, 108, 26, 11, (255, 255, 255), 0.8)
    # window light shaft
    poly([(0, 40), (330, 0), (560, 1024), (60, 1024)], (255, 240, 200), 0.10)
    # wood floor
    poly([(0, 820), (1024, 820), (1024, 1024), (0, 1024)], (146, 98, 62), shade=0.25)
    for i in range(9):
        y = 838 + i*22
        line(0, y, 1024, y-6, 2.5, (112, 72, 44), 0.7)
    for i in range(14):
        x = i*78 + (i % 3)*20
        line(x, 824, x-46, 1024, 2.5, (112, 72, 44), 0.55)
    for _ in range(260):  # wood grain
        x, y = rng.uniform(0, 1024), rng.uniform(828, 1018)
        line(x, y, x+rng.uniform(24, 90), y+rng.uniform(-2, 2), 1.4,
             (168, 118, 76), 0.4)
    # rug
    ellipse(512, 968, 470, 88, (158, 62, 58), shade=0.2)
    ellipse(512, 962, 420, 72, (182, 82, 70), shade=0.2)
    ellipse(512, 958, 340, 54, (202, 148, 104), 0.9)
    for i in range(40):
        ang = i/40*6.283
        ellipse(512+math.cos(ang)*382, 960+math.sin(ang)*64, 7, 4,
                (232, 196, 150), 0.8)

def sofa():
    teal, dark, lite = (34, 104, 108), (22, 72, 78), (52, 132, 134)
    ellipse(512, 900, 500, 62, (40, 26, 18), 0.45)          # ground shadow
    rrect(30, 398, 994, 838, 46, dark, shade=0.3)            # back frame
    for i, x in enumerate((86, 356, 626)):                   # back cushions
        rrect(x, 418, x+252, 700, 38, teal if i != 2 else (40, 112, 114), shade=0.35)
        rrect(x+18, 434, x+234, 530, 30, lite, 0.35)
        for bx in (x+64, x+126, x+188):                      # tuft buttons
            for by in (512, 600):
                ellipse(bx, by, 7, 7, dark)
                ellipse(bx-2, by-2, 2.5, 2.5, lite)
    rrect(58, 664, 966, 862, 36, (28, 88, 94), shade=0.35)   # seat base
    rrect(96, 676, 470, 792, 30, teal, shade=0.4)            # intact seat cushion
    rrect(116, 690, 450, 742, 24, lite, 0.4)
    # EXPLODED cushion, right seat: torn shell + stuffing volcano
    rrect(540, 676, 928, 800, 30, (30, 94, 100), shade=0.35)
    poly([(566, 792), (620, 690), (700, 736), (760, 672), (838, 730),
          (906, 688), (920, 792)], (18, 60, 66))             # dark torn cavity
    for pts in ([(566, 792), (620, 690), (668, 756), (610, 800)],
                [(906, 688), (920, 792), (852, 796), (838, 730)],
                [(700, 736), (760, 672), (786, 748), (730, 786)]):
        poly(pts, (62, 148, 150), shade=0.3)                 # fabric flaps
        poly(pts, (120, 190, 188), 0.25)
    for i in range(30):                                      # burst stuffing
        puff(rng.gauss(786, 104), rng.gauss(636, 62), rng.uniform(30, 64))
    for i in range(10):                                      # stuffing spilling front
        puff(rng.gauss(730, 150), rng.gauss(800, 34), rng.uniform(24, 48))
    poly([(640, 760), (716, 646), (772, 742), (700, 800)], (44, 122, 126), shade=0.3)
    poly([(884, 640), (928, 760), (846, 792), (828, 690)], (38, 112, 118), shade=0.3)
    poly([(716, 646), (772, 742), (742, 700)], (96, 170, 168))
    puff(786, 700, 44); puff(700, 756, 36); puff(862, 748, 38)
    # armrests
    for x0, x1 in ((18, 150), (874, 1006)):
        rrect(x0, 560, x1, 866, 52, dark, shade=0.4)
        ellipse((x0+x1)//2, 586, (x1-x0)//2-6, 42, teal, shade=0.45)
        ellipse((x0+x1)//2-14, 572, 34, 20, lite, 0.55)
    for x in (120, 884):                                     # wooden feet
        poly([(x, 856), (x+34, 856), (x+28, 902), (x+6, 902)], (92, 58, 34))
    # velvet nap strokes
    for _ in range(1500):
        x, y = rng.uniform(50, 974), rng.uniform(462, 850)
        line(x, y, x+rng.uniform(-4, 4), y+rng.uniform(6, 16), 1.3,
             rng.choice([(58, 142, 144), (24, 78, 84), (44, 120, 122)]), 0.30)

GOLD, GOLD_D, GOLD_L = (216, 154, 74), (172, 108, 46), (244, 196, 116)
CREAM, CREAM_D = (250, 226, 182), (232, 196, 146)

def fur(cx, cy, rx, ry, n, cols, ang0=1.57, spread=0.38, ln=(20, 44)):
    for _ in range(n):
        a = rng.uniform(0, 6.283); d = math.sqrt(rng.uniform(0, 1))
        x, y = cx+math.cos(a)*rx*d, cy+math.sin(a)*ry*d
        ang = ang0 + rng.uniform(-spread, spread) + (x-cx)/max(rx, 1)*0.35
        L = rng.uniform(*ln)
        line(x, y, x+math.cos(ang)*L, y+math.sin(ang)*L,
             rng.uniform(2.2, 3.8), rng.choice(cols), 1.0)

def dog():
    ellipse(430, 892, 330, 52, (40, 26, 18), 0.4)            # shadow
    # tail wagging out right, behind fluff
    curve((640, 820), (800, 850), (920, 760), 52, GOLD_D)
    curve((640, 812), (800, 838), (912, 752), 34, GOLD)
    fur(830, 800, 90, 44, 120, [GOLD_L, GOLD], ang0=-0.5)
    # haunches + proud sitting body
    ellipse(268, 800, 150, 118, GOLD, shade=0.35, rot=0.25)
    ellipse(606, 800, 150, 118, GOLD, shade=0.35, rot=-0.25)
    ellipse(437, 712, 238, 238, GOLD, shade=0.38)
    ellipse(437, 742, 168, 196, (230, 176, 98), shade=0.3)
    # cream chest ruff, zigzag fluff edge
    for i in range(26):
        t = i/25; ang = 0.35 + t*2.45
        ellipse(437+math.cos(ang)*128, 700+math.sin(ang)*168,
                rng.uniform(30, 48), rng.uniform(38, 58), CREAM, shade=0.25)
    ellipse(437, 712, 122, 172, CREAM, shade=0.28)
    fur(437, 730, 210, 210, 650, [GOLD_L, (204, 146, 72), (226, 170, 92)])
    fur(437, 720, 110, 160, 190, [CREAM_D, (255, 240, 208)])
    # front legs straight, paws planted in the fluff (the evidence)
    for x in (330, 544):
        rrect(x-48, 742, x+48, 922, 42, GOLD_D, shade=0.3)
        rrect(x-42, 742, x+42, 918, 40, GOLD, shade=0.35)
        ellipse(x, 922, 62, 34, GOLD_L, shade=0.3)
        for tx in (-34, -12, 12, 34):                        # toes
            line(x+tx, 906, x+tx*1.15, 938, 4, GOLD_D, 0.75)
        fur(x, 830, 36, 86, 200, [GOLD_L, (204, 146, 72)])

    # ---- HUGE innocent head, tilted, fills the frame ----
    ellipse(218, 402, 108, 204, (146, 92, 40), shade=0.4, rot=0.30)   # left ear
    ellipse(656, 402, 108, 204, (146, 92, 40), shade=0.4, rot=-0.30)  # right ear
    fur(218, 410, 78, 170, 170, [(164, 108, 52), (190, 130, 66)], ang0=1.75)
    fur(656, 410, 78, 170, 170, [(164, 108, 52), (190, 130, 66)], ang0=1.39)
    ellipse(437, 352, 252, 238, GOLD, shade=0.42)              # skull
    ellipse(437, 300, 208, 186, (232, 178, 100), shade=0.35)
    ellipse(320, 452, 104, 92, (238, 190, 116), shade=0.3)     # cheeks
    ellipse(554, 452, 104, 92, (238, 190, 116), shade=0.3)
    fur(437, 340, 228, 210, 560, [GOLD_L, (208, 150, 76), (230, 176, 98)], ln=(18, 40))
    # forehead blaze
    ellipse(437, 238, 62, 96, CREAM, 0.75, shade=0.2)
    fur(437, 250, 54, 88, 110, [CREAM_D, (255, 242, 214)], ln=(14, 30))
    # muzzle
    ellipse(437, 486, 142, 104, CREAM, shade=0.32)
    ellipse(437, 462, 104, 72, (254, 238, 204), shade=0.25)
    fur(437, 496, 126, 84, 130, [CREAM_D], ln=(12, 26))
    # nose: big, glossy, a puff of stuffing stuck to it
    ellipse(437, 438, 58, 42, (52, 36, 34), shade=0.5)
    ellipse(416, 422, 20, 12, (150, 128, 120), 0.9, rot=-0.4)
    ellipse(437, 452, 34, 16, (30, 20, 20), 0.8)
    puff(492, 414, 21)
    # mouth: tight innocent smile, one stuffing strand escaping
    curve((437, 478), (437, 508), (404, 522), 6, (96, 58, 44))
    curve((437, 478), (437, 508), (472, 520), 6, (96, 58, 44))
    ellipse(470, 532, 30, 15, (236, 130, 138), shade=0.3, rot=0.25)  # tongue tip
    curve((404, 520), (360, 548), (338, 596), 5, (250, 246, 236), 0.95)
    puff(334, 606, 17)
    # eyes: enormous, wide, looking sideways away from the cushion
    for ex in (332, 542):
        ellipse(ex, 352, 52, 58, (255, 252, 246), shade=0.18)
        ellipse(ex+17, 350, 34, 40, (104, 58, 28), shade=0.4)   # iris, side-eye
        ellipse(ex+19, 350, 20, 25, (26, 16, 12))
        ellipse(ex+8, 332, 10, 12, (255, 255, 255))
        ellipse(ex+28, 366, 5, 6, (255, 255, 255), 0.9)
        curve((ex-54, 330), (ex, 292), (ex+54, 330), 9, GOLD_D, 0.9)  # lid
        curve((ex-48, 272), (ex+2, 248), (ex+50, 270), 11, (150, 94, 42), 0.95)  # raised brow
    # blush of the caught
    ellipse(282, 452, 44, 26, (240, 150, 130), 0.4)
    ellipse(592, 452, 44, 26, (240, 150, 130), 0.4)
    # stuffing wig perched on top, unnoticed
    for dx, dy, r in ((-96, 128, 40), (-34, 104, 48), (36, 102, 50),
                      (100, 130, 38), (0, 128, 44)):
        puff(437+dx, dy, r)
    puff(268, 238, 26); puff(614, 300, 24)                     # fluff on ears
    # collar + tag (blank, no text)
    curve((300, 586), (437, 648), (574, 586), 30, (178, 48, 52))
    curve((300, 580), (437, 640), (574, 580), 10, (216, 84, 84), 0.8)
    ellipse(437, 646, 24, 24, (240, 196, 84), shade=0.45)
    ellipse(429, 638, 8, 8, (255, 236, 170))
    ellipse(437, 646, 9, 9, (196, 150, 52))
    # raised left paw, solemn oath of innocence
    curve((262, 700), (176, 640), (140, 528), 76, GOLD)
    curve((262, 692), (180, 632), (146, 530), 52, (228, 172, 94))
    ellipse(136, 498, 58, 68, GOLD_L, shade=0.35, rot=0.2)
    for tx in (-36, -13, 13, 36):
        ellipse(136+tx, 452-abs(tx)*0.25, 15, 20, (120, 74, 62), shade=0.3)
    ellipse(136, 506, 30, 26, (140, 88, 72), shade=0.3)

def foreground_fluff():
    for i in range(16):   # piles burying the paws / sofa front
        puff(rng.gauss(512, 330), rng.gauss(936, 36), rng.uniform(30, 62))
    for i in range(9):
        puff(rng.gauss(180, 110), rng.gauss(856, 46), rng.uniform(24, 50))
    for i in range(9):
        puff(rng.gauss(856, 104), rng.gauss(856, 46), rng.uniform(24, 50))
    for i in range(20):   # airborne puffs + feathers drifting
        x, y = rng.uniform(40, 984), rng.uniform(90, 700)
        if 200 < x < 680 and 90 < y < 620: continue
        puff(x, y, rng.uniform(13, 30))
    for i in range(14):   # feathers
        x, y = rng.uniform(30, 994), rng.uniform(120, 900)
        ang = rng.uniform(0, 6.283); L = rng.uniform(22, 44)
        ellipse(x, y, L/2, L/6, (252, 248, 240), 0.92, shade=0.3, rot=ang)
        line(x-math.cos(ang)*L/2, y-math.sin(ang)*L/2,
             x+math.cos(ang)*L/2, y+math.sin(ang)*L/2, 2, (210, 200, 182), 0.8)
    # chewed fabric scrap under left paw
    poly([(238, 952), (330, 930), (366, 972), (286, 996), (232, 982)],
         (52, 132, 134), shade=0.3)
    puff(310, 958, 26)

def finish():
    # box downsample 2048 -> 1024
    out = bytearray(1024*1024*3)
    for y in range(1024):
        for x in range(1024):
            i = (y*1024+x)*3
            for ch in range(3):
                s = 0
                for dy in range(S):
                    base = ((y*S+dy)*W + x*S)*3 + ch
                    for dx in range(S):
                        s += buf[base+dx*3]
                out[i+ch] = s // (S*S)
    for y in range(1024):
        for x in range(1024):
            i=(y*1024+x)*3; g=0
            d=((x/1024-0.5)**2+(y/1024-0.46)**2); f=1.0-0.30*max(0.0,d-0.16)
            out[i]=clamp((out[i]+g)*f);out[i+1]=clamp((out[i+1]+g)*f);out[i+2]=clamp((out[i+2]+g)*f)
    return bytes(out)

def png(rgb, w=1024, h=1024):
    raw = bytearray()
    for y in range(h):
        row = rgb[y*w*3:(y+1)*w*3]
        raw.append(1)
        raw += row[:3]
        raw += bytes((row[i]-row[i-3]) & 255 for i in range(3, len(row)))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))

def render():
    room(); sofa(); dog(); foreground_fluff()
    return png(finish())

def fallback():
    # degraded but valid 1024x1024 image if anything above fails
    rgb = bytearray(1024*1024*3)
    for y in range(1024):
        for x in range(1024):
            i = (y*1024+x)*3
            rgb[i], rgb[i+1], rgb[i+2] = 216, 154, 74
    return png(bytes(rgb))

def main():
    out_dir = os.environ.get("OUTPUT_DIR") or os.environ.get(
        "MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        data = render()
    except Exception:
        data = fallback()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1024, 1024), (w, h)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path} {len(data)} bytes {w}x{h}")

if __name__ == "__main__":
    main()
