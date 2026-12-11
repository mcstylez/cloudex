"""Draws assets/items/assault_rifle.png: a 32x32 pixel sprite of the assault rifle in the style of the other weapon sprites: muzzle right, tilted up a little,
a 1px dark outline, muted shading with grain. There was no public-domain picture to use, so it is drawn here.
  python3 tools/item_images/draw_assault_rifle.py   (then python3 tools/make_item_images.py ... keeps it)"""
import random, pathlib
from PIL import Image, ImageDraw
S = 8; N = 32 * S
im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
OD, ODL, ODD = (88, 92, 58), (104, 108, 70), (62, 66, 42)
MET, METL, METD = (66, 68, 70), (96, 98, 100), (44, 45, 47)
def P(pts, col): d.polygon([(x * S, y * S) for x, y in pts], fill=col)
# stock (olive) with a butt pad
P([(2, 15), (9, 14.4), (9.5, 17.2), (4, 18.8), (2, 18.8)], OD); P([(2, 15), (9, 14.4), (9, 15.3), (2, 16)], ODL)
P([(1.2, 14.8), (2.4, 14.8), (2.4, 19), (1.2, 19)], METD)
# buffer tube + receiver
P([(9, 14.6), (12, 14.4), (12, 16.6), (9, 16.8)], METD)
P([(11.5, 13.4), (19, 13.4), (19, 17.2), (11.5, 17.4)], MET); P([(11.5, 13.4), (19, 13.4), (19, 14.3), (11.5, 14.4)], METL)
# carry handle with the sight
P([(12.5, 11.4), (18, 11.4), (18, 12.4), (17, 12.4), (17, 13.4), (13.5, 13.4), (13.5, 12.4), (12.5, 12.4)], METD)
P([(12.5, 11.4), (18, 11.4), (18, 11.9), (12.5, 11.9)], METL)
# handguard (olive, ribbed)
P([(19, 13.6), (26, 13.6), (26, 16.6), (19, 16.8)], OD); P([(19, 13.6), (26, 13.6), (26, 14.4), (19, 14.5)], ODL)
for x in range(20, 26, 2): P([(x, 14.6), (x + .7, 14.6), (x + .7, 16.4), (x, 16.4)], ODD)
# barrel, front sight post, muzzle
P([(26, 14.6), (31, 14.6), (31, 15.6), (26, 15.6)], METD); P([(24.6, 11.8), (25.6, 11.8), (25.8, 13.6), (24.4, 13.6)], METD)
P([(29.6, 14.2), (31.4, 14.2), (31.4, 16), (29.6, 16)], MET)
# curved magazine
P([(16.2, 17.2), (18.8, 17.2), (19.4, 20), (20.8, 22.8), (18.4, 23.8), (17, 20.6)], METD); P([(16.2, 17.2), (17.1, 17.2), (17.8, 20.6), (19.2, 23.4), (18.4, 23.8), (17, 20.6)], MET)
# pistol grip + trigger guard
P([(11.4, 17.2), (13.4, 17.2), (12.6, 21.4), (10.6, 21.2)], ODD); P([(13.4, 18.4), (16.2, 18.4), (16.2, 19), (13.4, 19)], METD)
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
out.save(pathlib.Path(__file__).resolve().parents[2] / "assets" / "items" / "assault_rifle.png")
