"""LinkedIn 4:5 (1080x1350) B2B Distributor Card Renderer — 4 Truly Distinct Compositions.
Every layout keeps the locked concept:
- Minimal 3-second hierarchy (~18 words) with rounded-corner EN/HI fonts.
- Explicitly names Roasted Makhana / रोस्टेड मखाना.
- Full uncropped jar photo (lid to base).
- Highlighted WhatsApp/Call (+91 77399 21122) & Email (ritik@yummymithila.com).
Each day genuinely changes jar position, photo shape (arch / circle / frameless / tilted polaroid),
text alignment, palette, and contact bar style so the feed never looks like a repeated template.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(__file__))
FONTS_DIR = os.path.join(ROOT, "assets", "fonts")
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")

W, H = 1080, 1350
LAYOUT_ORDER = ["arch_hero_top", "forest_circle_left", "frameless_top_split", "sage_polaroid_tilt"]

WHATSAPP_DISPLAY = "+91 77399 21122"
EMAIL_DISPLAY = "ritik@yummymithila.com"

INK = (24, 21, 18)
WHITE = (255, 252, 246)
RED = (191, 56, 30)
GREEN = (24, 62, 40)
MUSTARD = (238, 178, 48)
CREAM = (249, 245, 238)
SAGE = (230, 238, 227)
SUB_INK = (78, 72, 64)


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONTS_DIR, filename)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fonts(is_hi: bool) -> dict:
    base = {
        "brand": _load_font("FredokaOne-Regular.ttf", 28),
        "phone": _load_font("FredokaOne-Regular.ttf", 32),
        "phone_lg": _load_font("FredokaOne-Regular.ttf", 35),
        "email": _load_font("Nunito-Bold.ttf", 24),
        "email_lg": _load_font("Nunito-Bold.ttf", 26),
    }
    if is_hi:
        base.update({
            "kicker": _load_font("NotoSansDevanagari-Bold.ttf", 20),
            "h1": _load_font("Baloo-Regular.ttf", 78),
            "h1_wide": _load_font("Baloo-Regular.ttf", 82),
            "h2_hi": _load_font("NotoSansDevanagari-Bold.ttf", 34),
            "h2_en": _load_font("Nunito-Bold.ttf", 36),
            "h3": _load_font("NotoSansDevanagari-Bold.ttf", 26),
            "note": _load_font("NotoSansDevanagari-Bold.ttf", 21),
            "lbl": _load_font("NotoSansDevanagari-Bold.ttf", 17),
        })
    else:
        base.update({
            "kicker": _load_font("Nunito-Bold.ttf", 19),
            "h1": _load_font("FredokaOne-Regular.ttf", 82),
            "h1_wide": _load_font("FredokaOne-Regular.ttf", 86),
            "h2": _load_font("Nunito-Bold.ttf", 38),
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
        # Exact aspect-ratio crop centered around jar — zero distortion
        jar_cx = int(jw * 0.44)
        crop_x0 = max(0, min(jw - ideal_crop_w, jar_cx - ideal_crop_w // 2))
        return jar.crop((crop_x0, crop_y0, crop_x0 + ideal_crop_w, crop_y1)).resize((frame_w, frame_h), Image.LANCZOS)

    # Container is wider than the photo (e.g. 1:1 circle holding a 3:4 vertical jar).
    # Keep the jar 100% proportional by feathering it over a soft blurred fill of the same photo.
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
    # Place full vertical jar height scaled to frame_h centered on a soft blurred fill of the same photo
    bg = ImageOps.fit(jar, (frame_w, frame_h), method=Image.LANCZOS, centering=(0.45, 0.50))
    bg = bg.filter(ImageFilter.GaussianBlur(28))
    jar_crop = jar.crop((int(jar.width * 0.08), int(jar.height * 0.08), int(jar.width * 0.80), int(jar.height * 0.96)))
    jar_scaled = ImageOps.contain(jar_crop, (frame_w, frame_h - 18), method=Image.LANCZOS)
    canvas = bg.convert("RGBA")
    # Smooth wide horizontal feather so jar blends seamlessly into blurred wings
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
    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        logo_sm = ImageOps.contain(logo, (58, 58), Image.LANCZOS)
        if disc_bg:
            disc = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
            ImageDraw.Draw(disc).ellipse([0, 0, 71, 71], fill=disc_bg)
            disc.alpha_composite(logo_sm, ((72 - logo_sm.width) // 2, (72 - logo_sm.height) // 2))
            img.alpha_composite(disc, (56, 42))
            tx = 142
        else:
            img.alpha_composite(logo_sm, (56, 48))
            tx = 128
    else:
        tx = 56
    draw = ImageDraw.Draw(img)
    draw.text((tx, 61), "Yummy Mithila", font=f["brand"], fill=brand_col)
    kb = draw.textbbox((0, 0), kicker, font=f["kicker"])
    draw.text((W - 56 - (kb[2] - kb[0]), 66 if is_hi else 68), kicker, font=f["kicker"], fill=kicker_col)
    return draw


def _h1_text_plain(card_data: dict) -> list[tuple[str, bool]]:
    return list(card_data.get("h1_lines", []))[:3]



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


def _draw_centered_text(draw, y, text, font, fill):
    bw = draw.textbbox((0, 0), text, font=font)[2]
    draw.text(((W - bw) // 2, y), text, font=font, fill=fill)


def _arch_mask(w: int, h: int) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    r = w // 2
    md.ellipse([0, 0, w - 1, w - 1], fill=255)
    md.rectangle([0, r, w - 1, h - 1], fill=255)
    return mask


def render_linkedin_card(
    card_data: dict,
    jar_image_path: str,
    out_path: str,
    lang: str = "en",
    layout: str = "arch_hero_top",
) -> str:
    """Render one of 4 genuinely distinct 1080x1350 human-style LinkedIn cards."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    is_hi = lang == "hi"
    f = _fonts(is_hi)
    kicker = card_data.get("kicker") or ("मखाना डिस्ट्रीब्यूटर्स" if is_hi else "MAKHANA DISTRIBUTORS")
    h1_lines = _h1_text_plain(card_data)
    h1_joined = " ".join(t for t, _ in h1_lines)

    # ------------------------------------------------------------------
    # LAYOUT 1: ARCH HERO TOP (Centered dome arch jar + floating pills)
    # ------------------------------------------------------------------
    if layout == "arch_hero_top":
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, INK, RED)

        # Centered arch/dome photo window (NO rectangular box!)
        aw, ah = 540, 620
        ax, ay = (W - aw) // 2, 138
        jar_fit = _fit_full_jar(jar_image_path, aw, ah, pad_y_top=0.06, pad_y_bot=0.96)
        mask = _arch_mask(aw, ah)

        # Subtle offset warm-mustard arch silhouette behind the jar
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (aw, ah), MUSTARD + (255,)), (ax + 16, ay + 14), mask)
        img = Image.alpha_composite(img, sh)
        img.paste(jar_fit, (ax, ay), mask)
        draw = ImageDraw.Draw(img)

        # Centered H1 below arch (1-2 lines)
        hy = 796
        if is_hi:
            line1 = " ".join(t for t, _ in h1_lines[:2])
            line2 = h1_lines[2][0] if len(h1_lines) > 2 else ""
            _draw_centered_text(draw, hy, line1, f["h1"], RED)
            if line2:
                _draw_centered_text(draw, hy + 84, line2, f["h1"], INK)
                hy += 178
            else:
                hy += 96
            _draw_mixed_hi_en_centered(
                draw, hy, [("रोस्टेड मखाना  ", False), ("•", True), ("  कम ", False), ("MOQ", True)],
                f["h2_hi"], f["h2_en"], GREEN,
            )
        else:
            line1 = " ".join(t for t, _ in h1_lines[:1])
            line2 = " ".join(t for t, _ in h1_lines[1:])
            _draw_centered_text(draw, hy, line1, f["h1"], INK)
            _draw_centered_text(draw, hy + 84, line2, f["h1"], RED)
            hy += 186
            _draw_centered_text(draw, hy, "Roasted Makhana  ·  Low MOQ", f["h2"], GREEN)

        if is_hi:
            _draw_hi_dot_centered(draw, hy + 58, "ज़ीरो प्रिजर्वेटिव्स", "पूरे भारत में बल्क सप्लाई", f["note"], SUB_INK, RED)
        else:
            _draw_centered_text(draw, hy + 58, "Zero Preservatives  ·  Pan-India Bulk Supply", f["note"], SUB_INK)

        # Floating rounded contact pills (NOT a full-width rectangle!)
        py = 1148
        draw.rounded_rectangle([54, py, 514, py + 116], radius=58, fill=MUSTARD)
        draw.rounded_rectangle([544, py, 1026, py + 116], radius=58, fill=GREEN)
        draw.text((104, py + 22), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((104, py + 50), WHATSAPP_DISPLAY, font=f["phone"], fill=INK)
        draw.text((594, py + 22), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((594, py + 55), EMAIL_DISPLAY, font=f["email"], fill=WHITE)

    # ------------------------------------------------------------------
    # LAYOUT 2: FOREST CIRCLE LEFT (Circular jar cutout on deep green)
    # ------------------------------------------------------------------
    elif layout == "forest_circle_left":
        img = Image.new("RGBA", (W, H), GREEN + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, WHITE, MUSTARD, disc_bg=(255, 255, 255, 245))

        # Big circular jar cutout on the LEFT with gold halo ring
        dia = 500
        cx, cy = 44, 290
        jar_fit = _fit_full_jar(jar_image_path, dia, dia, pad_y_top=0.05, pad_y_bot=0.97)
        cmask = Image.new("L", (dia, dia), 0)
        ImageDraw.Draw(cmask).ellipse([0, 0, dia - 1, dia - 1], fill=255)
        draw.ellipse([cx - 12, cy - 12, cx + dia + 12, cy + dia + 12], outline=MUSTARD, width=8)
        img.paste(jar_fit, (cx, cy), cmask)
        draw = ImageDraw.Draw(img)

        # Crisp right-aligned-block text column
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

        # Subtle note above footer
        if is_hi:
            _draw_hi_dot_centered(draw, 1020, "सीधे मिथिला से", "पूरे भारत में बल्क सप्लाई", f["note"], (214, 228, 216), MUSTARD)
        else:
            _draw_centered_text(draw, 1020, "Direct from Mithila  ·  Pan-India Bulk Supply", f["note"], (214, 228, 216))

        # Full-width split bar footer (mustard + terracotta)
        fy0 = 1138
        draw.rectangle([0, fy0, 520, H], fill=MUSTARD)
        draw.rectangle([520, fy0, W, H], fill=(164, 48, 26))
        draw.text((64, fy0 + 50), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((64, fy0 + 82), WHATSAPP_DISPLAY, font=f["phone_lg"], fill=INK)
        draw.text((572, fy0 + 52), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((572, fy0 + 88), EMAIL_DISPLAY, font=f["email_lg"], fill=WHITE)

    # ------------------------------------------------------------------
    # LAYOUT 3: FRAMELESS TOP SPLIT (Full-bleed borderless hero banner)
    # ------------------------------------------------------------------
    elif layout == "frameless_top_split":
        img = Image.new("RGBA", (W, H), WHITE + (255,))
        # Borderless full-bleed top hero banner (NO rectangular card frame!)
        banner_h = 690
        banner = _fit_wide_jar(jar_image_path, W, banner_h)
        img.paste(banner, (0, 0))

        # Smooth cream fade at bottom of hero photo into white editorial canvas
        fade = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for i in range(130):
            alpha = int(255 * (i / 129.0) ** 1.35)
            fd.line([(0, i), (W, i)], fill=WHITE + (alpha,))
        img.alpha_composite(fade, (0, banner_h - 130))

        # Crisp white translucent logo badge overlaid top-left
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

        # Right kicker pill overlaid top-right
        kb = draw.textbbox((0, 0), kicker, font=f["kicker"])
        draw.rounded_rectangle([W - 40 - (kb[2] + 44), 44, W - 40, 100], radius=28, fill=RED)
        draw.text((W - 40 - (kb[2] + 22), 59 if is_hi else 61), kicker, font=f["kicker"], fill=WHITE)

        # Lower editorial split: left H1/H2 | right stacked contact chips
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

        # Bottom crisp horizontal contact strip stacked nicely on bottom-right / bottom full
        draw.rounded_rectangle([64, 1110, 560, 1270], radius=26, fill=MUSTARD)
        draw.text((100, 1144), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", font=f["lbl"], fill=INK)
        draw.text((100, 1178), WHATSAPP_DISPLAY, font=f["phone_lg"], fill=INK)

        draw.rounded_rectangle([584, 1110, W - 64, 1270], radius=26, fill=GREEN)
        draw.text((620, 1146), "ईमेल" if is_hi else "EMAIL", font=f["lbl"], fill=MUSTARD)
        draw.text((620, 1184), EMAIL_DISPLAY, font=f["email"], fill=WHITE)

    # ------------------------------------------------------------------
    # LAYOUT 4: SAGE POLAROID TILT (Wide top headline + tilted Polaroid)
    # ------------------------------------------------------------------
    else:
        img = Image.new("RGBA", (W, H), SAGE + (255,))
        draw = _draw_logo_header(img, kicker, is_hi, f, GREEN, RED, disc_bg=(255, 255, 255, 240))

        # Full-width top H1 banner (changes reading direction completely!)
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

        # Tilted Polaroid snapshot on bottom-right (rotates -4.5 deg!)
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
        # Soft drop shadow matching tilted Polaroid
        sh_alpha = pol_rot.split()[3].filter(ImageFilter.GaussianBlur(18))
        sh_img = Image.new("RGBA", pol_rot.size, (20, 32, 22, 0))
        sh_img.putalpha(sh_alpha.point(lambda a: int(a * 0.25)))
        px_pol, py_pol = 510, 420
        img.alpha_composite(sh_img, (px_pol + 8, py_pol + 20))
        img.alpha_composite(pol_rot, (px_pol, py_pol))
        draw = ImageDraw.Draw(img)

        # Left stacked copy + stacked bold contact pills right beside the tilted Polaroid!
        lx, ly = 64, 490
        draw.rounded_rectangle([lx, ly, lx + 82, ly + 10], radius=5, fill=RED)
        ly += 38
        draw.text((lx, ly), "रोस्टेड मखाना" if is_hi else "Roasted Makhana", font=f["h3"], fill=GREEN)
        ly += 46
        draw.text((lx, ly), "ज़ीरो प्रिजर्वेटिव्स" if is_hi else "Zero Preservatives", font=f["note"], fill=SUB_INK)
        ly += 40
        draw.text((lx, ly), "ऑलिव ऑयल रोस्टेड" if is_hi else "Olive-Oil Roasted", font=f["note"], fill=SUB_INK)

        # Stacked bold contact cards (left column, super readable!)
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
