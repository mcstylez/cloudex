"""Draw the mercenary's original pixel sprites at the standard inventory size."""
from pathlib import Path
from PIL import Image, ImageDraw


def save_sprite(name, sprite):
    sprite = sprite.rotate(12)
    out = Image.new("RGBA", sprite.size)
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        out.paste("#281c18", (dx, dy, dx + 32, dy + 32), sprite)
    out.alpha_composite(sprite)
    out.save(Path(__file__).resolve().parents[2] / "assets" / "items" / (name + ".png"))


for name, paint, shine, light in [
    ("comet", "#20879c", "#61c2c6", "#a9ffff"),
    ("arc", "#7147a2", "#a181db", "#d5ff81"),
    ("cinder", "#b44029", "#ec7342", "#ffbb4a"),
]:
    sprite = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(sprite)
    dark = "#303044"
    draw.polygon([(2, 14), (10, 14), (10, 16), (2, 19)], dark)
    draw.rectangle((2, 14, 4, 19), paint)
    draw.line((2, 14, 8, 14), shine)
    draw.polygon([(10, 16), (13, 16), (11, 21), (9, 21)], dark)
    draw.rectangle((10, 13, 19, 17), paint)
    draw.line((10, 13, 19, 13), shine)
    draw.rectangle((19, 14, 29, 16), dark)
    if name == "comet":
        draw.rectangle((11, 10, 16, 12), dark)
        draw.line((16, 10, 16, 11), light)
        draw.rectangle((19, 13, 26, 16), paint)
    elif name == "arc":
        draw.ellipse((14, 16, 20, 22), dark)
        draw.ellipse((16, 18, 18, 20), light)
        draw.rectangle((20, 13, 28, 17), dark)
    else:
        draw.polygon([(18, 13), (29, 11), (29, 19), (18, 17)], dark)
        draw.rectangle((28, 11, 29, 19), paint)
    for x in (20, 22, 24):
        draw.line((x, 13, x, 17 if name == "cinder" else 16), light)
    save_sprite(name, sprite)


def sniper_rifle(d):
    d.polygon([(2, 15), (8, 15), (10, 16), (12, 15), (22, 15), (21, 17),
               (12, 17), (9, 18), (2, 21)], "#793b20")
    d.line([(3, 16), (7, 16), (9, 17)], "#cb8241")
    d.line((2, 15, 2, 21), "#28262c")
    d.point((5, 18), "#dda344")
    d.line((11, 14, 29, 14), "#353940")
    d.line((12, 15, 17, 15), "#667380")
    d.line((17, 16, 21, 16), "#b76432")
    d.line((12, 11, 21, 11), "#404852", 2)
    d.rectangle((10, 10, 12, 12), "#20242a")
    d.rectangle((19, 10, 21, 12), "#282c32")
    d.line((19, 10, 19, 12), "#cb984f")
    d.line((14, 11, 14, 13), "#36393c")
    d.line((17, 11, 17, 13), "#36393c")


def compact_smg(d):
    dark = "#26282d"
    d.line([(2, 18), (10, 13), (2, 13), (2, 19)], dark)
    d.rectangle((3, 12, 7, 13), "#787650")
    d.rectangle((10, 12, 21, 16), dark)
    d.rectangle((11, 12, 20, 13), "#59646b")
    d.line((11, 12, 14, 12), "#9fadb3")
    d.line((12, 16, 10, 22), "#666446", 3)
    d.line([(17, 16), (18, 21), (21, 25)], "#444951", 3)
    d.line([(16, 17), (17, 21), (20, 25)], "#797e83")
    d.rectangle((21, 13, 29, 14), dark)
    d.rectangle((22, 12, 26, 15), "#747750")
    for x in (22, 24, 26):
        d.line((x, 13, x, 15), "#4d503c")


def service_pistol(d):
    d.polygon([(6, 10), (28, 10), (28, 15), (16, 15), (10, 26), (3, 25), (8, 15)], "#262930")
    d.polygon([(6, 10), (8, 8), (27, 8), (29, 10), (29, 12), (6, 12)], "#8a9099")
    d.line((8, 8, 26, 8), "#d2d6d5")
    for x in (7, 9, 11):
        d.line((x, 12, x + 1, 9), "#414654")
    d.line((15, 10, 23, 10), "#eee6cc")
    d.line([(14, 18), (19, 18), (21, 15)], "#34343a")
    d.polygon([(9, 15), (13, 16), (9, 24), (5, 23)], "#8d502e")
    d.line((9, 16, 6, 22), "#bf7548")
    d.rectangle((8, 19, 9, 20), "#e4b76b")


for name, draw_item in [("sniper_rifle", sniper_rifle), ("compact_smg", compact_smg), ("service_pistol", service_pistol)]:
    sprite = Image.new("RGBA", (32, 32))
    draw_item(ImageDraw.Draw(sprite))
    save_sprite(name, sprite)
