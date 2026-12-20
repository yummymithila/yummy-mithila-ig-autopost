"""LinkedIn 4:5 (1080x1350) B2B Distributor Card Renderer — 4 Rotating Human-Style Layouts.
Locked concept across every layout:
- Minimal 3-second hierarchy (~18 words) with rounded-corner EN/HI fonts.
- Explicitly names Roasted Makhana / रोस्टेड मखाना.
- Full uncropped jar photo (lid to base) inside a clean rounded frame.
- Highlighted WhatsApp/Call (+91 77399 21122) & Email (ritik@yummymithila.com) footer bar.
- Rotates across 4 distinct layouts & palettes so the LinkedIn feed never looks repetitive.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(__file__))
FONTS_DIR = os.path.join(ROOT, "assets", "fonts")
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")

W, H = 1080, 1350
LAYOUT_ORDER = ["cream_split_right", "forest_split_left", "terracotta_poster", "sage_minimal"]

WHATSAPP_DISPLAY = "+91 77399 21122"
EMAIL_DISPLAY = "ritik@yummymithila.com"


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONTS_DIR, filename)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fit_full_jar(jar_path: str, frame_w: int, frame_h: int) -> Image.Image:
    """Keep the entire jar (lid to base) inside the frame without clipping."""
    jar = ImageOps.exif_transpose(Image.open(jar_path)).convert("RGB")
    jw, jh = jar.size
    crop_y0 = int(jh * 0.08)
    crop_y1 = int(jh * 0.96)
    target_h = max(1, crop_y1 - crop_y0)
    crop_w = min(jw, int(target_h * (frame_w / frame_h)))
    jar_cx = int(jw * 0.44)
    crop_x0 = max(0, min(jw - crop_w, jar_cx - crop_w // 2))
    return jar.crop((crop_x0, crop_y0, crop_x0 + crop_w, crop_y1)).resize((frame_w, frame_h), Image.LANCZOS)


def _paste_rounded_jar(
    img: Image.Image,
    jar_path: str,
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int = 34,
    border_color: tuple[int, int, int, int] = (255, 255, 255, 220),
    shadow_alpha: int = 40,
) -> Image.Image:
    jar_fit = _fit_full_jar(jar_path, frame_w=w, frame_h=h)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x, y + 18, x + w, y + h + 18], radius=radius, fill=(18, 16, 14, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    img = Image.alpha_composite(img, sh)

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    img.paste(jar_fit, (x, y), mask)
    ImageDraw.Draw(img).rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=radius, outline=border_color, width=4)
    return img


def _draw_mixed_hi_en(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    parts: list[tuple[str, bool]],
    f_hi: ImageFont.FreeTypeFont,
    f_en: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    cur_x = x
    for txt, is_en in parts:
        font = f_en if is_en else f_hi
        dy = 2 if is_en else 0
        draw.text((cur_x, y + dy), txt, font=font, fill=fill)
        cur_x += draw.textbbox((0, 0), txt, font=font)[2]


def _draw_dot_note(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    left_txt: str,
    right_txt: str,
    font: ImageFont.FreeTypeFont,
    color: tuple[int, int, int],
    center_w: int | None = None,
) -> None:
    gap = 34
    lw = draw.textbbox((0, 0), left_txt, font=font)[2]
    rw = draw.textbbox((0, 0), right_txt, font=font)[2]
    total_w = lw + gap + rw
    start_x = (center_w - total_w) // 2 if center_w else x
    draw.text((start_x, y), left_txt, font=font, fill=color)
    dot_x = start_x + lw + gap // 2
    dot_y = y + 14
    draw.ellipse([dot_x - 3, dot_y - 3, dot_x + 4, dot_y + 4], fill=color)
    draw.text((start_x + lw + gap, y), right_txt, font=font, fill=color)


def _draw_footer(
    draw: ImageDraw.ImageDraw,
    is_hi: bool,
    f_lbl: ImageFont.FreeTypeFont,
    f_phone: ImageFont.FreeTypeFont,
    f_email: ImageFont.FreeTypeFont,
    left_bg: tuple[int, int, int],
    left_fg: tuple[int, int, int],
    right_bg: tuple[int, int, int],
    right_fg: tuple[int, int, int],
    right_lbl_fg: tuple[int, int, int],
) -> None:
    fy0 = 1138
    draw.rectangle([0, fy0, 520, H], fill=left_bg)
    draw.rectangle([520, fy0, W, H], fill=right_bg)
    lbl_wa = "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL"
    lbl_em = "ईमेल" if is_hi else "EMAIL"
    draw.text((64, fy0 + (50 if is_hi else 52)), lbl_wa, font=f_lbl, fill=left_fg)
    draw.text((64, fy0 + 82), WHATSAPP_DISPLAY, font=f_phone, fill=left_fg)
    draw.text((572, fy0 + (52 if is_hi else 54)), lbl_em, font=f_lbl, fill=right_lbl_fg)
    draw.text((572, fy0 + 88), EMAIL_DISPLAY, font=f_email, fill=right_fg)


def _draw_logo_header(
    img: Image.Image,
    kicker: str,
    is_hi: bool,
    f_brand: ImageFont.FreeTypeFont,
    f_kicker: ImageFont.FreeTypeFont,
    brand_color: tuple[int, int, int],
    kicker_color: tuple[int, int, int],
    logo_circle_bg: tuple[int, int, int, int] | None = None,
) -> ImageDraw.ImageDraw:
    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        logo_sm = ImageOps.contain(logo, (64, 64), Image.LANCZOS)
        if logo_circle_bg:
            disc = Image.new("RGBA", (78, 78), (0, 0, 0, 0))
            ImageDraw.Draw(disc).ellipse([0, 0, 77, 77], fill=logo_circle_bg)
            disc.alpha_composite(logo_sm, ((78 - logo_sm.width) // 2, (78 - logo_sm.height) // 2))
            img.alpha_composite(disc, (64, 52))
        else:
            img.alpha_composite(logo_sm, (64, 58))
    draw = ImageDraw.Draw(img)
    draw.text((156 if logo_circle_bg else 146, 74), "Yummy Mithila", font=f_brand, fill=brand_color)
    kb = draw.textbbox((0, 0), kicker, font=f_kicker)
    draw.text((W - 64 - (kb[2] - kb[0]), 80 if is_hi else 82), kicker, font=f_kicker, fill=kicker_color)
    return draw


def _fonts(is_hi: bool) -> dict:
    base = {
        "brand": _load_font("FredokaOne-Regular.ttf", 30),
        "phone": _load_font("FredokaOne-Regular.ttf", 36),
        "email": _load_font("Nunito-Bold.ttf", 27),
    }
    if is_hi:
        base.update({
            "kicker": _load_font("NotoSansDevanagari-Bold.ttf", 20),
            "h1": _load_font("Baloo-Regular.ttf", 88),
            "h1_sm": _load_font("Baloo-Regular.ttf", 78),
            "h2_hi": _load_font("NotoSansDevanagari-Bold.ttf", 40),
            "h2_en": _load_font("Nunito-Bold.ttf", 42),
            "h3": _load_font("NotoSansDevanagari-Regular.ttf", 28),
            "note": _load_font("NotoSansDevanagari-Bold.ttf", 22),
            "lbl": _load_font("NotoSansDevanagari-Bold.ttf", 18),
        })
    else:
        base.update({
            "kicker": _load_font("Nunito-Bold.ttf", 20),
            "h1": _load_font("FredokaOne-Regular.ttf", 96),
            "h1_sm": _load_font("FredokaOne-Regular.ttf", 84),
            "h2": _load_font("Nunito-Bold.ttf", 45),
            "h3": _load_font("Quicksand-Bold.ttf", 29),
            "note": _load_font("Quicksand-Bold.ttf", 24),
            "lbl": _load_font("Nunito-Bold.ttf", 18),
        })
    return base


def _draw_text_stack(
    draw: ImageDraw.ImageDraw,
    x: int,
    ty: int,
    card_data: dict,
    is_hi: bool,
    f: dict,
    h1_main: tuple[int, int, int],
    h1_acc: tuple[int, int, int],
    bar_col: tuple[int, int, int],
    h2_col: tuple[int, int, int],
    h3_main: tuple[int, int, int],
    h3_sub: tuple[int, int, int],
    use_small_h1: bool = False,
) -> None:
    h1_font = f["h1_sm"] if use_small_h1 else f["h1"]
    h1_step = (96 if use_small_h1 else 110) if is_hi else (94 if use_small_h1 else 108)
    for line_text, is_accent in card_data.get("h1_lines", [])[:3]:
        draw.text((x, ty), line_text, font=h1_font, fill=h1_acc if is_accent else h1_main)
        ty += h1_step
    ty += 24 if is_hi else 26
    draw.rounded_rectangle([x, ty, x + 84, ty + 10], radius=5, fill=bar_col)
    ty += 42

    if is_hi:
        _draw_mixed_hi_en(
            draw, x, ty, card_data.get("h2_line1_parts", [("कम ", False), ("MOQ.", True)]), f["h2_hi"], f["h2_en"], h2_col
        )
        ty += 62
        draw.text((x, ty), card_data.get("h2_line2", "लगातार रिपीट डिमांड."), font=f["h2_hi"], fill=h2_col)
        ty += 86
        h3_lines = card_data.get("h3_lines", ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"])[:2]
    else:
        for h2_line in card_data.get("h2_lines", ["Low MOQ.", "Repeat Demand."])[:2]:
            draw.text((x, ty), h2_line, font=f["h2"], fill=h2_col)
            ty += 60
        ty += 28
        h3_lines = card_data.get("h3_lines", ["Roasted Makhana", "Zero Preservatives"])[:2]

    for idx, line in enumerate(h3_lines):
        draw.text((x, ty), line, font=f["h3"], fill=h3_main if idx == 0 else h3_sub)
        ty += 48 if is_hi else 44


def render_linkedin_card(
    card_data: dict,
    jar_image_path: str,
    out_path: str,
    lang: str = "en",
    layout: str = "cream_split_right",
) -> str:
    """Render one of 4 distinct human-style 1080x1350 LinkedIn distributor cards."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    is_hi = lang == "hi"
    f = _fonts(is_hi)
    kicker = card_data.get("kicker") or ("मखाना डिस्ट्रीब्यूटर्स" if is_hi else "MAKHANA DISTRIBUTORS")
    note_l = card_data.get("note_left", "सीधे मिथिला से" if is_hi else "Direct from Mithila")
    note_r = card_data.get("note_right", "पूरे भारत में बल्क सप्लाई" if is_hi else "Pan-India Bulk Supply")

    INK = (24, 21, 18)
    WHITE = (255, 252, 246)
    RED = (191, 56, 30)
    GREEN = (24, 62, 40)
    MUSTARD = (238, 178, 48)
    CREAM = (249, 245, 238)
    SAGE = (230, 238, 227)
    TERRA_DARK = (162, 47, 26)

    if layout == "forest_split_left":
        img = Image.new("RGBA", (W, H), GREEN + (255,))
        img = _paste_rounded_jar(img, jar_image_path, 64, 198, 456, 780, radius=34, border_color=(238, 178, 48, 220))
        draw = _draw_logo_header(img, kicker, is_hi, f["brand"], f["kicker"], WHITE, MUSTARD, logo_circle_bg=(255, 255, 255, 245))
        _draw_text_stack(
            draw, 564, 266, card_data, is_hi, f,
            h1_main=WHITE, h1_acc=MUSTARD, bar_col=MUSTARD, h2_col=(218, 240, 224),
            h3_main=WHITE, h3_sub=(196, 214, 200), use_small_h1=True,
        )
        _draw_dot_note(draw, 64, 1052, note_l, note_r, f["note"], (214, 228, 216), center_w=W)
        _draw_footer(draw, is_hi, f["lbl"], f["phone"], f["email"], MUSTARD, INK, TERRA_DARK, WHITE, MUSTARD)

    elif layout == "terracotta_poster":
        img = Image.new("RGBA", (W, H), TERRA_DARK + (255,))
        # Clean rounded cream canvas panel sitting behind headline & top bar
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([38, 34, W - 38, 1094], radius=38, fill=CREAM)
        draw = _draw_logo_header(img, kicker, is_hi, f["brand"], f["kicker"], INK, RED)
        # Centered bold H1 at top, full uncropped jar below flanked by crisp H2/H3 stack on left
        _draw_text_stack(
            draw, 68, 228, card_data, is_hi, f,
            h1_main=INK, h1_acc=RED, bar_col=GREEN, h2_col=GREEN,
            h3_main=INK, h3_sub=(78, 72, 64), use_small_h1=True,
        )
        img = _paste_rounded_jar(img, jar_image_path, 578, 184, 428, 740, radius=30, border_color=(162, 47, 26, 170))
        draw = ImageDraw.Draw(img)
        _draw_dot_note(draw, 68, 996, note_l, note_r, f["note"], (96, 86, 74), center_w=W)
        _draw_footer(draw, is_hi, f["lbl"], f["phone"], f["email"], MUSTARD, INK, INK, WHITE, MUSTARD)

    elif layout == "sage_minimal":
        img = Image.new("RGBA", (W, H), SAGE + (255,))
        draw = ImageDraw.Draw(img)
        # Clean architectural pill background behind photo column
        draw.rounded_rectangle([546, 172, W - 50, 1010], radius=44, fill=GREEN)
        img = _paste_rounded_jar(img, jar_image_path, 568, 198, 440, 770, radius=30, border_color=(255, 255, 255, 230))
        draw = _draw_logo_header(img, kicker, is_hi, f["brand"], f["kicker"], GREEN, RED, logo_circle_bg=(255, 255, 255, 240))
        _draw_text_stack(
            draw, 64, 258, card_data, is_hi, f,
            h1_main=GREEN, h1_acc=RED, bar_col=MUSTARD, h2_col=INK,
            h3_main=GREEN, h3_sub=(66, 80, 68),
        )
        _draw_dot_note(draw, 64, 1052, note_l, note_r, f["note"], GREEN)
        _draw_footer(draw, is_hi, f["lbl"], f["phone"], f["email"], GREEN, WHITE, MUSTARD, INK, INK)
        # Fix left footer text readability on dark green left tile
        draw.rectangle([0, 1138, 520, H], fill=GREEN)
        draw.rectangle([520, 1138, W, H], fill=MUSTARD)
        draw.text((64, 1138 + (50 if is_hi else 52)), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=MUSTARD)
        draw.text((64, 1138 + 82), WHATSAPP_DISPLAY, font=f["phone"], fill=WHITE)
        draw.text((572, 1138 + (52 if is_hi else 54)), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=INK)
        draw.text((572, 1138 + 88), EMAIL_DISPLAY, font=f["email"], fill=INK)

    else:
        # cream_split_right (locked v6 default)
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        img = _paste_rounded_jar(img, jar_image_path, W - 64 - 468, 200, 468, 780, radius=34)
        draw = _draw_logo_header(img, kicker, is_hi, f["brand"], f["kicker"], INK, RED)
        _draw_text_stack(
            draw, 64, 258, card_data, is_hi, f,
            h1_main=INK, h1_acc=RED, bar_col=MUSTARD, h2_col=GREEN,
            h3_main=INK, h3_sub=(78, 72, 64),
        )
        _draw_dot_note(draw, 64, 1052, note_l, note_r, f["note"], (108, 98, 86))
        _draw_footer(draw, is_hi, f["lbl"], f["phone"], f["email"], MUSTARD, INK, GREEN, WHITE, MUSTARD)

    img.convert("RGB").save(out_path, "PNG", quality=96)
    return out_path
