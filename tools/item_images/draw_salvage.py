"""Draw the mercenary's original pixel sprites at the standard inventory size."""
from pathlib import Path
from PIL import Image, ImageDraw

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
    sprite = sprite.rotate(12)
    out = Image.new("RGBA", sprite.size)
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        out.paste("#281c18", (dx, dy, dx + 32, dy + 32), sprite)
    out.alpha_composite(sprite)
    out.save(Path(__file__).resolve().parents[2] / "assets" / "items" / (name + ".png"))
