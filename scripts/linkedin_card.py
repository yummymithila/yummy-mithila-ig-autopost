"""LinkedIn 4:5 (1080x1350) B2B Distributor Card Renderer — Locked v5 Style.
- Minimal 3-second hierarchy (~18 words total) with rounded-corner typography.
- Full uncropped jar photo (lid to base) inside a clean rounded frame.
- Highlighted WhatsApp/Call (+91 77399 21122) & Email (ritik@yummymithila.com) footer bar.
- Supports both English ('en') and Hindi ('hi') using bundled fonts in assets/fonts/.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(__file__))
FONTS_DIR = os.path.join(ROOT, "assets", "fonts")
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")

W, H = 1080, 1350
BG = (249, 245, 238)
INK = (24, 21, 18)
RED = (191, 56, 30)
GREEN = (24, 62, 40)
MUSTARD = (238, 178, 48)
SUB_INK = (78, 72, 64)
NOTE_INK = (108, 98, 86)

WHATSAPP_DISPLAY = "+91 77399 21122"
EMAIL_DISPLAY = "ritik@yummymithila.com"


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONTS_DIR, filename)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fit_full_jar(jar_path: str, frame_w: int = 468, frame_h: int = 780) -> Image.Image:
    """Keep the entire jar (lid to base) inside the rounded vertical frame without clipping."""
    jar = Image.open(jar_path)
    jar = ImageOps.exif_transpose(jar).convert("RGB")
    jw, jh = jar.size

    crop_y0 = int(jh * 0.08)
    crop_y1 = int(jh * 0.96)
    target_h = max(1, crop_y1 - crop_y0)
    crop_w = int(target_h * (frame_w / frame_h))
    if crop_w > jw:
        crop_w = jw
    jar_cx = int(jw * 0.44)
    crop_x0 = max(0, min(jw - crop_w, jar_cx - crop_w // 2))
    return jar.crop((crop_x0, crop_y0, crop_x0 + crop_w, crop_y1)).resize((frame_w, frame_h), Image.LANCZOS)


def _draw_mixed_hi_en(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    parts: list[tuple[str, bool]],
    f_hi: ImageFont.FreeTypeFont,
    f_en: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    """Render mixed Devanagari + Latin text cleanly without tofu glyphs."""
    cur_x = x
    for txt, is_en in parts:
        font = f_en if is_en else f_hi
        dy = 2 if is_en else 0
        draw.text((cur_x, y + dy), txt, font=font, fill=fill)
        cur_x += draw.textbbox((0, 0), txt, font=font)[2]


def render_linkedin_card(card_data: dict, jar_image_path: str, out_path: str, lang: str = "en") -> str:
    """Render a 1080x1350 PNG matching the locked v5 Yummy Mithila LinkedIn design."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    is_hi = lang == "hi"

    f_brand = _load_font("FredokaOne-Regular.ttf", 30)
    f_phone = _load_font("FredokaOne-Regular.ttf", 36)
    f_email = _load_font("Nunito-Bold.ttf", 27)

    if is_hi:
        f_kicker = _load_font("NotoSansDevanagari-Bold.ttf", 20)
        f_h1 = _load_font("Baloo-Regular.ttf", 88)
        f_h2_hi = _load_font("NotoSansDevanagari-Bold.ttf", 40)
        f_h2_en = _load_font("Nunito-Bold.ttf", 42)
        f_h3 = _load_font("NotoSansDevanagari-Regular.ttf", 28)
        f_note = _load_font("NotoSansDevanagari-Bold.ttf", 22)
        f_lbl = _load_font("NotoSansDevanagari-Bold.ttf", 18)
    else:
        f_kicker = _load_font("Nunito-Bold.ttf", 20)
        f_h1 = _load_font("FredokaOne-Regular.ttf", 96)
        f_h2 = _load_font("Nunito-Bold.ttf", 45)
        f_h3 = _load_font("Quicksand-Bold.ttf", 29)
        f_note = _load_font("Quicksand-Bold.ttf", 24)
        f_lbl = _load_font("Nunito-Bold.ttf", 18)

    img = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(img)

    # Top header
    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        logo_sm = ImageOps.contain(logo, (68, 68), Image.LANCZOS)
        img.alpha_composite(logo_sm, (64, 58))
    draw.text((148, 74), "Yummy Mithila", font=f_brand, fill=INK)

    kicker = card_data.get("kicker") or ("डिस्ट्रीब्यूटर्स चाहिए" if is_hi else "DISTRIBUTORS WANTED")
    kb = draw.textbbox((0, 0), kicker, font=f_kicker)
    draw.text((W - 64 - (kb[2] - kb[0]), 80 if is_hi else 82), kicker, font=f_kicker, fill=RED)

    # Right full uncropped jar photo
    frame_w, frame_h = 468, 780
    px0, py0 = W - 64 - frame_w, 200
    jar_fit = _fit_full_jar(jar_image_path, frame_w=frame_w, frame_h=frame_h)

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [px0, py0 + 18, px0 + frame_w, py0 + frame_h + 18], radius=34, fill=(24, 21, 18, 38)
    )
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    img = Image.alpha_composite(img, sh)
    draw = ImageDraw.Draw(img)

    mask = Image.new("L", (frame_w, frame_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, frame_w - 1, frame_h - 1], radius=34, fill=255)
    img.paste(jar_fit, (px0, py0), mask)
    draw.rounded_rectangle(
        [px0, py0, px0 + frame_w - 1, py0 + frame_h - 1], radius=34, outline=(255, 255, 255, 220), width=4
    )

    # Left column — H1 / H2 / H3 hierarchy
    ty = 258
    h1_lines = card_data.get("h1_lines", [])
    h1_step = 110 if is_hi else 108
    for line_text, is_accent in h1_lines[:3]:
        draw.text((64, ty), line_text, font=f_h1, fill=RED if is_accent else INK)
        ty += h1_step
    ty += 24 if is_hi else 26

    draw.rounded_rectangle([64, ty, 148, ty + 10], radius=5, fill=MUSTARD)
    ty += 42

    if is_hi:
        h2_line1_parts = card_data.get("h2_line1_parts", [("कम ", False), ("MOQ.", True)])
        _draw_mixed_hi_en(draw, 64, ty, h2_line1_parts, f_h2_hi, f_h2_en, GREEN)
        ty += 62
        draw.text((64, ty), card_data.get("h2_line2", "लगातार रिपीट डिमांड."), font=f_h2_hi, fill=GREEN)
        ty += 86
        for h3_line in card_data.get("h3_lines", ["ऑलिव ऑयल रोस्टेड", "ज़ीरो प्रिजर्वेटिव्स"])[:2]:
            draw.text((64, ty), h3_line, font=f_h3, fill=SUB_INK)
            ty += 48
        # Clean drawn dot separator (zero missing glyph boxes)
        p1 = card_data.get("note_left", "सीधे मिथिला से")
        p2 = card_data.get("note_right", "पूरे भारत में बल्क सप्लाई")
        draw.text((64, 1052), p1, font=f_note, fill=NOTE_INK)
        p1w = draw.textbbox((0, 0), p1, font=f_note)[2]
        draw.ellipse([64 + p1w + 14, 1063, 64 + p1w + 21, 1070], fill=NOTE_INK)
        draw.text((64 + p1w + 35, 1052), p2, font=f_note, fill=NOTE_INK)
    else:
        for h2_line in card_data.get("h2_lines", ["Low MOQ.", "Repeat Demand."])[:2]:
            draw.text((64, ty), h2_line, font=f_h2, fill=GREEN)
            ty += 60
        ty += 28
        for h3_line in card_data.get("h3_lines", ["Olive-Oil Roasted", "Zero Preservatives"])[:2]:
            draw.text((64, ty), h3_line, font=f_h3, fill=SUB_INK)
            ty += 44
        p1 = card_data.get("note_left", "Direct from Mithila")
        p2 = card_data.get("note_right", "Pan-India Bulk Supply")
        draw.text((64, 1052), p1, font=f_note, fill=NOTE_INK)
        p1w = draw.textbbox((0, 0), p1, font=f_note)[2]
        draw.ellipse([64 + p1w + 14, 1064, 64 + p1w + 21, 1071], fill=NOTE_INK)
        draw.text((64 + p1w + 35, 1052), p2, font=f_note, fill=NOTE_INK)

    # Highlighted Contact Footer (WhatsApp / Call + Email)
    fy0 = 1138
    draw.rectangle([0, fy0, 520, H], fill=MUSTARD)
    draw.rectangle([520, fy0, W, H], fill=GREEN)

    lbl_wa = "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL"
    lbl_em = "ईमेल" if is_hi else "EMAIL"
    draw.text((64, fy0 + (50 if is_hi else 52)), lbl_wa, font=f_lbl, fill=INK)
    draw.text((64, fy0 + 82), WHATSAPP_DISPLAY, font=f_phone, fill=INK)

    draw.text((572, fy0 + (52 if is_hi else 54)), lbl_em, font=f_lbl, fill=MUSTARD)
    draw.text((572, fy0 + 88), EMAIL_DISPLAY, font=f_email, fill=(255, 255, 255))

    img.convert("RGB").save(out_path, "PNG", quality=96)
    return out_path
