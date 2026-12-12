"""Draws assets/items/rpg.png: a 32x32 pixel sprite of the RPG launcher in the style of the other weapon sprites: muzzle right, tilted up a little,
a 1px dark outline, muted shading with grain. There was no public-domain picture to use, so it is drawn here.
  python3 tools/item_images/draw_rpg.py   (then python3 tools/make_item_images.py ... keeps it)"""
import random, pathlib
from PIL import Image, ImageDraw
S = 8; N = 32 * S
im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
OD, ODL, ODD = (88, 92, 58), (108, 112, 72), (62, 66, 42)
MET, METL, METD = (66, 68, 70), (100, 102, 104), (40, 41, 43)
WAR, WARL, WARD = (96, 104, 62), (122, 130, 82), (66, 72, 42)
def P(pts, col): d.polygon([(x * S, y * S) for x, y in pts], fill=col)
# the launch tube (olive), flared venturi at the back (left), a darker band at each end
P([(3, 13.8), (20, 13.8), (20, 17.2), (3, 17.2)], OD); P([(3, 13.8), (20, 13.8), (20, 14.7), (3, 14.7)], ODL); P([(3, 16.5), (20, 16.5), (20, 17.2), (3, 17.2)], ODD)
P([(0.6, 12.8), (3.4, 13.6), (3.4, 17.4), (0.6, 18.2)], METD); P([(0.6, 12.8), (3.4, 13.6), (3.4, 14.4), (0.6, 13.8)], MET)
P([(8, 13.6), (9, 13.6), (9, 17.4), (8, 17.4)], ODD); P([(17.6, 13.6), (18.6, 13.6), (18.6, 17.4), (17.6, 17.4)], ODD)
# the optic on top, the grips and trigger underneath
P([(10, 11.4), (14.6, 11.4), (14.6, 13.8), (10, 13.8)], METD); P([(10, 11.4), (14.6, 11.4), (14.6, 12.1), (10, 12.1)], METL)
P([(14.6, 11.8), (15.6, 11.9), (15.6, 13.2), (14.6, 13.4)], (60, 90, 120))
P([(12, 17.2), (14, 17.2), (13.2, 21.2), (11.2, 21)], METD); P([(14, 18.2), (16.6, 18.2), (16.6, 18.8), (14, 18.8)], METD)
P([(17, 17.2), (18.6, 17.2), (18.2, 20.4), (16.6, 20.2)], ODD)
# the warhead: a long olive cone with a fin collar and a pointed nose (right)
P([(20, 14.2), (21, 13.4), (21, 17.6), (20, 16.8)], METD)
P([(21, 12.8), (26.4, 11.8), (30.6, 15.5), (26.4, 19.2), (21, 18.2)], WAR)
P([(21, 12.8), (26.4, 11.8), (28.4, 13.6), (21, 14.2)], WARL); P([(21, 17), (28.4, 17.4), (26.4, 19.2), (21, 18.2)], WARD)
P([(30, 14.9), (31.6, 15.5), (30, 16.1)], METD)
im = im.rotate(9, resample=Image.BICUBIC, center=(N / 2, N / 2 + 8))
sm = im.resize((32, 32), Image.BOX); px = sm.load(); rnd = random.Random(7)
out = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); o = out.load()
solid = {(x, y) for y in range(32) for x in range(32) if px[x, y][3] > 110}
for x, y in solid:
    r, g, b, a = px[x, y]; k = a / 255; r, g, b = r / k, g / k, b / k
    n = rnd.uniform(-9, 9); o[x, y] = tuple(max(0, min(255, int(c + n))) for c in (r, g, b)) + (255,)
for y in range(32):
    for x in range(32):
        if (x, y) not in solid and any((x + dx, y + dy) in solid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): o[x, y] = (40, 28, 24, 255)
out.save(pathlib.Path(__file__).resolve().parents[2] / "assets" / "items" / "rpg.png")
