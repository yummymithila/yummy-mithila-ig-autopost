"""High-craft, human-designed 4:5 (1080x1350) B2B LinkedIn distributor card generator for Yummy Mithila.
- Posts 1-4 use 4 locked hero layouts (arch_hero_top, forest_circle_left, frameless_top_split, sage_polaroid_tilt).
- Posts 5, 6, 7... automatically generate fresh, non-repeating designs by combining:
    * 5 distinct structural compositions (right_pebble, bottom_peek_hero, left_polaroid_tilt, right_circle_split, inverted_arch_bottom)
    * 6 brand-safe high-contrast palettes
    * 3 distinct contact bar treatments (floating_pills, split_full_bar, elevated_dock)
  giving 90+ distinct post visuals while keeping the locked concept:
    * Real uncropped Yummy Mithila jar (100% aspect-ratio locked — zero stretching or squishing!)
    * Rounded fonts (Fredoka One / Nunito / Quicksand / Baloo / Noto Sans Devanagari)
    * Explicit 'Roasted Makhana' / 'रोस्टेड मखाना' callout
    * Distributor pain-point H1 + low MOQ pitch + CTA to connect
    * Highlighted WhatsApp/Call (+91 77399 21122) & Email (ritik@yummymithila.com)
    * Zero Hindi tofu glyphs (Devanagari separator dots drawn with draw.ellipse)
"""
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1350

ROOT = os.path.dirname(os.path.dirname(__file__))
FONTS_DIR = os.path.join(ROOT, "assets", "fonts")
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")

WHATSAPP_DISPLAY = "+91 77399 21122"
EMAIL_DISPLAY = "ritik@yummymithila.com"

# Locked brand base colors (used by hero layouts 1-4)
CREAM = (249, 245, 236)
WHITE = (255, 253, 248)
SAGE = (232, 240, 230)
INK = (24, 24, 22)
RED = (186, 48, 22)
GREEN = (24, 58, 38)
MUSTARD = (244, 180, 38)
SUB_INK = (72, 74, 68)

# 4 LOCKED hero layouts (Posts 1-4)
LOCKED_LAYOUTS = ["arch_hero_top", "forest_circle_left", "frameless_top_split", "sage_polaroid_tilt"]
LAYOUT_ORDER = LOCKED_LAYOUTS  # backwards-compatible alias

# 5 ADDITIONAL compositions used automatically for Post 5, 6, 7...
DYNAMIC_COMPOSITIONS = [
    "right_pebble",
    "bottom_peek_hero",
    "left_polaroid_tilt",
    "right_circle_split",
    "inverted_arch_bottom",
]

# 6 curated high-contrast palettes for Post 5+
DYNAMIC_PALETTES = [
    {
        "id": "charcoal_gold",
        "bg": (28, 32, 29),
        "ink": (255, 252, 244),
        "accent": (244, 180, 38),
        "h2": (214, 238, 218),
        "sub": (198, 206, 198),
        "brand": (255, 252, 244),
        "kicker": (244, 180, 38),
        "wa_bg": (244, 180, 38),
        "wa_fg": (24, 24, 22),
        "em_bg": (186, 56, 30),
        "em_fg": (255, 252, 244),
        "em_lbl": (244, 180, 38),
        "ring": (244, 180, 38),
        "disc_bg": (255, 255, 255, 245),
    },
    {
        "id": "butter_teal",
        "bg": (252, 243, 219),
        "ink": (20, 44, 48),
        "accent": (186, 48, 22),
        "h2": (18, 86, 78),
        "sub": (76, 74, 62),
        "brand": (20, 44, 48),
        "kicker": (186, 48, 22),
        "wa_bg": (18, 86, 78),
        "wa_fg": (255, 253, 248),
        "em_bg": (186, 48, 22),
        "em_fg": (255, 253, 248),
        "em_lbl": (252, 226, 150),
        "ring": (18, 86, 78),
        "disc_bg": (255, 255, 255, 240),
    },
    {
        "id": "terracotta_cream",
        "bg": (144, 46, 26),
        "ink": (255, 250, 240),
        "accent": (248, 198, 66),
        "h2": (255, 234, 190),
        "sub": (244, 214, 198),
        "brand": (255, 250, 240),
        "kicker": (248, 198, 66),
        "wa_bg": (248, 198, 66),
        "wa_fg": (32, 24, 18),
        "em_bg": (24, 58, 38),
        "em_fg": (255, 252, 244),
        "em_lbl": (248, 198, 66),
        "ring": (248, 198, 66),
        "disc_bg": (255, 255, 255, 245),
    },
    {
        "id": "mint_forest",
        "bg": (225, 242, 233),
        "ink": (20, 48, 34),
        "accent": (176, 46, 24),
        "h2": (24, 72, 46),
        "sub": (62, 82, 70),
        "brand": (20, 48, 34),
        "kicker": (176, 46, 24),
        "wa_bg": (244, 180, 38),
        "wa_fg": (24, 24, 22),
        "em_bg": (20, 48, 34),
        "em_fg": (255, 253, 248),
        "em_lbl": (244, 180, 38),
        "ring": (244, 180, 38),
        "disc_bg": (255, 255, 255, 245),
    },
    {
        "id": "ivory_indigo",
        "bg": (248, 246, 252),
        "ink": (28, 32, 66),
        "accent": (196, 62, 22),
        "h2": (30, 82, 54),
        "sub": (76, 78, 96),
        "brand": (28, 32, 66),
        "kicker": (196, 62, 22),
        "wa_bg": (244, 180, 38),
        "wa_fg": (24, 24, 22),
        "em_bg": (28, 32, 66),
        "em_fg": (255, 253, 248),
        "em_lbl": (244, 180, 38),
        "ring": (196, 62, 22),
        "disc_bg": (255, 255, 255, 245),
    },
    {
        "id": "deep_teal_gold",
        "bg": (18, 58, 62),
        "ink": (255, 253, 246),
        "accent": (246, 186, 48),
        "h2": (212, 240, 234),
        "sub": (186, 214, 212),
        "brand": (255, 253, 246),
        "kicker": (246, 186, 48),
        "wa_bg": (246, 186, 48),
        "wa_fg": (20, 28, 28),
        "em_bg": (176, 52, 28),
        "em_fg": (255, 252, 244),
        "em_lbl": (246, 186, 48),
        "ring": (246, 186, 48),
        "disc_bg": (255, 255, 255, 245),
    },
]

CONTACT_STYLES = ["floating_pills", "split_full_bar", "elevated_dock"]


def pick_dynamic_design(recent_signatures: list[str], seed: int | None = None) -> dict:
    """Pick a fresh non-repeating dynamic design combo (composition + palette + contact style)."""
    rng = random.Random(seed) if seed is not None else random
    last_comp = ""
    last_pal = ""
    if recent_signatures:
        parts = recent_signatures[-1].split("|")
        if len(parts) >= 2:
            last_comp, last_pal = parts[0], parts[1]

    candidates = []
    for comp in DYNAMIC_COMPOSITIONS:
        for pal in DYNAMIC_PALETTES:
            for cstyle in CONTACT_STYLES:
                sig = f"{comp}|{pal['id']}|{cstyle}"
                if sig not in recent_signatures:
                    candidates.append((comp, pal, cstyle, sig))

    # Strongly avoid repeating the previous composition or palette back-to-back
    fresh = [c for c in candidates if c[0] != last_comp and c[1]["id"] != last_pal]
    pool = fresh or candidates or [
        (DYNAMIC_COMPOSITIONS[0], DYNAMIC_PALETTES[0], CONTACT_STYLES[0], "right_pebble|charcoal_gold|floating_pills")
    ]
    comp, pal, cstyle, sig = rng.choice(pool)
    return {
        "composition": comp,
        "palette": pal,
        "contact_style": cstyle,
        "signature": sig,
    }


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONTS_DIR, filename)
    if os.path.exists(path):
        try:
            return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
        except Exception:
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fonts(is_hi: bool) -> dict:
    base = {
        "brand": _load_font("Quicksand-Bold.ttf", 28),
        "phone": _load_font("Nunito-Bold.ttf", 31),
        "phone_lg": _load_font("Nunito-Bold.ttf", 36),
        "email": _load_font("Quicksand-Bold.ttf", 23),
        "email_lg": _load_font("Quicksand-Bold.ttf", 25),
        "h2_en": _load_font("Nunito-Bold.ttf", 34),
    }
    if is_hi:
        base.update({
            "kicker": _load_font("NotoSansDevanagari-Bold.ttf", 19),
            "h1": _load_font("NotoSansDevanagari-Bold.ttf", 76),
            "h1_wide": _load_font("NotoSansDevanagari-Bold.ttf", 72),
            "h2": _load_font("NotoSansDevanagari-Bold.ttf", 34),
            "h2_hi": _load_font("NotoSansDevanagari-Bold.ttf", 34),
            "h3": _load_font("NotoSansDevanagari-Bold.ttf", 26),
            "note": _load_font("NotoSansDevanagari-Bold.ttf", 21),
            "lbl": _load_font("NotoSansDevanagari-Bold.ttf", 17),
        })
    else:
        base.update({
            "kicker": _load_font("Nunito-Bold.ttf", 19),
            "h1": _load_font("FredokaOne-Regular.ttf", 80),
            "h1_wide": _load_font("FredokaOne-Regular.ttf", 82),
            "h2": _load_font("Nunito-Bold.ttf", 36),
            "h3": _load_font("Quicksand-Bold.ttf", 27),
            "note": _load_font("Quicksand-Bold.ttf", 22),
            "lbl": _load_font("Nunito-Bold.ttf", 17),
        })
    return base


def _fit_full_jar(jar_path: str, frame_w: int, frame_h: int, pad_y_top: float = 0.08, pad_y_bot: float = 0.96) -> Image.Image:
    """Keep the entire jar (lid to base) proportionally framed with zero stretching or squishing."""
    jar = ImageOps.exif_transpose(Image.open(jar_path)).convert("RGB")
    jw, jh = jar.size
    crop_y0 = int(jh * pad_y_top)
    crop_y1 = int(jh * pad_y_bot)
    target_h = max(1, crop_y1 - crop_y0)
    frame_ratio = frame_w / float(frame_h)
    ideal_crop_w = int(round(target_h * frame_ratio))

    if ideal_crop_w <= jw:
        jar_cx = int(jw * 0.44)
        crop_x0 = max(0, min(jw - ideal_crop_w, jar_cx - ideal_crop_w // 2))
        return jar.crop((crop_x0, crop_y0, crop_x0 + ideal_crop_w, crop_y1)).resize((frame_w, frame_h), Image.LANCZOS)

    # Container is wider than the photo — feather proportional jar over blurred fill of same photo.
    bg = ImageOps.fit(jar, (frame_w, frame_h), method=Image.LANCZOS, centering=(0.45, 0.50))
    bg = bg.filter(ImageFilter.GaussianBlur(26)).convert("RGBA")
    jar_slice = jar.crop((0, crop_y0, jw, crop_y1))
    jar_scaled = ImageOps.contain(jar_slice, (frame_w, frame_h), method=Image.LANCZOS)
    mask = Image.new("L", jar_scaled.size, 255)
    md = ImageDraw.Draw(mask)
    edge = max(24, int(jar_scaled.width * 0.14))
    for i in range(edge):
        t = i / float(edge)
        a = int(255 * (t * t * (3.0 - 2.0 * t)))
        md.line([(i, 0), (i, jar_scaled.height)], fill=a)
        md.line([(jar_scaled.width - 1 - i, 0), (jar_scaled.width - 1 - i, jar_scaled.height)], fill=a)
    px = (frame_w - jar_scaled.width) // 2
    py = (frame_h - jar_scaled.height) // 2
    bg.paste(jar_scaled, (px, py), mask)
    return bg.convert("RGB")


def _fit_wide_jar(jar_path: str, frame_w: int, frame_h: int) -> Image.Image:
    """Keep the entire jar vertically while expanding gracefully across a full-bleed banner."""
    jar = ImageOps.exif_transpose(Image.open(jar_path)).convert("RGB")
    bg = ImageOps.fit(jar, (frame_w, frame_h), method=Image.LANCZOS, centering=(0.45, 0.50))
    bg = bg.filter(ImageFilter.GaussianBlur(28))
    jar_crop = jar.crop((int(jar.width * 0.08), int(jar.height * 0.08), int(jar.width * 0.80), int(jar.height * 0.96)))
    jar_scaled = ImageOps.contain(jar_crop, (frame_w, frame_h - 18), method=Image.LANCZOS)
    canvas = bg.convert("RGBA")
    mask = Image.new("L", jar_scaled.size, 255)
    md = ImageDraw.Draw(mask)
    edge = max(72, int(jar_scaled.width * 0.25))
    for i in range(edge):
        t = i / float(edge)
        a = int(255 * (t * t * (3.0 - 2.0 * t)))
        md.line([(i, 0), (i, jar_scaled.height)], fill=a)
        md.line([(jar_scaled.width - 1 - i, 0), (jar_scaled.width - 1 - i, jar_scaled.height)], fill=a)
    px = (frame_w - jar_scaled.width) // 2
    py = (frame_h - jar_scaled.height) // 2
    canvas.paste(jar_scaled, (px, py), mask)
    return canvas.convert("RGB")


def _draw_logo_header(
    img: Image.Image,
    kicker: str,
    is_hi: bool,
    f: dict,
    brand_col: tuple[int, int, int],
    kicker_col: tuple[int, int, int],
    disc_bg: tuple[int, int, int, int] | None = None,
) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(img)
    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        lsm = ImageOps.contain(logo, (62, 62), Image.LANCZOS)
        if disc_bg:
            draw.ellipse([48, 36, 128, 116], fill=disc_bg)
            img.alpha_composite(lsm, (48 + (80 - lsm.width) // 2, 36 + (80 - lsm.height) // 2))
            draw = ImageDraw.Draw(img)
            tx = 144
        else:
            img.alpha_composite(lsm, (56, 44))
            draw = ImageDraw.Draw(img)
            tx = 132
    else:
        tx = 56
    draw.text((tx, 58), "Yummy Mithila", font=f["brand"], fill=brand_col)
    kb = draw.textbbox((0, 0), kicker, font=f["kicker"])
    draw.text((W - 56 - kb[2], 62 if is_hi else 64), kicker, font=f["kicker"], fill=kicker_col)
    return draw


def _draw_centered_text(draw: ImageDraw.ImageDraw, cy: int, text: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int]) -> None:
    tw = draw.textbbox((0, 0), text, font=font)[2]
    draw.text(((W - tw) // 2, cy), text, font=font, fill=fill)


def _draw_hi_dot_centered(
    draw: ImageDraw.ImageDraw,
    cy: int,
    left_txt: str,
    right_txt: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    dot_fill: tuple[int, int, int] | None = None,
) -> None:
    w1 = draw.textbbox((0, 0), left_txt, font=font)[2]
    w2 = draw.textbbox((0, 0), right_txt, font=font)[2]
    gap = 30
    sx = (W - (w1 + gap + w2)) // 2
    draw.text((sx, cy), left_txt, font=font, fill=fill)
    dc = dot_fill if dot_fill is not None else fill
    draw.ellipse([sx + w1 + 12, cy + 12, sx + w1 + 18, cy + 18], fill=dc)
    draw.text((sx + w1 + gap, cy), right_txt, font=font, fill=fill)


def _draw_mixed_hi_en_centered(
    draw: ImageDraw.ImageDraw,
    cy: int,
    parts: list[tuple[str, bool]],
    f_hi: ImageFont.FreeTypeFont,
    f_en: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    widths = [draw.textbbox((0, 0), t, font=f_en if en else f_hi)[2] for t, en in parts]
    cur_x = (W - sum(widths)) // 2
    for (t, en), tw in zip(parts, widths):
        draw.text((cur_x, cy + (2 if en else 0)), t, font=f_en if en else f_hi, fill=fill)
        cur_x += tw


def _draw_mixed_hi_en_left(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    parts: list[tuple[str, bool]],
    f_hi: ImageFont.FreeTypeFont,
    f_en: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    cur_x = x
    for t, en in parts:
        fnt = f_en if en else f_hi
        draw.text((cur_x, y + (2 if en else 0)), t, font=fnt, fill=fill)
        cur_x += draw.textbbox((0, 0), t, font=fnt)[2]


def _arch_mask(w: int, h: int, inverted: bool = False) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    r = w // 2
    if not inverted:
        md.ellipse([0, 0, w - 1, w - 1], fill=255)
        md.rectangle([0, r, w - 1, h - 1], fill=255)
    else:
        md.rectangle([0, 0, w - 1, h - r], fill=255)
        md.ellipse([0, h - w, w - 1, h - 1], fill=255)
    return mask


def _draw_contact_bar(draw: ImageDraw.ImageDraw, style: str, pal: dict, is_hi: bool, f: dict) -> None:
    lbl_wa = "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL"
    lbl_em = "ईमेल" if is_hi else "EMAIL"

    if style == "split_full_bar":
        fy0 = 1144
        draw.rectangle([0, fy0, 520, H], fill=pal["wa_bg"])
        draw.rectangle([520, fy0, W, H], fill=pal["em_bg"])
        draw.text((64, fy0 + 50), lbl_wa, font=f["lbl"], fill=pal["wa_fg"])
        draw.text((64, fy0 + 82), WHATSAPP_DISPLAY, font=f["phone_lg"], fill=pal["wa_fg"])
        draw.text((572, fy0 + 52), lbl_em, font=f["lbl"], fill=pal["em_lbl"])
        draw.text((572, fy0 + 88), EMAIL_DISPLAY, font=f["email_lg"], fill=pal["em_fg"])
    elif style == "elevated_dock":
        dy = 1138
        draw.rounded_rectangle([54, dy, W - 54, dy + 132], radius=32, fill=pal["em_bg"])
        draw.rounded_rectangle([68, dy + 14, 528, dy + 118], radius=24, fill=pal["wa_bg"])
        draw.text((104, dy + 28), lbl_wa, font=f["lbl"], fill=pal["wa_fg"])
        draw.text((104, dy + 56), WHATSAPP_DISPLAY, font=f["phone"], fill=pal["wa_fg"])
        draw.text((566, dy + 28), lbl_em, font=f["lbl"], fill=pal["em_lbl"])
        draw.text((566, dy + 60), EMAIL_DISPLAY, font=f["email"], fill=pal["em_fg"])
    else:  # floating_pills
        py = 1148
        draw.rounded_rectangle([54, py, 514, py + 116], radius=58, fill=pal["wa_bg"])
        draw.rounded_rectangle([544, py, 1026, py + 116], radius=58, fill=pal["em_bg"])
        draw.text((104, py + 22), lbl_wa, font=f["lbl"], fill=pal["wa_fg"])
        draw.text((104, py + 50), WHATSAPP_DISPLAY, font=f["phone"], fill=pal["wa_fg"])
        draw.text((594, py + 22), lbl_em, font=f["lbl"], fill=pal["em_lbl"])
        draw.text((594, py + 55), EMAIL_DISPLAY, font=f["email"], fill=pal["em_fg"])


def _render_dynamic_layout(card_data: dict, jar_image_path: str, is_hi: bool, f: dict, spec: dict) -> Image.Image:
    comp = spec["composition"]
    pal = spec["palette"]
    cstyle = spec["contact_style"]
    kicker = card_data.get("kicker", "मखाना डिस्ट्रीब्यूटर्स" if is_hi else "MAKHANA DISTRIBUTORS")
    h1_lines = list(card_data.get("h1_lines", []))[:3]
    h1_joined = " ".join(t for t, _ in h1_lines)

    img = Image.new("RGBA", (W, H), pal["bg"] + (255,))
    draw = _draw_logo_header(img, kicker, is_hi, f, pal["brand"], pal["kicker"], disc_bg=pal["disc_bg"])

    # 1. RIGHT PEBBLE (tall capsule/stadium cutout on RIGHT, copy on LEFT)
    if comp == "right_pebble":
        pw, ph = 420, 620
        px, py = 602, 232
        jar_fit = _fit_full_jar(jar_image_path, pw, ph, pad_y_top=0.06, pad_y_bot=0.96)
        pmask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(pmask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=pw // 2, fill=255)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (pw, ph), pal["ring"] + (255,)), (px - 16, py + 16), pmask)
        img = Image.alpha_composite(img, sh)
        img.paste(jar_fit, (px, py), pmask)
        draw = ImageDraw.Draw(img)

        tx, ty = 64, 270
        for txt, is_acc in h1_lines:
            draw.text((tx, ty), txt, font=f["h1"], fill=pal["accent"] if is_acc else pal["ink"])
            ty += 90
        ty += 22
        draw.rounded_rectangle([tx, ty, tx + 82, ty + 9], radius=5, fill=pal["accent"])
        ty += 34
        if is_hi:
            _draw_mixed_hi_en_left(draw, tx, ty, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True)], f["h2_hi"], f["h2_en"], pal["h2"])
        else:
            draw.text((tx, ty), "Roasted Makhana", font=f["h2"], fill=pal["h2"])
            ty += 48
            draw.text((tx, ty), "Low MOQ  ·  Repeat Demand", font=f["note"], fill=pal["sub"])
        if is_hi:
            ty += 52
            draw.text((tx, ty), "ज़्यादा मार्जिन, तेज़ रोटेशन", font=f["note"], fill=pal["sub"])
            ty += 40
            draw.text((tx, ty), "डिस्ट्रीब्यूटर बनने के लिए जुड़ें", font=f["h3"], fill=pal["accent"])
        else:
            ty += 50
            draw.text((tx, ty), "Connect to Distribute", font=f["h3"], fill=pal["accent"])

        _draw_contact_bar(draw, cstyle, pal, is_hi, f)

    # 2. BOTTOM PEEK HERO (bold top headline + full-bleed jar emerging from bottom!)
    elif comp == "bottom_peek_hero":
        # Headline top block
        if len(h1_joined) <= 20:
            _draw_centered_text(draw, 152, h1_joined, f["h1_wide"], pal["ink"])
            sub_y = 256
        else:
            _draw_centered_text(draw, 148, " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], pal["ink"])
            if len(h1_lines) > 2:
                _draw_centered_text(draw, 232, h1_lines[2][0], f["h1_wide"], pal["accent"])
                sub_y = 332
            else:
                sub_y = 256

        if is_hi:
            _draw_mixed_hi_en_centered(draw, sub_y, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True), ("  ", False), ("•", True), ("  जुड़ें", False)], f["h2_hi"], f["h2_en"], pal["h2"])
        else:
            _draw_centered_text(draw, sub_y, "Roasted Makhana  ·  Low MOQ  ·  Pan-India", f["h2"], pal["h2"])

        # Top contact pills directly under headline (total reading flip!)
        py_top = sub_y + 72
        draw.rounded_rectangle([54, py_top, 514, py_top + 106], radius=53, fill=pal["wa_bg"])
        draw.rounded_rectangle([544, py_top, 1026, py_top + 106], radius=53, fill=pal["em_bg"])
        draw.text((100, py_top + 18), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=pal["wa_fg"])
        draw.text((100, py_top + 46), WHATSAPP_DISPLAY, font=f["phone"], fill=pal["wa_fg"])
        draw.text((590, py_top + 18), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=pal["em_lbl"])
        draw.text((590, py_top + 50), EMAIL_DISPLAY, font=f["email"], fill=pal["em_fg"])

        # Full-bleed bottom jar banner fading smoothly upward into canvas color!
        bh = 700
        by = H - bh
        banner = _fit_wide_jar(jar_image_path, W, bh)
        img.paste(banner, (0, by))
        fade = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for i in range(140):
            alpha = int(255 * (1.0 - (i / 139.0)) ** 1.35)
            fd.line([(0, i), (W, i)], fill=pal["bg"] + (alpha,))
        img.alpha_composite(fade, (0, by))

    # 3. LEFT POLAROID TILT (left tilted snapshot, right editorial text + stacked pills)
    elif comp == "left_polaroid_tilt":
        if len(h1_joined) <= 20:
            _draw_centered_text(draw, 148, h1_joined, f["h1_wide"], pal["ink"])
            sub_y = 250
        else:
            _draw_centered_text(draw, 142, " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], pal["ink"])
            if len(h1_lines) > 2:
                _draw_centered_text(draw, 226, h1_lines[2][0], f["h1_wide"], pal["accent"])
                sub_y = 326
            else:
                sub_y = 248

        if is_hi:
            _draw_mixed_hi_en_centered(draw, sub_y, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True), ("  ", False), ("•", True), ("  रिपीट डिमांड", False)], f["h2_hi"], f["h2_en"], pal["h2"])
        else:
            _draw_centered_text(draw, sub_y, "Roasted Makhana  ·  Low MOQ  ·  Repeat Demand", f["h2"], pal["h2"])

        pw, ph = 420, 560
        pol = Image.new("RGBA", (pw + 48, ph + 112), (255, 255, 255, 255))
        jar_fit = _fit_full_jar(jar_image_path, pw, ph, pad_y_top=0.06, pad_y_bot=0.96)
        pol.paste(jar_fit, (24, 24))
        pd = ImageDraw.Draw(pol)
        if is_hi:
            p1, p2 = "छोटे बैच", "दरभंगा"
            w1 = pd.textbbox((0, 0), p1, font=f["note"])[2]
            w2 = pd.textbbox((0, 0), p2, font=f["note"])[2]
            gap = 28
            sx = (pol.width - (w1 + gap + w2)) // 2
            pd.text((sx, ph + 46), p1, font=f["note"], fill=SUB_INK)
            pd.ellipse([sx + w1 + 11, ph + 59, sx + w1 + 17, ph + 65], fill=RED)
            pd.text((sx + w1 + gap, ph + 46), p2, font=f["note"], fill=SUB_INK)
        else:
            cap = "Small-Batch  •  Darbhanga"
            cw = pd.textbbox((0, 0), cap, font=f["note"])[2]
            pd.text(((pol.width - cw) // 2, ph + 46), cap, font=f["note"], fill=SUB_INK)

        pol_rot = pol.rotate(-4.5, expand=True, resample=Image.BICUBIC)
        sh_alpha = pol_rot.split()[3].filter(ImageFilter.GaussianBlur(18))
        sh_img = Image.new("RGBA", pol_rot.size, (16, 22, 18, 0))
        sh_img.putalpha(sh_alpha.point(lambda a: int(a * 0.28)))
        img.alpha_composite(sh_img, (44, 444))
        img.alpha_composite(pol_rot, (36, 424))
        draw = ImageDraw.Draw(img)

        rx, ry = 590, 492
        draw.rounded_rectangle([rx, ry, rx + 82, ry + 10], radius=5, fill=pal["accent"])
        ry += 38
        draw.text((rx, ry), "रोस्टेड मखाना" if is_hi else "Roasted Makhana", font=f["h3"], fill=pal["ink"])
        ry += 46
        draw.text((rx, ry), "ज़ीरो प्रिजर्वेटिव्स" if is_hi else "Zero Preservatives", font=f["note"], fill=pal["sub"])
        ry += 40
        draw.text((rx, ry), "डिस्ट्रीब्यूटर बनने हेतु जुड़ें" if is_hi else "Connect to Distribute", font=f["note"], fill=pal["accent"])

        ry = 740
        draw.rounded_rectangle([rx, ry, W - 56, ry + 132], radius=24, fill=pal["wa_bg"])
        draw.text((rx + 30, ry + 26), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=pal["wa_fg"])
        draw.text((rx + 30, ry + 56), WHATSAPP_DISPLAY, font=f["phone"], fill=pal["wa_fg"])
        ry += 156
        draw.rounded_rectangle([rx, ry, W - 56, ry + 122], radius=24, fill=pal["em_bg"])
        draw.text((rx + 30, ry + 24), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=pal["em_lbl"])
        draw.text((rx + 30, ry + 58), EMAIL_DISPLAY, font=f["email"], fill=pal["em_fg"])

        if is_hi:
            _draw_hi_dot_centered(draw, 1244, "सीधे मिथिला से", "पूरे भारत में बल्क सप्लाई", f["note"], pal["h2"], pal["accent"])
        else:
            _draw_centered_text(draw, 1244, "Direct from Mithila  ·  Pan-India Bulk Supply", f["note"], pal["h2"])

    # 4. RIGHT CIRCLE SPLIT (circular jar on RIGHT + left bold copy + bottom bar)
    elif comp == "right_circle_split":
        dia = 490
        cx, cy = 544, 300
        jar_fit = _fit_full_jar(jar_image_path, dia, dia, pad_y_top=0.05, pad_y_bot=0.97)
        cmask = Image.new("L", (dia, dia), 0)
        ImageDraw.Draw(cmask).ellipse([0, 0, dia - 1, dia - 1], fill=255)
        draw.ellipse([cx - 12, cy - 12, cx + dia + 12, cy + dia + 12], outline=pal["ring"], width=8)
        img.paste(jar_fit, (cx, cy), cmask)
        draw = ImageDraw.Draw(img)

        tx, ty = 60, 296
        for txt, is_acc in h1_lines:
            draw.text((tx, ty), txt, font=f["h1"], fill=pal["accent"] if is_acc else pal["ink"])
            ty += 92
        ty += 24
        draw.rounded_rectangle([tx, ty, tx + 78, ty + 9], radius=5, fill=pal["accent"])
        ty += 34
        if is_hi:
            _draw_mixed_hi_en_left(draw, tx, ty, [("कम ", False), ("MOQ.", True)], f["h2_hi"], f["h2_en"], pal["h2"])
            ty += 52
            draw.text((tx, ty), "रोस्टेड मखाना", font=f["h3"], fill=pal["ink"])
            ty += 42
            draw.text((tx, ty), "डिस्ट्रीब्यूटर बनें", font=f["note"], fill=pal["accent"])
        else:
            draw.text((tx, ty), "Low MOQ.", font=f["h2"], fill=pal["h2"])
            ty += 52
            draw.text((tx, ty), "Roasted Makhana", font=f["h3"], fill=pal["ink"])
            ty += 42
            draw.text((tx, ty), "Connect to Distribute", font=f["note"], fill=pal["accent"])

        if is_hi:
            _draw_hi_dot_centered(draw, 1020, "सीधे मिथिला से", "पूरे भारत में बल्क सप्लाई", f["note"], pal["sub"], pal["accent"])
        else:
            _draw_centered_text(draw, 1020, "Direct from Mithila  ·  Pan-India Bulk Supply", f["note"], pal["sub"])

        _draw_contact_bar(draw, cstyle, pal, is_hi, f)

    # 5. INVERTED ARCH BOTTOM (headline on top, upside-down dome arch jar centered!)
    else:
        hy = 152
        if len(h1_joined) <= 20:
            _draw_centered_text(draw, hy, h1_joined, f["h1_wide"], pal["ink"])
            sub_y = hy + 102
        else:
            _draw_centered_text(draw, hy, " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], pal["ink"])
            if len(h1_lines) > 2:
                _draw_centered_text(draw, hy + 84, h1_lines[2][0], f["h1_wide"], pal["accent"])
                sub_y = hy + 184
            else:
                sub_y = hy + 102

        if is_hi:
            _draw_mixed_hi_en_centered(draw, sub_y, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True)], f["h2_hi"], f["h2_en"], pal["h2"])
        else:
            _draw_centered_text(draw, sub_y, "Roasted Makhana  ·  Low MOQ", f["h2"], pal["h2"])

        aw, ah = 490, 560
        ax, ay = (W - aw) // 2, sub_y + 72
        jar_fit = _fit_full_jar(jar_image_path, aw, ah, pad_y_top=0.05, pad_y_bot=0.97)
        mask = _arch_mask(aw, ah, inverted=True)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (aw, ah), pal["ring"] + (255,)), (ax + 16, ay + 14), mask)
        img = Image.alpha_composite(img, sh)
        img.paste(jar_fit, (ax, ay), mask)
        draw = ImageDraw.Draw(img)

        _draw_contact_bar(draw, cstyle, pal, is_hi, f)

    return img


def render_linkedin_card(
    card_data: dict,
    jar_image_path: str,
    out_path: str,
    lang: str = "en",
    layout: str = "arch_hero_top",
    design_spec: dict | None = None,
) -> str:
    """Render a 4:5 card. Uses locked hero layouts 1-4 or auto-generated dynamic design specs for Day 5+."""
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    is_hi = lang == "hi"
    f = _fonts(is_hi)

    if design_spec is not None or layout == "dynamic" or layout in DYNAMIC_COMPOSITIONS:
        spec = design_spec or pick_dynamic_design([])
        if layout in DYNAMIC_COMPOSITIONS:
            spec = dict(spec)
            spec["composition"] = layout
        img = _render_dynamic_layout(card_data, jar_image_path, is_hi, f, spec)
        img.convert("RGB").save(out_path, "PNG", quality=96)
        return out_path

    kicker = card_data.get("kicker", "मखाना डिस्ट्रीब्यूटर्स" if is_hi else "MAKHANA DISTRIBUTORS")
    h1_lines = list(card_data.get("h1_lines", []))[:3]
    h1_joined = " ".join(t for t, _ in h1_lines)

    # ------------------------------------------------------------------
    # LOCKED LAYOUT 1: ARCH HERO TOP
    # ------------------------------------------------------------------
    if layout == "arch_hero_top":
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, INK, RED)

        aw, ah = 520, 620
        ax, ay = (W - aw) // 2, 160
        jar_fit = _fit_full_jar(jar_image_path, aw, ah, pad_y_top=0.05, pad_y_bot=0.97)
        mask = _arch_mask(aw, ah)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (aw, ah), MUSTARD + (255,)), (ax + 16, ay + 14), mask)
        img = Image.alpha_composite(img, sh)
        img.paste(jar_fit, (ax, ay), mask)
        draw = ImageDraw.Draw(img)

        hy = 828
        if is_hi:
            _draw_centered_text(draw, hy, " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], INK)
            if len(h1_lines) > 2:
                _draw_centered_text(draw, hy + 86, h1_lines[2][0], f["h1_wide"], RED)
                hy += 186
            else:
                hy += 108
            _draw_mixed_hi_en_centered(
                draw, hy, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True)],
                f["h2_hi"], f["h2_en"], GREEN,
            )
        else:
            _draw_centered_text(draw, hy, " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], INK)
            _draw_centered_text(draw, hy + 84, h1_lines[2][0] if len(h1_lines) > 2 else "", f["h1_wide"], RED)
            hy += 186
            _draw_centered_text(draw, hy, "Roasted Makhana  ·  Low MOQ", f["h2"], GREEN)

        if is_hi:
            _draw_hi_dot_centered(draw, hy + 58, "ज़ीरो प्रिजर्वेटिव्स", "पूरे भारत में बल्क सप्लाई", f["note"], SUB_INK, RED)
        else:
            _draw_centered_text(draw, hy + 58, "Zero Preservatives  ·  Pan-India Bulk Supply", f["note"], SUB_INK)

        py = 1148
        draw.rounded_rectangle([54, py, 514, py + 116], radius=58, fill=MUSTARD)
        draw.rounded_rectangle([544, py, 1026, py + 116], radius=58, fill=GREEN)
        draw.text((104, py + 22), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((104, py + 50), WHATSAPP_DISPLAY, font=f["phone"], fill=INK)
        draw.text((594, py + 22), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((594, py + 55), EMAIL_DISPLAY, font=f["email"], fill=WHITE)

    # ------------------------------------------------------------------
    # LOCKED LAYOUT 2: FOREST CIRCLE LEFT
    # ------------------------------------------------------------------
    elif layout == "forest_circle_left":
        img = Image.new("RGBA", (W, H), GREEN + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, WHITE, MUSTARD, disc_bg=(255, 255, 255, 245))

        dia = 500
        cx, cy = 44, 290
        jar_fit = _fit_full_jar(jar_image_path, dia, dia, pad_y_top=0.05, pad_y_bot=0.97)
        cmask = Image.new("L", (dia, dia), 0)
        ImageDraw.Draw(cmask).ellipse([0, 0, dia - 1, dia - 1], fill=255)
        draw.ellipse([cx - 12, cy - 12, cx + dia + 12, cy + dia + 12], outline=MUSTARD, width=8)
        img.paste(jar_fit, (cx, cy), cmask)
        draw = ImageDraw.Draw(img)

        tx, ty = 580, 296
        for txt, is_acc in h1_lines:
            draw.text((tx, ty), txt, font=f["h1"], fill=MUSTARD if is_acc else WHITE)
            ty += 92
        ty += 24
        draw.rounded_rectangle([tx, ty, tx + 78, ty + 9], radius=5, fill=MUSTARD)
        ty += 34

        if is_hi:
            _draw_mixed_hi_en_left(draw, tx, ty, [("कम ", False), ("MOQ.", True)], f["h2_hi"], f["h2_en"], (220, 242, 224))
            ty += 52
            draw.text((tx, ty), "रोस्टेड मखाना", font=f["h3"], fill=WHITE)
            ty += 42
            draw.text((tx, ty), "ज़ीरो प्रिजर्वेटिव्स", font=f["note"], fill=(196, 214, 200))
        else:
            draw.text((tx, ty), "Low MOQ.", font=f["h2"], fill=(220, 242, 224))
            ty += 52
            draw.text((tx, ty), "Roasted Makhana", font=f["h3"], fill=WHITE)
            ty += 42
            draw.text((tx, ty), "Zero Preservatives", font=f["note"], fill=(196, 214, 200))

        if is_hi:
            _draw_hi_dot_centered(draw, 1020, "सीधे मिथिला से", "पूरे भारत में बल्क सप्लाई", f["note"], (214, 228, 216), MUSTARD)
        else:
            _draw_centered_text(draw, 1020, "Direct from Mithila  ·  Pan-India Bulk Supply", f["note"], (214, 228, 216))

        fy0 = 1138
        draw.rectangle([0, fy0, 520, H], fill=MUSTARD)
        draw.rectangle([520, fy0, W, H], fill=(164, 48, 26))
        draw.text((64, fy0 + 50), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((64, fy0 + 82), WHATSAPP_DISPLAY, font=f["phone_lg"], fill=INK)
        draw.text((572, fy0 + 52), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((572, fy0 + 88), EMAIL_DISPLAY, font=f["email_lg"], fill=WHITE)

    # ------------------------------------------------------------------
    # LOCKED LAYOUT 3: FRAMELESS TOP SPLIT
    # ------------------------------------------------------------------
    elif layout == "frameless_top_split":
        img = Image.new("RGBA", (W, H), WHITE + (255,))
        banner_h = 690
        banner = _fit_wide_jar(jar_image_path, W, banner_h)
        img.paste(banner, (0, 0))

        fade = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for i in range(130):
            alpha = int(255 * (i / 129.0) ** 1.35)
            fd.line([(0, i), (W, i)], fill=WHITE + (alpha,))
        img.alpha_composite(fade, (0, banner_h - 130))

        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([40, 36, 336, 108], radius=36, fill=(255, 255, 255, 232))
        if os.path.exists(LOGO_PATH):
            logo = Image.open(LOGO_PATH).convert("RGBA")
            bbox = logo.getbbox()
            if bbox:
                logo = logo.crop(bbox)
            lsm = ImageOps.contain(logo, (54, 54), Image.LANCZOS)
            img.alpha_composite(lsm, (56, 45))
        draw.text((122, 56), "Yummy Mithila", font=f["brand"], fill=INK)

        kb = draw.textbbox((0, 0), kicker, font=f["kicker"])
        draw.rounded_rectangle([W - 40 - (kb[2] + 44), 44, W - 40, 100], radius=28, fill=RED)
        draw.text((W - 40 - (kb[2] + 22), 59 if is_hi else 61), kicker, font=f["kicker"], fill=WHITE)

        ty = 720
        for txt, is_acc in h1_lines:
            draw.text((64, ty), txt, font=f["h1"], fill=RED if is_acc else INK)
            ty += 88
        ty += 16
        if is_hi:
            _draw_mixed_hi_en_left(
                draw, 64, ty, [("रोस्टेड मखाना  ", False), ("·", True), ("  कम ", False), ("MOQ", True)],
                f["h2_hi"], f["h2_en"], GREEN,
            )
        else:
            draw.text((64, ty), "Roasted Makhana  ·  Low MOQ", font=f["h2"], fill=GREEN)

        draw.rounded_rectangle([64, 1110, 560, 1270], radius=26, fill=MUSTARD)
        draw.text((100, 1144), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((100, 1178), WHATSAPP_DISPLAY, font=f["phone_lg"], fill=INK)

        draw.rounded_rectangle([584, 1110, W - 64, 1270], radius=26, fill=GREEN)
        draw.text((620, 1146), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((620, 1184), EMAIL_DISPLAY, font=f["email"], fill=WHITE)

    # ------------------------------------------------------------------
    # LOCKED LAYOUT 4: SAGE POLAROID TILT
    # ------------------------------------------------------------------
    else:
        img = Image.new("RGBA", (W, H), SAGE + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, GREEN, RED, disc_bg=(255, 255, 255, 240))

        _draw_centered_text(draw, 146, h1_joined if len(h1_joined) <= 20 else " ".join(t for t, _ in h1_lines[:2]), f["h1_wide"], GREEN)
        if len(h1_joined) > 20 and len(h1_lines) > 2:
            _draw_centered_text(draw, 232, h1_lines[2][0], f["h1_wide"], RED)
            sub_y = 334
        else:
            sub_y = 248

        if is_hi:
            _draw_mixed_hi_en_centered(
                draw, sub_y, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True), ("  ", False), ("•", True), ("  रिपीट डिमांड", False)],
                f["h2_hi"], f["h2_en"], INK,
            )
        else:
            _draw_centered_text(draw, sub_y, "Roasted Makhana  ·  Low MOQ  ·  Repeat Demand", f["h2"], INK)

        pw, ph = 420, 560
        pol = Image.new("RGBA", (pw + 48, ph + 112), (255, 255, 255, 255))
        jar_fit = _fit_full_jar(jar_image_path, pw, ph, pad_y_top=0.06, pad_y_bot=0.96)
        pol.paste(jar_fit, (24, 24))
        pd = ImageDraw.Draw(pol)
        if is_hi:
            p1, p2 = "छोटे बैच", "दरभंगा"
            w1 = pd.textbbox((0, 0), p1, font=f["note"])[2]
            w2 = pd.textbbox((0, 0), p2, font=f["note"])[2]
            gap = 28
            sx = (pol.width - (w1 + gap + w2)) // 2
            pd.text((sx, ph + 46), p1, font=f["note"], fill=SUB_INK)
            pd.ellipse([sx + w1 + 11, ph + 59, sx + w1 + 17, ph + 65], fill=RED)
            pd.text((sx + w1 + gap, ph + 46), p2, font=f["note"], fill=SUB_INK)
        else:
            cap = "Small-Batch  •  Darbhanga"
            cw = pd.textbbox((0, 0), cap, font=f["note"])[2]
            pd.text(((pol.width - cw) // 2, ph + 46), cap, font=f["note"], fill=SUB_INK)

        pol_rot = pol.rotate(4.5, expand=True, resample=Image.BICUBIC)
        sh_alpha = pol_rot.split()[3].filter(ImageFilter.GaussianBlur(18))
        sh_img = Image.new("RGBA", pol_rot.size, (20, 32, 22, 0))
        sh_img.putalpha(sh_alpha.point(lambda a: int(a * 0.25)))
        px_pol, py_pol = 510, 420
        img.alpha_composite(sh_img, (px_pol + 8, py_pol + 20))
        img.alpha_composite(pol_rot, (px_pol, py_pol))
        draw = ImageDraw.Draw(img)

        lx, ly = 64, 490
        draw.rounded_rectangle([lx, ly, lx + 82, ly + 10], radius=5, fill=RED)
        ly += 38
        draw.text((lx, ly), "रोस्टेड मखाना" if is_hi else "Roasted Makhana", font=f["h3"], fill=GREEN)
        ly += 46
        draw.text((lx, ly), "ज़ीरो प्रिजर्वेटिव्स" if is_hi else "Zero Preservatives", font=f["note"], fill=SUB_INK)
        ly += 40
        draw.text((lx, ly), "ऑलिव ऑयल रोस्टेड" if is_hi else "Olive-Oil Roasted", font=f["note"], fill=SUB_INK)

        ly = 740
        draw.rounded_rectangle([lx, ly, 496, ly + 132], radius=24, fill=MUSTARD)
        draw.text((lx + 30, ly + 26), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((lx + 30, ly + 56), WHATSAPP_DISPLAY, font=f["phone"], fill=INK)

        ly += 156
        draw.rounded_rectangle([lx, ly, 496, ly + 122], radius=24, fill=GREEN)
        draw.text((lx + 30, ly + 24), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((lx + 30, ly + 58), EMAIL_DISPLAY, font=f["email"], fill=WHITE)

        if is_hi:
            _draw_hi_dot_centered(draw, 1244, "सीधे मिथिला से", "पूरे भारत में बल्क सप्लाई", f["note"], GREEN, RED)
        else:
            _draw_centered_text(draw, 1244, "Direct from Mithila  ·  Pan-India Bulk Supply", f["note"], GREEN)

    img.convert("RGB").save(out_path, "PNG", quality=96)
    return out_path
