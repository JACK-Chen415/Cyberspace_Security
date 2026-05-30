from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "deliverables" / "assets"
HERO = OUT_DIR / "guardflow_gateway_hero.png"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int, fill: tuple[int, int, int, int], outline: tuple[int, int, int, int] | None = None, width: int = 1) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def glow(base: Image.Image, box: tuple[int, int, int, int], color: tuple[int, int, int, int], radius: int = 34) -> None:
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=28, fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    base.alpha_composite(layer)


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: tuple[int, int, int, int], width: int = 5) -> None:
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 18
    spread = 0.45
    p1 = (end[0] - length * math.cos(angle - spread), end[1] - length * math.sin(angle - spread))
    p2 = (end[0] - length * math.cos(angle + spread), end[1] - length * math.sin(angle + spread))
    draw.polygon([end, p1, p2], fill=color)


def make_hero() -> None:
    random.seed(18)
    width, height = 1800, 1120
    img = Image.new("RGBA", (width, height), (7, 20, 39, 255))
    px = img.load()

    for y in range(height):
        for x in range(width):
            nx = x / width
            ny = y / height
            radial = max(0, 1 - math.hypot(nx - 0.52, ny - 0.48) * 1.7)
            blue = int(34 + 48 * radial + 16 * nx)
            green = int(23 + 38 * radial + 18 * (1 - ny))
            red = int(7 + 14 * radial)
            px[x, y] = (red, green, blue, 255)

    draw = ImageDraw.Draw(img, "RGBA")

    for x in range(80, width, 90):
        draw.line([(x, 70), (x, height - 70)], fill=(74, 144, 190, 32), width=1)
    for y in range(80, height, 90):
        draw.line([(70, y), (width - 70, y)], fill=(74, 144, 190, 28), width=1)

    for _ in range(110):
        x = random.randint(80, width - 80)
        y = random.randint(80, height - 80)
        r = random.choice([2, 2, 3, 4])
        c = random.choice([(103, 232, 249, 82), (45, 212, 191, 72), (147, 197, 253, 66)])
        draw.ellipse((x - r, y - r, x + r, y + r), fill=c)

    gateway = (655, 260, 1145, 850)
    glow(img, gateway, (20, 184, 166, 76), 42)
    draw = ImageDraw.Draw(img, "RGBA")
    rounded(draw, gateway, 38, (12, 37, 64, 238), (122, 241, 226, 190), 4)
    rounded(draw, (700, 326, 1100, 790), 26, (9, 28, 50, 255), (37, 99, 235, 155), 2)

    shield = [(900, 360), (1048, 424), (1026, 630), (900, 742), (774, 630), (752, 424)]
    draw.polygon(shield, fill=(15, 118, 110, 230), outline=(153, 246, 228, 230))
    draw.line([(828, 544), (884, 610), (982, 484)], fill=(255, 255, 255, 245), width=18, joint="curve")
    draw.text((790, 796), "GUARDFLOW", font=font(43, True), fill=(236, 254, 255, 255))
    draw.text((751, 852), "Runtime Security Gateway", font=font(26), fill=(165, 243, 252, 220))

    left_nodes = [
        ("USER", 210, 230, (37, 99, 235)),
        ("DOC", 190, 440, (8, 145, 178)),
        ("RAG", 225, 650, (217, 119, 6)),
        ("WEB", 330, 835, (100, 116, 139)),
    ]
    right_nodes = [
        ("LLM", 1440, 250, (22, 163, 74)),
        ("TOOLS", 1485, 485, (220, 38, 38)),
        ("AUDIT", 1390, 740, (37, 99, 235)),
        ("POLICY", 1235, 900, (15, 118, 110)),
    ]

    def draw_node(label: str, x: int, y: int, color: tuple[int, int, int]) -> None:
        glow(img, (x - 95, y - 50, x + 95, y + 50), (*color, 40), 22)
        d = ImageDraw.Draw(img, "RGBA")
        rounded(d, (x - 95, y - 50, x + 95, y + 50), 22, (248, 250, 252, 232), (*color, 230), 3)
        d.ellipse((x - 72, y - 20, x - 32, y + 20), fill=(*color, 225))
        d.text((x - 18, y - 15), label, font=font(25, True), fill=(15, 23, 42, 255))

    for label, x, y, color in left_nodes + right_nodes:
        draw_node(label, x, y, color)

    draw = ImageDraw.Draw(img, "RGBA")
    for _, x, y, color in left_nodes:
        draw_arrow(draw, (x + 105, y), (650, 555), (*color, 188), width=6)
    for _, x, y, color in right_nodes:
        draw_arrow(draw, (1150, 555), (x - 110, y), (*color, 188), width=6)

    rounded(draw, (540, 90, 1260, 178), 22, (248, 250, 252, 236), (96, 165, 250, 210), 2)
    draw.text((590, 116), "Trust Boundary  /  Sensitive Flow  /  Tool Firewall", font=font(32, True), fill=(8, 35, 63, 255))

    risk_panel = (1220, 92, 1655, 182)
    rounded(draw, risk_panel, 18, (127, 29, 29, 220), (252, 165, 165, 240), 2)
    draw.text((1250, 120), "BLOCK EXFILTRATION", font=font(30, True), fill=(254, 226, 226, 255))
    draw.line([(1395, 548), (1595, 548)], fill=(248, 113, 113, 230), width=10)
    draw.line([(1395, 510), (1595, 585)], fill=(248, 113, 113, 230), width=9)
    draw.line([(1395, 585), (1595, 510)], fill=(248, 113, 113, 230), width=9)

    vignette = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for i in range(120):
        alpha = int(2.6 * i)
        vd.rectangle((i, i, width - i, height - i), outline=(0, 0, 0, max(0, 170 - alpha)), width=1)
    img = Image.alpha_composite(img, vignette)
    img = img.convert("RGB")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img.save(HERO, "PNG", optimize=True)
    print(HERO)


if __name__ == "__main__":
    make_hero()
