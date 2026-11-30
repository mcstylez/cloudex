import sys, os, json
from PIL import Image, ImageDraw, ImageFilter
from collections import deque
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def cutout(im):
    im = im.convert("RGB"); im.thumbnail((360, 360)); W, H = im.size; px = im.load()
    # background colour: median of the border
    border = [px[x, 0] for x in range(W)] + [px[x, H - 1] for x in range(W)] + [px[0, y] for y in range(H)] + [px[W - 1, y] for y in range(H)]
    bg = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))
    close = lambda c: sum((c[i] - bg[i]) ** 2 for i in range(3)) < 34 ** 2
    if sum(close(c) for c in border) < .8 * len(border): return None, 0     # not a plain background
    mask = [[0] * W for _ in range(H)]; q = deque()
    for x in range(W): q.extend([(x, 0), (x, H - 1)])
    for y in range(H): q.extend([(0, y), (W - 1, y)])
    while q:
        x, y = q.popleft()
        if mask[y][x] or not close(px[x, y]): continue
        mask[y][x] = 1
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and not mask[ny][nx]: q.append((nx, ny))
    a = Image.new("L", (W, H)); a.putdata([0 if mask[y][x] else 255 for y in range(H) for x in range(W)]); a = a.filter(ImageFilter.MinFilter(3))
    fg = sum(1 for v in a.getdata() if v) / (W * H)
    rgba = im.convert("RGBA"); rgba.putalpha(a); bb = a.getbbox()
    return (rgba.crop(bb) if bb else None), fg
def pixelate(im, N=32):
    w, h = im.size; s = (N - 4) / max(w, h); im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    c = Image.new("RGBA", (N, N), (0, 0, 0, 0)); c.paste(im, ((N - im.width) // 2, (N - im.height) // 2), im)
    rgb = c.convert("RGB").quantize(colors=20, method=Image.MEDIANCUT).convert("RGB"); al = c.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    out = rgb.convert("RGBA"); out.putalpha(al); p = out.load()
    # a dark outline round the shape, like handheld-game item sprites
    edge = [(x, y) for y in range(N) for x in range(N) if p[x, y][3] == 0 and any(0 <= x + dx < N and 0 <= y + dy < N and p[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge: p[x, y] = (40, 28, 24, 255)
    return out
meta = json.load(open(f"{SRC}/meta.json")); byfile = {v["file"]: k for k, v in meta.items()}; res = {}
for item in sorted(os.listdir(SRC)):
    if not os.path.isdir(f"{SRC}/{item}"): continue
    for f in sorted(os.listdir(f"{SRC}/{item}")):
        fn = f"{SRC}/{item}/{f}"
        try: im = Image.open(fn); im.load()
        except Exception: continue
        cut, fg = cutout(im)
        if cut is None or not (.08 < fg < .8):   # photo with a busy background: let the model cut it out
            try:
                from rembg import remove, new_session
                global SESSION
                if "SESSION" not in globals(): SESSION = new_session("u2net")
                sm = im.convert("RGB"); sm.thumbnail((400, 400)); o = remove(sm, session=SESSION); a = o.getchannel("A").point(lambda v: 255 if v > 128 else 0)
                fg = sum(1 for v in a.getdata() if v) / (a.width * a.height); bb = a.getbbox(); o.putalpha(a)
                cut = o.crop(bb) if bb and .06 < fg < .85 else None
            except Exception as e: print("rembg", e); cut = None
            if cut is None: continue
        px = pixelate(cut); name = f"{item}_{f.split('.')[0]}"; px.save(f"{OUT}/{name}.png")
        res.setdefault(item, []).append({"name": name, "id": byfile.get(fn), "fg": round(fg, 2)})
json.dump(res, open(f"{OUT}/cands.json", "w"), indent=1)
# contact sheet: each item on a row, candidates enlarged 3x and numbered
rows = sorted(res); S = 96; sheet = Image.new("RGB", (110 + S * 16, S * max(1, len(rows))), (234, 246, 255)); d = ImageDraw.Draw(sheet)
for r, item in enumerate(rows):
    d.text((4, r * S + 40), item, fill=(10, 60, 100))
    for c, cd in enumerate(res[item][:16]):
        im = Image.open(f"{OUT}/{cd['name']}.png").resize((S - 16, S - 16), Image.NEAREST); sheet.paste(im, (110 + c * S, r * S + 8), im); d.text((110 + c * S, r * S), cd["name"].split("_")[-1], fill=(200, 0, 0))
sheet.save(f"{OUT}/sheet.png"); print({k: len(v) for k, v in res.items()})
