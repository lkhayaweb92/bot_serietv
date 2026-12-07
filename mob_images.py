import io
import struct
import zlib

PALETTES = {
    "saibaman": ((21, 128, 61), (132, 204, 22), "SAIBAMAN"),
    "radish": ((76, 29, 149), (168, 85, 247), "RADISH"),
    "nappa": ((124, 45, 18), (249, 115, 22), "NAPPA"),
    "vegeta": ((30, 58, 138), (59, 130, 246), "VEGETA"),
    "dodoria": ((131, 24, 67), (236, 72, 153), "DODORIA"),
    "zarbon": ((6, 95, 70), (52, 211, 153), "ZARBON"),
    "ginew": ((88, 28, 135), (192, 132, 252), "SQUADRA GINEW"),
    "freezer": ((59, 7, 100), (232, 121, 249), "FREEZER"),
    "saiyan": ((127, 29, 29), (239, 68, 68), "GUERRIERO SAIYAN"),
    "red_ribbon": ((153, 27, 27), (220, 38, 38), "RED RIBBON"),
    "soldato": ((51, 65, 85), (148, 163, 184), "SOLDATO"),
    "cell": ((20, 83, 45), (74, 222, 128), "CELL"),
    "majin_bu": ((157, 23, 77), (244, 114, 182), "MAJIN BU"),
    "tao": ((136, 19, 55), (251, 113, 133), "TAO PAI PAI"),
    "pilaf": ((30, 64, 175), (96, 165, 250), "PILAF MECHA"),
    "piccolo": ((21, 128, 61), (74, 222, 128), "PICCOLO"),
    "baby": ((109, 40, 217), (196, 181, 253), "BABY VEGETA"),
    "omega": ((15, 23, 42), (56, 189, 248), "OMEGA SHENRON"),
    "beerus": ((88, 28, 135), (168, 85, 247), "BEERUS"),
    "black": ((131, 24, 67), (244, 63, 94), "GOKU BLACK"),
    "jiren": ((153, 27, 27), (248, 113, 113), "JIREN"),
    "broly": ((20, 83, 45), (163, 230, 53), "BROLY"),
    "default": ((30, 41, 59), (245, 158, 11), "NEMICO Z"),
}


def resolve_mob_key(name_or_key: str) -> str:
    s = (name_or_key or "").lower()
    if s in PALETTES:
        return s
    if "saibam" in s:
        return "saibaman"
    if "radish" in s or "raditz" in s:
        return "radish"
    if "nappa" in s:
        return "nappa"
    if "vegeta" in s:
        return "vegeta"
    if "dodoria" in s:
        return "dodoria"
    if "zarbon" in s:
        return "zarbon"
    if "ginew" in s or "ginyu" in s:
        return "ginew"
    if "freezer" in s or "frieza" in s:
        return "freezer"
    if "red ribbon" in s or "fiocco rosso" in s:
        return "red_ribbon"
    if "cell" in s:
        return "cell"
    if "bu" in s:
        return "majin_bu"
    if "tao" in s:
        return "tao"
    if "saiyan" in s:
        return "saiyan"
    if "soldat" in s or "guardi" in s:
        return "soldato"
    return "default"


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    chunk = tag + data
    return struct.pack("!I", len(data)) + chunk + struct.pack("!I", zlib.crc32(chunk) & 0xFFFFFFFF)


def _pure_python_png(c1, c2, width=320, height=180) -> bytes:
    """Genera un PNG valido senza dipendenze esterne (fallback se Pillow non è installato)."""
    cx, cy = width // 2, height // 2
    r_outer = 46
    r_inner = 38
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # filter type 0
        ty = y / max(1, height - 1)
        for x in range(width):
            tx = x / max(1, width - 1)
            t = 0.5 * (tx + ty)
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)

            # Sfera / Aura al centro
            dx = x - cx
            dy = y - cy
            d2 = dx * dx + dy * dy
            if d2 <= r_inner * r_inner:
                # Sfera arancione Dragon Ball
                r, g, b = 249, 115, 22
                # Stella al centro
                if abs(dx) <= 6 and abs(dy) <= 6 and (abs(dx) + abs(dy) <= 8):
                    r, g, b = 220, 38, 38
            elif d2 <= r_outer * r_outer:
                # Alone Ki bianco-oro
                r = min(255, r + 90)
                g = min(255, g + 90)
                b = min(255, b + 60)

            rows.extend((r, g, b, 255))

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def generate_mob_png_bytes(name_or_key: str, display_title: str = None) -> bytes:
    """Genera i byte PNG di una card Dragon Ball per il mob/boss."""
    key = resolve_mob_key(name_or_key)
    c1, c2, default_label = PALETTES.get(key, PALETTES["default"])
    title = (display_title or default_label).upper()[:24]

    try:
        from PIL import Image, ImageDraw, ImageFont

        w, h = 480, 260
        img = Image.new("RGB", (w, h), c1)
        draw = ImageDraw.Draw(img)

        # Sfondo sfumato verticale
        for y in range(h):
            t = y / (h - 1)
            col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            draw.line([(0, y), (w, y)], fill=col)

        # Cerchio aura + Sfera del Drago centrale
        cx, cy = w // 2, 105
        draw.ellipse((cx - 58, cy - 58, cx + 58, cy + 58), fill=(255, 255, 255, 40), outline=(254, 240, 138), width=4)
        draw.ellipse((cx - 42, cy - 42, cx + 42, cy + 42), fill=(249, 115, 22), outline=(253, 224, 71), width=3)
        draw.polygon([(cx, cy - 14), (cx + 12, cy + 8), (cx - 12, cy + 8)], fill=(220, 38, 38))
        draw.polygon([(cx, cy + 14), (cx + 12, cy - 8), (cx - 12, cy - 8)], fill=(220, 38, 38))

        # Fascia nome in basso
        draw.rectangle((28, 186, w - 28, 236), fill=(15, 23, 42))
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        except Exception:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), title, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((w - tw) // 2, 186 + (50 - th) // 2 - 2), title, fill=(255, 255, 255), font=font)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return _pure_python_png(c1, c2)
