"""
High-Retention, Sales-Focused Editorial Reel Engine (v3) for Yummy Mithila.
Upgrades:
- Ongoing series pill: "HEALTH TIPS • DAY XX" (never "01/05"!)
- 4 rotating editorial palettes so consecutive Reels look unmistakably fresh on the IG grid
- Royalty-free Pexels/Pixabay MP4 video B-roll support (with Ken Burns photo fallback)
- Dedicated high-CTR Explore & Profile-Grid Cover JPG (1080x1920, key hook centered in
  1080x1350 & 1080x1080 crop safe zones) uploaded via Meta Graph API cover_url
- Real iPhone 16 Pro mockup live-typing "Yummy Mithila" on Flipkart in Scene 5
- Strict Instagram Reels Safe-Zone compliance + Romanised Hinglish karaoke subtitles
- Strictly ZERO AI watermarks
"""
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
from ensure_fonts import ensure_fonts

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")
FLIPKART_PATH = os.path.join(ROOT, "assets", "brand", "flipkart_logo.png")

W, H = 1080, 1920

# Instagram Safe Zone Constants
SAFE_LEFT = 68
SAFE_RIGHT = 895   # Leaves 185px clear on right for IG Like/Comment/Share buttons
SAFE_W = SAFE_RIGHT - SAFE_LEFT  # 827px
SAFE_TOP = 262     # Leaves 262px clear at top for IG Reels header
SAFE_BOTTOM = 1465 # Leaves 455px clear at bottom for IG caption & audio bar

# Shared Brand Colors
WARM_CREAM = (250, 247, 240)
CORAL_RED = (232, 72, 58)
CHARCOAL = (22, 22, 22)
MUTED_LIGHT = (212, 216, 210)
FK_BLUE = (40, 116, 240)
FK_YELLOW = (255, 229, 0)
FK_GREEN = (38, 165, 65)

# 4 Distinct Rotating Editorial Themes (eliminates repetitive grid appearance!)
THEMES = [
    {
        "name": "Midnight Forest & Gold",
        "primary": (15, 36, 27),
        "card_bg": (24, 52, 40, 224),
        "accent": (248, 212, 72),
        "accent_text": (22, 22, 22),
        "scrim": (13, 18, 15),
    },
    {
        "name": "Deep Terracotta & Cream",
        "primary": (48, 22, 16),
        "card_bg": (68, 34, 25, 224),
        "accent": (255, 198, 92),
        "accent_text": (28, 18, 14),
        "scrim": (26, 14, 12),
    },
    {
        "name": "Royal Indigo & Amber",
        "primary": (18, 24, 48),
        "card_bg": (30, 38, 72, 224),
        "accent": (255, 206, 84),
        "accent_text": (18, 20, 32),
        "scrim": (13, 16, 28),
    },
    {
        "name": "Espresso Bronze & Mint",
        "primary": (30, 24, 20),
        "card_bg": (48, 38, 32, 224),
        "accent": (122, 228, 178),
        "accent_text": (18, 28, 22),
        "scrim": (20, 16, 14),
    },
]


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _prog(t: float, start: float, dur: float) -> float:
    return _ease_out((t - start) / max(0.01, dur))


def _load_font(path: str | None, size: int) -> ImageFont.FreeTypeFont:
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _fit_font(font_path: str | None, text: str, max_w: int, start_size: int, min_size: int = 24) -> ImageFont.FreeTypeFont:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -2):
        f = _load_font(font_path, sz)
        bb = dummy.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return _load_font(font_path, min_size)


def _trim(img: Image.Image) -> Image.Image:
    b = img.getbbox()
    return img.crop(b) if b else img


def _crop_cover(img: Image.Image, tw: int, th: int, zoom: float = 1.0, y_bias: float = 0.45) -> Image.Image:
    iw, ih = img.size
    tr = tw / th
    ir = iw / ih
    if ir > tr:
        nh, nw = ih, int(ih * tr)
    else:
        nw, nh = iw, int(iw / tr)
    zw, zh = max(10, int(nw / zoom)), max(10, int(nh / zoom))
    left = (iw - zw) // 2
    top = max(0, min(ih - zh, int((ih - zh) * y_bias)))
    return img.crop((left, top, left + zw, top + zh)).resize((tw, th), Image.Resampling.LANCZOS)


def _rounded_mask(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), radius=r, fill=255)
    return m


def _make_vertical_scrim(w: int, h: int, color: tuple, stops: list[tuple[float, int]]) -> Image.Image:
    strip = Image.new("RGBA", (1, h), (0, 0, 0, 0))
    px = strip.load()
    for y in range(h):
        yf = y / max(1, h - 1)
        alpha = stops[-1][1]
        for i in range(len(stops) - 1):
            y0, a0 = stops[i]
            y1, a1 = stops[i + 1]
            if y0 <= yf <= y1:
                frac = (yf - y0) / max(1e-6, y1 - y0)
                alpha = int(a0 + (a1 - a0) * frac)
                break
        px[0, y] = (color[0], color[1], color[2], max(0, min(255, alpha)))
    return strip.resize((w, h), Image.Resampling.BILINEAR)


def _extract_video_frames(video_path: str, out_dir: str, fps: int, max_sec: float, tw: int = W, th: int = H) -> list[str]:
    """Decode a royalty-free MP4 B-roll clip into center-cropped vertical JPEG frames."""
    os.makedirs(out_dir, exist_ok=True)
    vf = (
        f"fps={fps},"
        f"scale={tw}:{th}:force_original_aspect_ratio=increase,"
        f"crop={tw}:{th}"
    )
    pattern = os.path.join(out_dir, "broll_%04d.jpg")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", video_path,
            "-t", f"{max_sec:.2f}",
            "-vf", vf,
            "-q:v", "4",
            pattern,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    frames = sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("broll_") and f.endswith(".jpg")
    )
    return frames


def _prepare_flipkart(max_w: int, max_h: int) -> Image.Image | None:
    if not os.path.exists(FLIPKART_PATH):
        return None
    fk = Image.open(FLIPKART_PATH).convert("RGBA")
    cleaned = [
        (255, 255, 255, 0) if (r > 240 and g > 240 and b > 240) else (r, g, b, a)
        for r, g, b, a in fk.getdata()
    ]
    fk.putdata(cleaned)
    fk = _trim(fk)
    fk.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    return fk


def _prepare_logo(size: int) -> Image.Image | None:
    if not os.path.exists(LOGO_PATH):
        return None
    lg = _trim(Image.open(LOGO_PATH).convert("RGBA"))
    lg.thumbnail((size, size), Image.Resampling.LANCZOS)
    return lg


def _draw_safe_top_bar(
    canvas: Image.Image,
    tag: str,
    day_number: int,
    global_prog: float,
    fonts: dict,
    theme: dict,
    show_logo: Image.Image | None = None,
):
    """Draw minimal progress bar + scene tag + ongoing 'HEALTH TIPS • DAY XX' pill (never 01/05)."""
    d = ImageDraw.Draw(canvas)
    accent = theme["accent"]
    d.rectangle((0, 0, int(W * max(0.02, min(1.0, global_prog))), 7), fill=accent)

    f_tag = _load_font(fonts["sans_bold"], 23)
    f_day = _load_font(fonts["sans_bold"], 22)

    x = SAFE_LEFT
    y = SAFE_TOP
    if show_logo:
        d.ellipse((x - 4, y - 4, x + show_logo.width + 4, y + show_logo.height + 4), fill=WARM_CREAM + (245,))
        canvas.alpha_composite(show_logo, (x, y))
        x += show_logo.width + 16

    tag_up = tag.upper()
    tb = d.textbbox((0, 0), tag_up, font=f_tag)
    pw = (tb[2] - tb[0]) + 32
    ph = 46
    d.rounded_rectangle(
        (x, y + 4, x + pw, y + 4 + ph),
        radius=23,
        fill=(18, 20, 19, 195),
        outline=accent + (185,),
        width=2,
    )
    d.text((x + 16, y + 14), tag_up, font=f_tag, fill=accent)

    # Ongoing series counter — NO ending day!
    day_txt = f"DAY {day_number:02d}"
    db = d.textbbox((0, 0), day_txt, font=f_day)
    dw = (db[2] - db[0]) + 28
    d.rounded_rectangle(
        (SAFE_RIGHT - dw, y + 5, SAFE_RIGHT, y + 49),
        radius=22,
        fill=accent,
    )
    d.text((SAFE_RIGHT - dw + 14, y + 14), day_txt, font=f_day, fill=theme["accent_text"])


def _draw_safe_karaoke(
    canvas: Image.Image,
    t: float,
    words: list[dict],
    fonts: dict,
    theme: dict,
    sc_idx: int | None = None,
):
    """Draw Romanised Hinglish karaoke subtitles strictly inside the Instagram safe zone."""
    if not words:
        return
    scoped = [w for w in words if sc_idx is None or w.get("scene_idx", sc_idx) == sc_idx]
    if not scoped:
        return
    chunk_size = 4
    chunks = [scoped[i : i + chunk_size] for i in range(0, len(scoped), chunk_size)]
    active_chunk = None
    for ch in chunks:
        if ch[0]["start"] - 0.12 <= t <= ch[-1]["end"] + 0.25:
            active_chunk = ch
            break
    if not active_chunk:
        return

    d = ImageDraw.Draw(canvas)
    full_line = " ".join(item["word"] for item in active_chunk)
    f_sub = _fit_font(fonts["sans_bold"], full_line, SAFE_W - 44, 42, 30)
    space_w = 14

    word_widths = []
    for item in active_chunk:
        bb = d.textbbox((0, 0), item["word"], font=f_sub)
        word_widths.append((item, bb[2] - bb[0], bb[3] - bb[1]))

    total_w = sum(w for _, w, _ in word_widths) + space_w * max(0, len(word_widths) - 1)
    x = SAFE_LEFT + (SAFE_W - total_w) // 2
    y = 1372

    pad_x, pad_y = 22, 14
    max_h = max(wh for _, _, wh in word_widths)
    d.rounded_rectangle(
        (x - pad_x, y - pad_y, x + total_w + pad_x, y + max_h + pad_y + 6),
        radius=18,
        fill=(14, 15, 14, 190),
    )

    accent = theme["accent"]
    for item, ww, wh in word_widths:
        is_spoken = item["start"] <= t <= item["end"] + 0.08
        already_spoken = t > item["end"] + 0.08
        if is_spoken:
            d.rounded_rectangle((x - 9, y - 6, x + ww + 9, y + wh + 10), radius=10, fill=accent)
            d.text((x, y), item["word"], font=f_sub, fill=theme["accent_text"])
        elif already_spoken:
            d.text((x, y), item["word"], font=f_sub, fill=WARM_CREAM)
        else:
            d.text((x, y), item["word"], font=f_sub, fill=(175, 178, 172))
        x += ww + space_w


def _draw_flipkart_phone_mockup(
    canvas: Image.Image,
    lt: float,
    jar_img: Image.Image,
    fk_logo: Image.Image | None,
    fonts: dict,
):
    """Photorealistic iPhone 16 Pro mockup searching 'Yummy Mithila' on Flipkart."""
    pw, ph = 646, 886
    pad_x = 12
    px = SAFE_LEFT + (SAFE_W - (pw + pad_x * 2)) // 2
    py = 332

    phone = Image.new("RGBA", (pw + pad_x * 2, ph + 16), (0, 0, 0, 0))
    pd = ImageDraw.Draw(phone)

    pd.rounded_rectangle((pad_x + 8, 12, pad_x + pw + 4, ph + 12), radius=64, fill=(0, 0, 0, 130))

    btn_col = (128, 134, 144, 255)
    pd.rounded_rectangle((pad_x - 6, 148, pad_x + 2, 188), radius=3, fill=btn_col)
    pd.rounded_rectangle((pad_x - 6, 212, pad_x + 2, 282), radius=3, fill=btn_col)
    pd.rounded_rectangle((pad_x - 6, 298, pad_x + 2, 368), radius=3, fill=btn_col)
    pd.rounded_rectangle((pad_x + pw - 2, 232, pad_x + pw + 6, 336), radius=3, fill=btn_col)

    pd.rounded_rectangle((pad_x, 0, pad_x + pw - 1, ph - 1), radius=62, fill=(44, 47, 53, 255), outline=(145, 150, 160, 255), width=4)
    pd.rounded_rectangle((pad_x + 5, 5, pad_x + pw - 6, ph - 6), radius=57, fill=(14, 15, 17, 255), outline=(72, 76, 84, 255), width=2)

    scr_m = 16
    sw, sh = pw - scr_m * 2, ph - scr_m * 2
    screen = Image.new("RGBA", (sw, sh), (242, 244, 248, 255))
    sd = ImageDraw.Draw(screen)

    sd.rectangle((0, 0, sw, 176), fill=FK_BLUE)

    f_stat = _load_font(fonts["sans_bold"], 21)
    sd.text((34, 18), "9:41", font=f_stat, fill=(255, 255, 255))

    di_x0, di_y0, di_x1, di_y1 = sw // 2 - 68, 12, sw // 2 + 68, 42
    sd.rounded_rectangle((di_x0, di_y0, di_x1, di_y1), radius=15, fill=(10, 11, 13))
    sd.ellipse((di_x1 - 26, di_y0 + 7, di_x1 - 10, di_y0 + 23), fill=(26, 36, 54), outline=(45, 58, 82), width=1)
    sd.ellipse((di_x1 - 21, di_y0 + 11, di_x1 - 16, di_y0 + 16), fill=(90, 125, 185))

    sig_x = sw - 122
    for bi, bh in enumerate([6, 9, 13, 17]):
        bx = sig_x + bi * 7
        sd.rounded_rectangle((bx, 35 - bh, bx + 4, 35), radius=1, fill=(255, 255, 255))
    sd.text((sw - 90, 18), "5G", font=_load_font(fonts["sans_bold"], 18), fill=(255, 255, 255))
    bat_x, bat_y = sw - 58, 20
    sd.rounded_rectangle((bat_x, bat_y, bat_x + 30, bat_y + 15), radius=4, outline=(255, 255, 255), width=2)
    sd.rounded_rectangle((bat_x + 3, bat_y + 3, bat_x + 25, bat_y + 12), radius=2, fill=(76, 217, 100))
    sd.rectangle((bat_x + 31, bat_y + 5, bat_x + 33, bat_y + 10), fill=(255, 255, 255))

    if fk_logo:
        fk_sm = fk_logo.copy()
        fk_sm.thumbnail((156, 48), Image.Resampling.LANCZOS)
        sd.rounded_rectangle((24, 52, 24 + fk_sm.width + 22, 52 + fk_sm.height + 12), radius=10, fill=(255, 255, 255))
        screen.alpha_composite(fk_sm, (35, 58))
    else:
        sd.text((28, 58), "Flipkart", font=_load_font(fonts["sans_bold"], 32), fill=FK_YELLOW)

    sb_y = 112
    sd.rounded_rectangle((22, sb_y, sw - 22, sb_y + 48), radius=10, fill=(255, 255, 255))
    sd.ellipse((38, sb_y + 13, 56, sb_y + 31), outline=(110, 116, 126), width=3)
    sd.line([(53, sb_y + 28), (61, sb_y + 36)], fill=(110, 116, 126), width=3)

    query_full = "Yummy Mithila"
    chars = int(min(len(query_full), max(0, (lt - 0.05) * 24)))
    typed = query_full[:chars]
    cursor_on = (int(lt * 6) % 2 == 0) and chars < len(query_full)
    f_search = _load_font(fonts["sans_semibold"], 24)
    sd.text((74, sb_y + 11), typed + ("|" if cursor_on else ""), font=f_search, fill=CHARCOAL)

    p_res = _prog(lt, 0.60, 0.35)
    if p_res > 0.04:
        ry = 192 + int(40 * (1 - p_res))
        f_meta = _load_font(fonts["sans_medium"], 20)
        sd.text((26, ry), "Showing results for 'Yummy Mithila'", font=f_meta, fill=(95, 102, 112))

        cy = ry + 34
        ch = 356
        sd.rounded_rectangle((20, cy, sw - 20, cy + ch), radius=18, fill=(255, 255, 255), outline=(224, 228, 234), width=2)

        jw, jh = 200, 260
        j_crop = _crop_cover(jar_img, jw, jh, zoom=1.05).convert("RGBA")
        j_card = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
        j_card.paste(j_crop, (0, 0), _rounded_mask(jw, jh, 14))
        screen.alpha_composite(j_card, (36, cy + 20))

        tx = 252
        f_pt = _load_font(fonts["sans_bold"], 24)
        f_ps = _load_font(fonts["sans_medium"], 19)
        sd.text((tx, cy + 24), "Yummy Mithila", font=f_pt, fill=CHARCOAL)
        sd.text((tx, cy + 54), "Roasted Makhana", font=f_pt, fill=CHARCOAL)
        sd.text((tx, cy + 92), "100% Homemade", font=f_ps, fill=(95, 102, 112))
        sd.text((tx, cy + 118), "Olive Oil Roasted • 90g", font=f_ps, fill=(95, 102, 112))

        sd.rounded_rectangle((tx, cy + 154, tx + 86, cy + 186), radius=6, fill=FK_GREEN)
        sd.text((tx + 13, cy + 159), "4.8", font=_load_font(fonts["sans_bold"], 19), fill=(255, 255, 255))
        # Crisp vector 5-pointed star (avoids missing Unicode star tofu box on Linux/macOS)
        sx_c, sy_c = tx + 62, cy + 170
        star_pts = []
        for si in range(10):
            ang = -math.pi / 2 + si * (math.pi / 5)
            rad = 9.0 if si % 2 == 0 else 4.0
            star_pts.append((sx_c + rad * math.cos(ang), sy_c + rad * math.sin(ang)))
        sd.polygon(star_pts, fill=(255, 255, 255))
        sd.text((tx + 96, cy + 160), "Verified", font=f_ps, fill=(95, 102, 112))

        sd.text((tx, cy + 204), "₹238", font=_load_font(fonts["sans_bold"], 32), fill=CHARCOAL)
        sd.text((tx + 92, cy + 214), "Free Delivery", font=_load_font(fonts["sans_semibold"], 18), fill=FK_GREEN)

        pulse = 1.0 + 0.025 * math.sin(lt * 7.0)
        by = cy + 292
        btn_h = int(48 * pulse)
        sd.rounded_rectangle((36, by, sw - 36, by + btn_h), radius=10, fill=FK_YELLOW)
        bt = "BUY NOW ON FLIPKART"
        f_btn = _load_font(fonts["sans_bold"], 22)
        bb = sd.textbbox((0, 0), bt, font=f_btn)
        sd.text(((sw - (bb[2] - bb[0])) // 2, by + 12), bt, font=f_btn, fill=CHARCOAL)

        fy = cy + ch + 20
        sd.rounded_rectangle((20, fy, sw - 20, fy + 152), radius=18, fill=(255, 255, 255), outline=(224, 228, 234), width=2)
        sd.text((38, fy + 18), "Popular Flavours by Yummy Mithila", font=_load_font(fonts["sans_bold"], 21), fill=CHARCOAL)
        flavours = ["Minty Salted", "Cream & Onion", "Fiery Peri", "Tomato Twist"]
        fx, fy_p = 38, fy + 58
        f_fl = _load_font(fonts["sans_semibold"], 18)
        for fl in flavours:
            fb = sd.textbbox((0, 0), fl, font=f_fl)
            fw = (fb[2] - fb[0]) + 28
            if fx + fw > sw - 34:
                fx = 38
                fy_p += 42
            sd.rounded_rectangle((fx, fy_p, fx + fw, fy_p + 34), radius=17, fill=(238, 244, 255), outline=(196, 214, 248), width=1)
            sd.text((fx + 14, fy_p + 7), fl, font=f_fl, fill=FK_BLUE)
            fx += fw + 12

    sd.rounded_rectangle((sw // 2 - 78, sh - 16, sw // 2 + 78, sh - 10), radius=3, fill=(32, 34, 38, 195))
    phone.paste(screen, (pad_x + scr_m, scr_m), _rounded_mask(sw, sh, 46))
    canvas.alpha_composite(phone, (px, py))


def _render_explore_cover(
    bg_img: Image.Image,
    script: dict,
    day_number: int,
    theme: dict,
    fonts: dict,
    logo_sm: Image.Image | None,
) -> Image.Image:
    """
    Create a dedicated high-CTR 1080x1920 Reel Cover optimized for Instagram's
    Explore page AND 1080x1350 / 1080x1080 profile grid center-crop (all key text
    and branding live strictly inside y=490..1420!).
    """
    canvas = _crop_cover(bg_img, W, H, zoom=1.06, y_bias=0.35).convert("RGBA")
    # Rich editorial gradient scrim so cover text pops instantaneously at thumbnail size
    scrim = _make_vertical_scrim(
        W, H, theme["scrim"],
        [(0.0, 110), (0.24, 95), (0.44, 175), (0.62, 228), (0.80, 242), (1.0, 250)],
    )
    canvas.alpha_composite(scrim, (0, 0))
    d = ImageDraw.Draw(canvas)
    accent = theme["accent"]

    # Center-aligned magazine layout inside 1080x1080 crop zone (y=460..1460)
    sc0 = script["scenes"][0]
    badge_txt = f"HEALTH TIPS  •  DAY {day_number:02d}"
    f_badge = _load_font(fonts["sans_bold"], 30)
    bb = d.textbbox((0, 0), badge_txt, font=f_badge)
    bw = (bb[2] - bb[0]) + 48
    bx = (W - bw) // 2
    by = 535
    d.rounded_rectangle((bx, by, bx + bw, by + 62), radius=31, fill=accent)
    d.text((bx + 24, by + 14), badge_txt, font=f_badge, fill=theme["accent_text"])

    # Big curiosity-gap cover hook (2 lines, huge & unmistakable even at 200px grid width!)
    line1 = (script.get("cover_line1") or sc0.get("line1") or script.get("headline", "HEALTH FACT")).upper()
    line2 = (script.get("cover_line2") or sc0.get("line2") or "KNOW THE TRUTH").upper()
    f1 = _fit_font(fonts["sans_bold"], line1, 900, 96, 56)
    f2 = _fit_font(fonts["sans_bold"], line2, 880, 90, 52)

    b1 = d.textbbox((0, 0), line1, font=f1)
    x1 = (W - (b1[2] - b1[0])) // 2
    y1 = 760
    # Crisp subtle shadow for thumbnail readability
    d.text((x1 + 3, y1 + 4), line1, font=f1, fill=(0, 0, 0, 180))
    d.text((x1, y1), line1, font=f1, fill=WARM_CREAM)

    b2 = d.textbbox((0, 0), line2, font=f2)
    w2 = (b2[2] - b2[0])
    x2 = (W - w2) // 2
    y2 = y1 + (b1[3] - b1[1]) + 34
    d.rounded_rectangle((x2 - 26, y2 - 14, x2 + w2 + 26, y2 + (b2[3] - b2[1]) + 24), radius=18, fill=accent)
    d.text((x2, y2), line2, font=f2, fill=theme["accent_text"])

    # Short sub-hook line inside translucent dark pill (razor-sharp over jar/model/video)
    sub = script.get("cover_sub") or sc0.get("save_cue") or "The swap most Indians miss"
    f_cs = _fit_font(fonts["sans_semibold"], sub, 820, 34, 24)
    sb = d.textbbox((0, 0), sub, font=f_cs)
    sub_w = sb[2] - sb[0]
    sub_h = sb[3] - sb[1]
    sx = (W - sub_w) // 2
    sy = y2 + (b2[3] - b2[1]) + 56
    d.rounded_rectangle(
        (sx - 24, sy - 11, sx + sub_w + 24, sy + sub_h + 15),
        radius=26,
        fill=(14, 15, 15, 215),
        outline=accent + (125,),
        width=2,
    )
    d.text((sx, sy), sub, font=f_cs, fill=WARM_CREAM)

    # Subtle branded footer inside the 1080x1080 crop bottom edge
    if logo_sm:
        lx = (W - logo_sm.width) // 2 - 115
        ly = 1280
        d.ellipse((lx - 4, ly - 4, lx + logo_sm.width + 4, ly + logo_sm.height + 4), fill=WARM_CREAM + (245,))
        canvas.alpha_composite(logo_sm, (lx, ly))
        d.text((lx + logo_sm.width + 16, ly + 14), "@yummymithila", font=_load_font(fonts["sans_bold"], 28), fill=WARM_CREAM)
    else:
        ht = "@yummymithila"
        hb = d.textbbox((0, 0), ht, font=_load_font(fonts["sans_bold"], 28))
        d.text(((W - (hb[2] - hb[0])) // 2, 1290), ht, font=_load_font(fonts["sans_bold"], 28), fill=WARM_CREAM)

    return canvas.convert("RGB")


def render_kinetic_reel(
    script: dict,
    jar_image_path: str,
    model_image_path: str,
    voiceover_path: str,
    scene_windows: list[dict],
    word_timings: list[dict],
    total_duration: float,
    output_dir: str,
    music_path: str | None = None,
    stock_images: dict | None = None,
    stock_media: dict | None = None,
    day_number: int = 1,
    fps: int = 30,
) -> dict:
    """Render a 5-scene high-retention Reel MP4 (with real B-roll videos!) + dedicated Explore Cover JPG."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()
    theme = THEMES[(max(1, day_number) - 1) % len(THEMES)]
    accent = theme["accent"]

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    model_img = ImageOps.exif_transpose(Image.open(model_image_path)).convert("RGB")

    # Normalize stock_media dict (accepts either new {"type":..., "path":...} or legacy plain paths)
    media_map = {}
    raw_map = stock_media if stock_media else (stock_images or {})
    for k, v in raw_map.items():
        if isinstance(v, dict):
            media_map[k] = v
        elif isinstance(v, str) and v:
            media_map[k] = {"type": "image", "path": v}

    logo_sm = _prepare_logo(56)
    fk_logo = _prepare_flipkart(220, 72)

    scrim_full_dark = _make_vertical_scrim(
        W, H, theme["scrim"],
        [(0.0, 145), (0.22, 55), (0.46, 85), (0.64, 215), (0.82, 242), (1.0, 250)],
    )
    scrim_split_theme = _make_vertical_scrim(
        W, H, theme["primary"],
        [(0.0, 130), (0.20, 45), (0.36, 95), (0.48, 238), (0.58, 255), (1.0, 255)],
    )
    scrim_model = _make_vertical_scrim(
        W, H, theme["scrim"],
        [(0.0, 135), (0.18, 30), (0.50, 35), (0.64, 215), (0.80, 245), (1.0, 255)],
    )

    f_item_t = _load_font(fonts["sans_bold"], 34)
    f_item_s = _load_font(fonts["sans_medium"], 26)
    f_small = _load_font(fonts["sans_semibold"], 24)
    scenes_data = script["scenes"]

    mp4_path = os.path.join(output_dir, "latest_post.mp4")
    cover_path = os.path.join(output_dir, "latest_post.jpg")
    total_frames = int(math.ceil(total_duration * fps))

    with tempfile.TemporaryDirectory() as tmpdir:
        # Pre-load still images & extract B-roll video frames for Scenes 1–3
        scene_broll: dict[int, list[str]] = {}
        scene_stills: dict[int, Image.Image] = {}
        for s_idx, key in enumerate(("scene1", "scene2", "scene3")):
            info = media_map.get(key) or {}
            mtype = info.get("type", "image")
            mpath = info.get("path")
            sc_dur = scene_windows[s_idx]["duration"] + 0.5
            if mtype == "video" and mpath and os.path.exists(mpath):
                try:
                    vf_dir = os.path.join(tmpdir, f"broll_s{s_idx}")
                    frames = _extract_video_frames(mpath, vf_dir, fps=fps, max_sec=sc_dur, tw=W, th=H)
                    if frames:
                        scene_broll[s_idx] = frames
                        scene_stills[s_idx] = Image.open(frames[min(len(frames) - 1, fps)]).convert("RGB")
                        continue
                except Exception as e:
                    print(f"[reel_engine] B-roll extract failed for {key} ({e}); falling back to still image.")
            if mpath and os.path.exists(mpath):
                try:
                    scene_stills[s_idx] = ImageOps.exif_transpose(Image.open(mpath)).convert("RGB")
                    continue
                except Exception:
                    pass
            scene_stills[s_idx] = jar_img if s_idx == 2 else model_img

        # Build dedicated Explore & Grid Cover JPG (alternate between fresh Scene 1 frame & branded model/jar for grid diversity!)
        if day_number % 3 == 0:
            cover_bg = model_img
        elif day_number % 3 == 2:
            cover_bg = jar_img
        else:
            cover_bg = scene_stills[0]
        cover_img = _render_explore_cover(cover_bg, script, day_number, theme, fonts, logo_sm)
        cover_img.save(cover_path, "JPEG", quality=93)

        def _get_bg(s_idx: int, lt: float, sc_dur: float, tw: int = W, th: int = H, y_bias: float = 0.38) -> Image.Image:
            frames = scene_broll.get(s_idx)
            if frames:
                fidx = min(len(frames) - 1, int(lt * fps) % len(frames))
                im = Image.open(frames[fidx]).convert("RGB")
                if tw != W or th != H:
                    return _crop_cover(im, tw, th, zoom=1.0, y_bias=y_bias)
                return im
            zoom = 1.02 + 0.08 * (lt / max(0.1, sc_dur))
            return _crop_cover(scene_stills[s_idx], tw, th, zoom=zoom, y_bias=y_bias)

        def render_frame(t: float) -> Image.Image:
            sc_idx = len(scene_windows) - 1
            for i, win in enumerate(scene_windows):
                if t < win["end"]:
                    sc_idx = i
                    break
            win = scene_windows[sc_idx]
            lt = max(0.0, t - win["start"])
            sc_dur = max(0.1, win["duration"])
            g_prog = t / max(0.1, total_duration)
            sc = scenes_data[sc_idx]

            # ── SCENE 1: CURIOSITY HOOK (Royalty-free B-roll clip or fresh photo) ──
            if sc_idx == 0:
                bg = _get_bg(0, lt, sc_dur, y_bias=0.35).convert("RGBA")
                bg.alpha_composite(scrim_full_dark, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "HEALTH TIPS"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)

                p1 = _prog(lt, 0.0, 0.25)
                hl1 = sc.get("line1", "DAILY FOOD FACT").upper()
                hl2 = sc.get("line2", "KNOW THE TRUTH.").upper()
                f1 = _fit_font(fonts["sans_bold"], hl1, SAFE_W, 74, 46)
                f2 = _fit_font(fonts["sans_bold"], hl2, SAFE_W - 24, 70, 44)
                y_hl = 900 + int(22 * (1 - p1))
                d.text((SAFE_LEFT, y_hl), hl1, font=f1, fill=WARM_CREAM)

                b2 = d.textbbox((0, 0), hl2, font=f2)
                d.rounded_rectangle((SAFE_LEFT - 10, y_hl + 88, SAFE_LEFT + (b2[2] - b2[0]) + 18, y_hl + 172), radius=12, fill=accent)
                d.text((SAFE_LEFT + 4, y_hl + 96), hl2, font=f2, fill=theme["accent_text"])

                p2 = _prog(lt, 0.25, 0.30)
                if p2 > 0.05:
                    sub_txt = sc.get("save_cue", "The food fact most people overlook")
                    f_sc = _fit_font(fonts["sans_semibold"], sub_txt, SAFE_W, 30, 22)
                    d.text((SAFE_LEFT, y_hl + 206 + int(14 * (1 - p2))), sub_txt, font=f_sc, fill=MUTED_LIGHT)

                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx)
                return bg.convert("RGB")

            # ── SCENE 2: THE PROBLEM FACT (B-roll or photo + crisp red strikethrough) ──
            if sc_idx == 1:
                bg = _get_bg(1, lt, sc_dur, y_bias=0.38).convert("RGBA")
                bg.alpha_composite(scrim_full_dark, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "THE FOOD FACT"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)

                eyebrow_s2 = str(sc.get("eyebrow", "THE HIDDEN FACT")).upper()
                d.text((SAFE_LEFT, 825), eyebrow_s2, font=f_small, fill=accent)

                bad_lbl = sc.get("bad_label", "FRIED CHIPS & NAMKEEN").upper()
                f_bad = _fit_font(fonts["sans_bold"], bad_lbl, SAFE_W, 68, 42)
                d.text((SAFE_LEFT, 870), bad_lbl, font=f_bad, fill=WARM_CREAM)
                ob = d.textbbox((SAFE_LEFT, 870), bad_lbl, font=f_bad)
                sy = (ob[1] + ob[3]) // 2
                strike_p = _prog(lt, 0.22, 0.30)
                if strike_p > 0.02:
                    sx2 = SAFE_LEFT - 6 + int(((ob[2] - ob[0]) + 18) * strike_p)
                    d.rectangle((SAFE_LEFT - 6, sy - 6, sx2, sy + 6), fill=CORAL_RED)

                p_st = _prog(lt, 0.42, 0.30)
                if p_st > 0.05:
                    facts = sc.get("problem_facts", [
                        ("~530 kcal / 100g", "Deep-fried in refined palm oil"),
                        ("Blood Sugar Spike", "Causes evening energy crashes"),
                    ])
                    fy = 980 + int(18 * (1 - p_st))
                    for title, desc in facts[:2]:
                        d.rounded_rectangle((SAFE_LEFT, fy, SAFE_RIGHT, fy + 114), radius=18, fill=(28, 22, 22, 210), outline=(232, 72, 58, 145), width=2)
                        d.text((SAFE_LEFT + 24, fy + 18), f"✕  {title}", font=f_item_t, fill=CORAL_RED)
                        d.text((SAFE_LEFT + 24, fy + 64), desc, font=f_item_s, fill=MUTED_LIGHT)
                        fy += 132

                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx)
                return bg.convert("RGB")

            # ── SCENE 3: SAVEABLE SIDE-BY-SIDE COMPARISON CARD (built for saves & shares!) ──
            if sc_idx == 2:
                bg = Image.new("RGBA", (W, H), theme["primary"] + (255,))
                top_photo = _get_bg(2, lt, sc_dur, tw=W, th=780, y_bias=0.60).convert("RGBA")
                bg.paste(top_photo, (0, 0))
                bg.alpha_composite(scrim_split_theme, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "SIDE-BY-SIDE SWAP"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)

                hl = sc.get("headline", "CHIPS VS ROASTED MAKHANA").upper()
                f_h3 = _fit_font(fonts["sans_bold"], hl, SAFE_W, 50, 32)
                d.text((SAFE_LEFT, 706), hl, font=f_h3, fill=accent)

                # Column geometry inside IG safe zone
                col_lbl_w = 215
                col_gap = 14
                col_w = (SAFE_W - col_lbl_w - col_gap * 2) // 2
                x_bad = SAFE_LEFT + col_lbl_w + col_gap
                x_good = x_bad + col_w + col_gap

                # Header row
                hy = 788
                f_hdr = _load_font(fonts["sans_bold"], 21)
                bad_hdr = str(sc.get("compare_bad_header", "CHIPS / NAMKEEN")).upper()
                d.rounded_rectangle((x_bad, hy, x_bad + col_w, hy + 56), radius=14, fill=(78, 28, 26, 235))
                bh = _fit_font(fonts["sans_bold"], bad_hdr, col_w - 16, 21, 15)
                bb = d.textbbox((0, 0), bad_hdr, font=bh)
                d.text((x_bad + (col_w - (bb[2] - bb[0])) // 2, hy + 16), bad_hdr, font=bh, fill=(255, 195, 188))

                d.rounded_rectangle((x_good, hy, x_good + col_w, hy + 56), radius=14, fill=accent)
                gh_txt = "MAKHANA"
                gb = d.textbbox((0, 0), gh_txt, font=f_hdr)
                d.text((x_good + (col_w - (gb[2] - gb[0])) // 2, hy + 16), gh_txt, font=f_hdr, fill=theme["accent_text"])

                rows = sc.get("compare_rows") or [
                    ["Calories", "~530 kcal", "~347 kcal"],
                    ["Oil", "Palm Oil", "Olive Oil"],
                    ["Protein", "Low (~6g)", "~9.7g Plant"],
                ]
                ry = hy + 72
                f_met = _load_font(fonts["sans_bold"], 28)
                for idx_r, row in enumerate(rows[:3]):
                    rp = _prog(lt, 0.14 + idx_r * 0.24, 0.28)
                    if rp > 0.04:
                        oy = int(20 * (1 - rp))
                        d.rounded_rectangle((SAFE_LEFT, ry + oy, SAFE_RIGHT, ry + oy + 124), radius=18, fill=theme["card_bg"])
                        d.text((SAFE_LEFT + 22, ry + oy + 44), str(row[0]), font=f_met, fill=MUTED_LIGHT)

                        # Bad column
                        d.rounded_rectangle((x_bad, ry + oy + 12, x_bad + col_w, ry + oy + 112), radius=14, fill=(58, 26, 26, 210))
                        bv = str(row[1])
                        fbv = _fit_font(fonts["sans_semibold"], bv, col_w - 20, 26, 18)
                        bvb = d.textbbox((0, 0), bv, font=fbv)
                        d.text((x_bad + (col_w - (bvb[2] - bvb[0])) // 2, ry + oy + 46), bv, font=fbv, fill=(255, 175, 165))

                        # Good column (highlighted)
                        d.rounded_rectangle((x_good, ry + oy + 12, x_good + col_w, ry + oy + 112), radius=14, fill=(28, 76, 52, 235), outline=accent, width=2)
                        gv = str(row[2])
                        fgv = _fit_font(fonts["sans_bold"], gv, col_w - 20, 27, 18)
                        gvb = d.textbbox((0, 0), gv, font=fgv)
                        d.text((x_good + (col_w - (gvb[2] - gvb[0])) // 2, ry + oy + 46), gv, font=fgv, fill=WARM_CREAM)
                    ry += 140

                sp_txt = sc.get("save_prompt", "Save & share with your chai partner")
                f_sp = _fit_font(fonts["sans_semibold"], sp_txt, SAFE_W, 26, 20)
                spb = d.textbbox((0, 0), sp_txt, font=f_sp)
                d.text((SAFE_LEFT + (SAFE_W - (spb[2] - spb[0])) // 2, ry + 8), sp_txt, font=f_sp, fill=accent)

                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx)
                return bg.convert("RGB")

            # ── SCENE 4: BRAND INTEGRATION (Full-bleed real model photo) ──
            if sc_idx == 3:
                zoom = 1.0 + 0.06 * (lt / sc_dur)
                bg = _crop_cover(model_img, W, H, zoom=zoom, y_bias=0.18).convert("RGBA")
                bg.alpha_composite(scrim_model, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "MITHILA KE RASOI SE"), day_number, g_prog, fonts, theme, show_logo=logo_sm)
                d = ImageDraw.Draw(bg)

                p1 = _prog(lt, 0.15, 0.45)
                by = 1040 + int(28 * (1 - p1))
                brand_hl = sc.get("brand_headline", "Yummy Mithila Roasted Makhana")
                f_bh = _fit_font(fonts["sans_bold"], brand_hl, SAFE_W, 50, 34)
                d.text((SAFE_LEFT, by), brand_hl, font=f_bh, fill=WARM_CREAM)

                badges = sc.get("badges", ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"])[:3]
                bx = SAFE_LEFT
                by_p = by + 76
                f_b = _load_font(fonts["sans_semibold"], 24)
                for btxt in badges:
                    bb = d.textbbox((0, 0), btxt, font=f_b)
                    bw = (bb[2] - bb[0]) + 34
                    if bx + bw > SAFE_RIGHT:
                        bx = SAFE_LEFT
                        by_p += 54
                    d.rounded_rectangle((bx, by_p, bx + bw, by_p + 44), radius=22, fill=WARM_CREAM + (240,))
                    d.text((bx + 17, by_p + 9), btxt, font=f_b, fill=CHARCOAL)
                    bx += bw + 14

                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx)
                return bg.convert("RGB")

            # ── SCENE 5: COMMENT-FIRST AUTO-DM CTA (alternates with Flipkart mockup to boost comments & completion!) ──
            bg = Image.new("RGBA", (W, H), theme["primary"] + (255,))
            bg.alpha_composite(_make_vertical_scrim(W, H, (10, 12, 12), [(0.0, 28), (0.6, 120), (1.0, 235)]), (0, 0))
            if day_number % 2 == 0:
                _draw_safe_top_bar(bg, "GET DIRECT LINK", day_number, g_prog, fonts, theme, show_logo=logo_sm)
                d = ImageDraw.Draw(bg)
                jw_c, jh_c = 440, 560
                j_crop = _crop_cover(jar_img, jw_c, jh_c, zoom=1.02, y_bias=0.42).convert("RGBA")
                jx = SAFE_LEFT + (SAFE_W - jw_c) // 2
                jy = 370
                bg.paste(j_crop, (jx, jy), _rounded_mask(jw_c, jh_c, 34))
                d = ImageDraw.Draw(bg)

                c_lbl = 'COMMENT "MAKHANA"'
                f_cl = _fit_font(fonts["sans_bold"], c_lbl, SAFE_W - 40, 58, 36)
                cb = d.textbbox((0, 0), c_lbl, font=f_cl)
                cw = (cb[2] - cb[0]) + 64
                cx = SAFE_LEFT + (SAFE_W - cw) // 2
                cy_btn = 980
                d.rounded_rectangle((cx, cy_btn, cx + cw, cy_btn + 96), radius=48, fill=accent)
                d.text((cx + 32, cy_btn + 18), c_lbl, font=f_cl, fill=theme["accent_text"])

                sub_dm = "We'll DM you all 4 direct Flipkart links instantly!"
                f_sdm = _fit_font(fonts["sans_semibold"], sub_dm, SAFE_W, 30, 22)
                sdb = d.textbbox((0, 0), sub_dm, font=f_sdm)
                d.text((SAFE_LEFT + (SAFE_W - (sdb[2] - sdb[0])) // 2, 1106), sub_dm, font=f_sdm, fill=WARM_CREAM)

                q_txt = sc.get("comment_cta", "Minty Salted or Fiery Peri?")
                f_q = _fit_font(fonts["sans_bold"], q_txt, SAFE_W, 30, 22)
                qb = d.textbbox((0, 0), q_txt, font=f_q)
                d.text((SAFE_LEFT + (SAFE_W - (qb[2] - qb[0])) // 2, 1172), q_txt, font=f_q, fill=accent)

                f_sub_cta = "Send this to your 5 PM chai partner"
                f_sc = _fit_font(fonts["sans_medium"], f_sub_cta, SAFE_W, 25, 20)
                sb = d.textbbox((0, 0), f_sub_cta, font=f_sc)
                d.text((SAFE_LEFT + (SAFE_W - (sb[2] - sb[0])) // 2, 1236), f_sub_cta, font=f_sc, fill=MUTED_LIGHT)
            else:
                _draw_safe_top_bar(bg, "ORDER ON FLIPKART", day_number, g_prog, fonts, theme, show_logo=logo_sm)
                _draw_flipkart_phone_mockup(bg, lt, jar_img, fk_logo, fonts)
                d = ImageDraw.Draw(bg)
                q_txt = 'Comment "MAKHANA" for direct link in DM!'
                f_q = _fit_font(fonts["sans_bold"], q_txt, SAFE_W, 30, 22)
                qb = d.textbbox((0, 0), q_txt, font=f_q)
                d.text((SAFE_LEFT + (SAFE_W - (qb[2] - qb[0])) // 2, 1248), q_txt, font=f_q, fill=accent)

                f_sub_cta = "Share this with someone who needs this swap"
                f_sc = _fit_font(fonts["sans_medium"], f_sub_cta, SAFE_W, 25, 20)
                sb = d.textbbox((0, 0), f_sub_cta, font=f_sc)
                d.text((SAFE_LEFT + (SAFE_W - (sb[2] - sb[0])) // 2, 1296), f_sub_cta, font=f_sc, fill=MUTED_LIGHT)

            _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx)
            return bg.convert("RGB")

        for idx in range(total_frames):
            t = idx / fps
            render_frame(t).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        if music_path and os.path.exists(music_path):
            fade_out = max(0.5, total_duration - 1.2)
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.16,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.2[bg];"
                f"[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{total_duration:.2f}",
                "-filter_complex", filter_audio,
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-t", f"{total_duration:.2f}",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    return {
        "jpg_path": cover_path,
        "mp4_path": mp4_path,
        "duration": total_duration,
        "theme": theme["name"],
    }
