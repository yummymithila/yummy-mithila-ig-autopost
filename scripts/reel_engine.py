"""
Instagram-Safe, Natural Editorial Reel Engine (v2) for Yummy Mithila.
- Strict Instagram Reels Safe-Zone compliance:
  * Top clear: 0..250px (IG camera/header)
  * Bottom clear: 1500..1920px (IG caption/audio/nav)
  * Right clear: 910..1080px (IG like/comment/share buttons)
- Authentic full-bleed real photography with seamless gradient scrims (zero clunky AI-like boxes)
- Starts with contextual free stock photos (NOT product images) + Save/Share health-tip hook
- Scene 4 seamlessly blends real model photo + brand trust cues
- Scene 5 features a realistic Flipkart app smartphone mockup live-typing "Yummy Mithila"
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

# Natural Editorial Palette
DARK_BG = (16, 17, 16)
DEEP_FOREST = (15, 36, 27)
WARM_CREAM = (250, 247, 240)
SOFT_YELLOW = (248, 212, 72)
CORAL_RED = (232, 72, 58)
CHARCOAL = (22, 22, 22)
MUTED_LIGHT = (205, 210, 204)
FK_BLUE = (40, 116, 240)
FK_YELLOW = (255, 229, 0)
FK_GREEN = (38, 165, 65)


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
    """Create a smooth vertical RGBA gradient scrim (list of (y_fraction, alpha_0_255))."""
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
    scene_num: int,
    total_scenes: int,
    global_prog: float,
    fonts: dict,
    show_logo: Image.Image | None = None,
):
    """Draw minimal progress bar at y=0 and safe-zone pill at y=265 (below IG top UI)."""
    d = ImageDraw.Draw(canvas)
    # Subtle 7px progress bar at top edge
    d.rectangle((0, 0, int(W * max(0.02, min(1.0, global_prog))), 7), fill=SOFT_YELLOW)

    f_tag = _load_font(fonts["sans_bold"], 25)
    f_step = _load_font(fonts["sans_semibold"], 24)

    x = SAFE_LEFT
    y = SAFE_TOP
    if show_logo:
        d.ellipse((x - 4, y - 4, x + show_logo.width + 4, y + show_logo.height + 4), fill=WARM_CREAM + (245,))
        canvas.alpha_composite(show_logo, (x, y))
        x += show_logo.width + 16

    tag_up = tag.upper()
    tb = d.textbbox((0, 0), tag_up, font=f_tag)
    pw = (tb[2] - tb[0]) + 34
    ph = 48
    d.rounded_rectangle((x, y + 4, x + pw, y + 4 + ph), radius=24, fill=(18, 20, 19, 185), outline=(255, 255, 255, 65), width=2)
    d.text((x + 17, y + 14), tag_up, font=f_tag, fill=SOFT_YELLOW)

    step_txt = f"0{scene_num}/0{total_scenes}"
    sb = d.textbbox((0, 0), step_txt, font=f_step)
    d.text((SAFE_RIGHT - (sb[2] - sb[0]), y + 15), step_txt, font=f_step, fill=(235, 235, 230, 215))


def _draw_safe_karaoke(canvas: Image.Image, t: float, words: list[dict], fonts: dict, sc_idx: int | None = None):
    """Draw clean, natural karaoke subtitles strictly inside the Instagram safe zone, scoped per scene."""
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
    # Center inside SAFE_LEFT..SAFE_RIGHT (not full 1080) so IG right buttons never cover subtitles
    x = SAFE_LEFT + (SAFE_W - total_w) // 2
    y = 1372

    # Soft translucent subtitle pill backdrop for guaranteed readability on any photo
    pad_x, pad_y = 22, 14
    max_h = max(wh for _, _, wh in word_widths)
    d.rounded_rectangle(
        (x - pad_x, y - pad_y, x + total_w + pad_x, y + max_h + pad_y + 6),
        radius=18,
        fill=(14, 15, 14, 180),
    )

    for item, ww, wh in word_widths:
        is_spoken = item["start"] <= t <= item["end"] + 0.08
        already_spoken = t > item["end"] + 0.08
        if is_spoken:
            d.rounded_rectangle((x - 9, y - 6, x + ww + 9, y + wh + 10), radius=10, fill=SOFT_YELLOW)
            d.text((x, y), item["word"], font=f_sub, fill=CHARCOAL)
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
    product_title: str = "Yummy Mithila Roasted Makhana",
    product_sub: str = "Minty Salted • Olive Oil Roasted • 90g",
):
    """Draw a photorealistic iPhone 16 Pro mockup inside the IG safe zone searching 'Yummy Mithila' on Flipkart."""
    pw, ph = 646, 886
    pad_x = 12  # room for left/right physical iPhone buttons
    px = SAFE_LEFT + (SAFE_W - (pw + pad_x * 2)) // 2
    py = 332

    phone = Image.new("RGBA", (pw + pad_x * 2, ph + 16), (0, 0, 0, 0))
    pd = ImageDraw.Draw(phone)

    # Soft ambient drop shadow behind iPhone
    pd.rounded_rectangle((pad_x + 8, 12, pad_x + pw + 4, ph + 12), radius=64, fill=(0, 0, 0, 125))

    # Physical iPhone titanium side buttons (Action + Volume Up/Down on left, Power on right)
    btn_col = (128, 134, 144, 255)
    pd.rounded_rectangle((pad_x - 6, 148, pad_x + 2, 188), radius=3, fill=btn_col)   # Action button
    pd.rounded_rectangle((pad_x - 6, 212, pad_x + 2, 282), radius=3, fill=btn_col)   # Volume Up
    pd.rounded_rectangle((pad_x - 6, 298, pad_x + 2, 368), radius=3, fill=btn_col)   # Volume Down
    pd.rounded_rectangle((pad_x + pw - 2, 232, pad_x + pw + 6, 336), radius=3, fill=btn_col)  # Power button

    # Outer brushed titanium iPhone frame + inner obsidian glass bezel
    pd.rounded_rectangle((pad_x, 0, pad_x + pw - 1, ph - 1), radius=62, fill=(44, 47, 53, 255), outline=(145, 150, 160, 255), width=4)
    pd.rounded_rectangle((pad_x + 5, 5, pad_x + pw - 6, ph - 6), radius=57, fill=(14, 15, 17, 255), outline=(72, 76, 84, 255), width=2)

    scr_m = 16
    sw, sh = pw - scr_m * 2, ph - scr_m * 2

    screen = Image.new("RGBA", (sw, sh), (242, 244, 248, 255))
    sd = ImageDraw.Draw(screen)

    # Flipkart Blue Header
    sd.rectangle((0, 0, sw, 176), fill=FK_BLUE)

    # Authentic iOS Status Bar (9:41 + Dynamic Island with lens gleam + 4-bar signal + battery icon)
    f_stat = _load_font(fonts["sans_bold"], 21)
    sd.text((34, 18), "9:41", font=f_stat, fill=(255, 255, 255))

    # Dynamic Island pill + subtle front camera lens glint
    di_x0, di_y0, di_x1, di_y1 = sw // 2 - 68, 12, sw // 2 + 68, 42
    sd.rounded_rectangle((di_x0, di_y0, di_x1, di_y1), radius=15, fill=(10, 11, 13))
    sd.ellipse((di_x1 - 26, di_y0 + 7, di_x1 - 10, di_y0 + 23), fill=(26, 36, 54), outline=(45, 58, 82), width=1)
    sd.ellipse((di_x1 - 21, di_y0 + 11, di_x1 - 16, di_y0 + 16), fill=(90, 125, 185))

    # iOS 4-bar Cellular Signal icon
    sig_x = sw - 122
    for bi, bh in enumerate([6, 9, 13, 17]):
        bx = sig_x + bi * 7
        sd.rounded_rectangle((bx, 35 - bh, bx + 4, 35), radius=1, fill=(255, 255, 255))
    sd.text((sw - 90, 18), "5G", font=_load_font(fonts["sans_bold"], 18), fill=(255, 255, 255))
    # iOS Battery icon
    bat_x, bat_y = sw - 58, 20
    sd.rounded_rectangle((bat_x, bat_y, bat_x + 30, bat_y + 15), radius=4, outline=(255, 255, 255), width=2)
    sd.rounded_rectangle((bat_x + 3, bat_y + 3, bat_x + 25, bat_y + 12), radius=2, fill=(76, 217, 100))
    sd.rectangle((bat_x + 31, bat_y + 5, bat_x + 33, bat_y + 10), fill=(255, 255, 255))

    # Official Flipkart logo in blue header (on crisp white mini badge)
    if fk_logo:
        fk_sm = fk_logo.copy()
        fk_sm.thumbnail((156, 48), Image.Resampling.LANCZOS)
        sd.rounded_rectangle((24, 52, 24 + fk_sm.width + 22, 52 + fk_sm.height + 12), radius=10, fill=(255, 255, 255))
        screen.alpha_composite(fk_sm, (35, 58))
    else:
        sd.text((28, 58), "Flipkart", font=_load_font(fonts["sans_bold"], 32), fill=FK_YELLOW)

    # Search Bar with live character-by-character typing of "Yummy Mithila"
    sb_y = 112
    sd.rounded_rectangle((22, sb_y, sw - 22, sb_y + 48), radius=10, fill=(255, 255, 255))
    # Simple magnifying glass icon
    sd.ellipse((38, sb_y + 13, 56, sb_y + 31), outline=(110, 116, 126), width=3)
    sd.line([(53, sb_y + 28), (61, sb_y + 36)], fill=(110, 116, 126), width=3)

    query_full = "Yummy Mithila"
    chars = int(min(len(query_full), max(0, (lt - 0.05) * 26)))
    typed = query_full[:chars]
    cursor_on = (int(lt * 6) % 2 == 0) and chars < len(query_full)
    f_search = _load_font(fonts["sans_semibold"], 24)
    sd.text((74, sb_y + 11), typed + ("|" if cursor_on else ""), font=f_search, fill=CHARCOAL)

    # Search Results label (appears fast at 0.55s for crisp ~4s finale)
    p_res = _prog(lt, 0.55, 0.35)
    if p_res > 0.04:
        ry = 192 + int(40 * (1 - p_res))
        f_meta = _load_font(fonts["sans_medium"], 20)
        sd.text((26, ry), "Showing results for 'Yummy Mithila'", font=f_meta, fill=(95, 102, 112))

        # Product Result Card #1 (Hero Jar)
        cy = ry + 34
        ch = 356
        sd.rounded_rectangle((20, cy, sw - 20, cy + ch), radius=18, fill=(255, 255, 255), outline=(224, 228, 234), width=2)

        # Product Jar thumbnail on left of card
        jw, jh = 200, 260
        j_crop = _crop_cover(jar_img, jw, jh, zoom=1.05).convert("RGBA")
        j_card = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
        j_card.paste(j_crop, (0, 0), _rounded_mask(jw, jh, 14))
        screen.alpha_composite(j_card, (36, cy + 20))

        # Product details on right of card
        tx = 252
        f_pt = _load_font(fonts["sans_bold"], 24)
        f_ps = _load_font(fonts["sans_medium"], 19)
        sd.text((tx, cy + 24), "Yummy Mithila", font=f_pt, fill=CHARCOAL)
        sd.text((tx, cy + 54), "Roasted Makhana", font=f_pt, fill=CHARCOAL)
        sd.text((tx, cy + 92), "100% Homemade", font=f_ps, fill=(95, 102, 112))
        sd.text((tx, cy + 118), "Olive Oil Roasted • 90g", font=f_ps, fill=(95, 102, 112))

        # Rating badge
        sd.rounded_rectangle((tx, cy + 154, tx + 86, cy + 186), radius=6, fill=FK_GREEN)
        sd.text((tx + 12, cy + 160), "4.8 ★", font=_load_font(fonts["sans_bold"], 19), fill=(255, 255, 255))
        sd.text((tx + 96, cy + 160), "Verified", font=f_ps, fill=(95, 102, 112))

        # Price
        sd.text((tx, cy + 204), "₹238", font=_load_font(fonts["sans_bold"], 32), fill=CHARCOAL)
        sd.text((tx + 92, cy + 214), "Free Delivery", font=_load_font(fonts["sans_semibold"], 18), fill=FK_GREEN)

        # Flipkart Yellow Buy Now CTA Button with subtle pulse
        pulse = 1.0 + 0.025 * math.sin(lt * 7.0)
        by = cy + 292
        btn_h = int(48 * pulse)
        sd.rounded_rectangle((36, by, sw - 36, by + btn_h), radius=10, fill=FK_YELLOW)
        bt = "BUY NOW ON FLIPKART"
        f_btn = _load_font(fonts["sans_bold"], 22)
        bb = sd.textbbox((0, 0), bt, font=f_btn)
        sd.text(((sw - (bb[2] - bb[0])) // 2, by + 12), bt, font=f_btn, fill=CHARCOAL)

        # Secondary flavour chips peeking below card (makes app screen feel 100% real!)
        fy = cy + ch + 20
        sd.rounded_rectangle((20, fy, sw - 20, fy + 152), radius=18, fill=(255, 255, 255), outline=(224, 228, 234), width=2)
        sd.text((38, fy + 18), "Popular Flavours by Yummy Mithila", font=_load_font(fonts["sans_bold"], 21), fill=CHARCOAL)
        flavours = ["Minty Salted", "Cream & Onion", "Fiery Peri", "Tomato Twist"]
        fx, fy_p = 38, fy + 58
        f_fl = _load_font(fonts["sans_semibold"], 18)
        for i_f, fl in enumerate(flavours):
            fb = sd.textbbox((0, 0), fl, font=f_fl)
            fw = (fb[2] - fb[0]) + 28
            if fx + fw > sw - 34:
                fx = 38
                fy_p += 42
            sd.rounded_rectangle((fx, fy_p, fx + fw, fy_p + 34), radius=17, fill=(238, 244, 255), outline=(196, 214, 248), width=1)
            sd.text((fx + 14, fy_p + 7), fl, font=f_fl, fill=FK_BLUE)
            fx += fw + 12

    # Authentic iOS Home Indicator pill at bottom of screen
    sd.rounded_rectangle((sw // 2 - 78, sh - 16, sw // 2 + 78, sh - 10), radius=3, fill=(32, 34, 38, 195))

    # Mask screen into iPhone bezel
    phone.paste(screen, (pad_x + scr_m, scr_m), _rounded_mask(sw, sh, 46))
    canvas.alpha_composite(phone, (px, py))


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
    fps: int = 30,
) -> dict:
    """Render a full 5-scene Instagram-safe editorial Reel MP4 + static cover JPG."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()
    stock_images = stock_images or {}

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    model_img = ImageOps.exif_transpose(Image.open(model_image_path)).convert("RGB")

    def _load_stock(key: str, fallback: Image.Image) -> Image.Image:
        p = stock_images.get(key)
        if p and os.path.exists(p):
            try:
                return ImageOps.exif_transpose(Image.open(p)).convert("RGB")
            except Exception:
                pass
        return fallback

    s1_img = _load_stock("scene1", jar_img)
    s2_img = _load_stock("scene2", jar_img)
    s3_img = _load_stock("scene3", jar_img)

    logo_sm = _prepare_logo(56)
    fk_logo = _prepare_flipkart(220, 72)

    # Pre-built smooth gradient scrims for authentic human-edited visual balance
    scrim_full_dark = _make_vertical_scrim(W, H, (14, 15, 14), [(0.0, 145), (0.22, 60), (0.46, 85), (0.64, 215), (0.82, 242), (1.0, 250)])
    scrim_split_forest = _make_vertical_scrim(W, H, DEEP_FOREST, [(0.0, 130), (0.20, 45), (0.36, 95), (0.48, 238), (0.58, 255), (1.0, 255)])
    scrim_model = _make_vertical_scrim(W, H, (16, 18, 16), [(0.0, 135), (0.18, 30), (0.50, 35), (0.64, 215), (0.80, 245), (1.0, 255)])

    f_eyebrow = _load_font(fonts["sans_bold"], 26)
    f_sub = _load_font(fonts["sans_medium"], 31)
    f_mid = _load_font(fonts["sans_bold"], 40)
    f_item_t = _load_font(fonts["sans_bold"], 34)
    f_item_s = _load_font(fonts["sans_medium"], 26)
    f_small = _load_font(fonts["sans_semibold"], 24)

    scenes_data = script["scenes"]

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

        # ── SCENE 1: RELATABLE HEALTH HOOK + SAVE/SHARE TRIGGER (Contextual Stock Photo, NO Product!) ──
        if sc_idx == 0:
            zoom = 1.02 + 0.08 * (lt / sc_dur)
            bg = _crop_cover(s1_img, W, H, zoom=zoom, y_bias=0.35).convert("RGBA")
            bg.alpha_composite(scrim_full_dark, (0, 0))
            _draw_safe_top_bar(bg, sc.get("tag", "SAVE THIS • 5 PM HEALTH TIP"), 1, 5, g_prog, fonts)
            d = ImageDraw.Draw(bg)

            # Instant-pop 0.22s Scene 1 hook so viewers lock in before the 3-second swipe mark
            p1 = _prog(lt, 0.0, 0.22)
            hl1 = sc.get("line1", "SHAAM KI BHOOKH?").upper()
            hl2 = sc.get("line2", "YE GALTI MAT KARO.").upper()
            f1 = _fit_font(fonts["sans_bold"], hl1, SAFE_W, 74, 46)
            f2 = _fit_font(fonts["sans_bold"], hl2, SAFE_W - 24, 70, 44)
            y_hl = 900 + int(20 * (1 - p1))
            d.text((SAFE_LEFT, y_hl), hl1, font=f1, fill=WARM_CREAM)

            b2 = d.textbbox((0, 0), hl2, font=f2)
            d.rounded_rectangle((SAFE_LEFT - 10, y_hl + 88, SAFE_LEFT + (b2[2] - b2[0]) + 18, y_hl + 172), radius=12, fill=SOFT_YELLOW)
            d.text((SAFE_LEFT + 4, y_hl + 96), hl2, font=f2, fill=CHARCOAL)

            p2 = _prog(lt, 0.20, 0.28)
            if p2 > 0.05:
                sub_txt = sc.get("save_cue", "Save & share with your 5 PM chai partner")
                f_sc = _fit_font(fonts["sans_semibold"], sub_txt, SAFE_W, 30, 22)
                d.text((SAFE_LEFT, y_hl + 206 + int(14 * (1 - p2))), f"SAVE  •  {sub_txt}", font=f_sc, fill=MUTED_LIGHT)

            _draw_safe_karaoke(bg, t, word_timings, fonts, sc_idx)
            return bg.convert("RGB")

        # ── SCENE 2: THE PROBLEM (Real Fried Chips Photo + Seamless Scrim + Fast Red Strikethrough) ──
        if sc_idx == 1:
            zoom = 1.04 + 0.09 * (lt / sc_dur)
            bg = _crop_cover(s2_img, W, H, zoom=zoom, y_bias=0.38).convert("RGBA")
            bg.alpha_composite(scrim_full_dark, (0, 0))
            _draw_safe_top_bar(bg, sc.get("tag", "THE 5 PM MISTAKE"), 2, 5, g_prog, fonts)
            d = ImageDraw.Draw(bg)

            eyebrow_s2 = str(sc.get("eyebrow", "THE HIDDEN FOOD FACT")).upper()
            d.text((SAFE_LEFT, 825), eyebrow_s2, font=f_small, fill=SOFT_YELLOW)

            bad_lbl = sc.get("bad_label", "FRIED CHIPS & NAMKEEN").upper()
            f_bad = _fit_font(fonts["sans_bold"], bad_lbl, SAFE_W, 68, 42)
            d.text((SAFE_LEFT, 870), bad_lbl, font=f_bad, fill=WARM_CREAM)
            ob = d.textbbox((SAFE_LEFT, 870), bad_lbl, font=f_bad)
            sy = (ob[1] + ob[3]) // 2
            strike_p = _prog(lt, 0.20, 0.30)
            if strike_p > 0.02:
                sx2 = SAFE_LEFT - 6 + int(((ob[2] - ob[0]) + 18) * strike_p)
                d.rectangle((SAFE_LEFT - 6, sy - 6, sx2, sy + 6), fill=CORAL_RED)

            # Two clean translucent stat pills (appear quickly at 0.40s)
            p_st = _prog(lt, 0.40, 0.30)
            if p_st > 0.05:
                facts = sc.get("problem_facts", [
                    ("~530 kcal / 100g", "Deep-fried in refined palm oil"),
                    ("Blood Sugar Spike", "Causes evening lethargy & cravings"),
                ])
                fy = 980 + int(18 * (1 - p_st))
                for title, desc in facts[:2]:
                    d.rounded_rectangle((SAFE_LEFT, fy, SAFE_RIGHT, fy + 114), radius=18, fill=(28, 22, 22, 205), outline=(232, 72, 58, 130), width=2)
                    d.text((SAFE_LEFT + 24, fy + 18), f"✕  {title}", font=f_item_t, fill=CORAL_RED)
                    d.text((SAFE_LEFT + 24, fy + 64), desc, font=f_item_s, fill=MUTED_LIGHT)
                    fy += 132

            _draw_safe_karaoke(bg, t, word_timings, fonts, sc_idx)
            return bg.convert("RGB")

        # ── SCENE 3: SEARCHABLE HEALTH TIP (Seamless Split-Bleed Roasted Makhana + 3 Save-Worthy Points) ──
        if sc_idx == 2:
            zoom = 1.02 + 0.09 * (lt / sc_dur)
            bg = Image.new("RGBA", (W, H), DEEP_FOREST + (255,))
            top_photo = _crop_cover(s3_img, W, 920, zoom=zoom, y_bias=0.72).convert("RGBA")
            bg.paste(top_photo, (0, 0))
            bg.alpha_composite(scrim_split_forest, (0, 0))
            _draw_safe_top_bar(bg, sc.get("tag", "SMART 5 PM SWAP"), 3, 5, g_prog, fonts)
            d = ImageDraw.Draw(bg)

            hl = sc.get("headline", "WHY ROASTED MAKHANA WINS").upper()
            f_h3 = _fit_font(fonts["sans_bold"], hl, SAFE_W, 52, 34)
            d.text((SAFE_LEFT, 748), hl, font=f_h3, fill=SOFT_YELLOW)

            tips = sc.get("tips", [
                ("Low Glycemic Index", "Steady energy without sugar crashes"),
                ("High Plant Protein & Fiber", "Keeps you full & light till dinner"),
                ("~347 kcal vs 530 kcal", "Lighter on your stomach & waistline"),
            ])
            ty = 838
            for idx_t, (t_head, t_desc) in enumerate(tips[:3]):
                tp = _prog(lt, 0.12 + idx_t * 0.28, 0.30)
                if tp > 0.04:
                    oy = int(24 * (1 - tp))
                    # Subtle left emerald accent bar instead of heavy frame
                    d.rounded_rectangle((SAFE_LEFT, ty + oy, SAFE_RIGHT, ty + oy + 126), radius=18, fill=(24, 52, 40, 220))
                    d.rounded_rectangle((SAFE_LEFT, ty + oy + 16, SAFE_LEFT + 8, ty + oy + 110), radius=4, fill=SOFT_YELLOW)
                    d.text((SAFE_LEFT + 28, ty + oy + 18), f"✓  {t_head}", font=f_item_t, fill=WARM_CREAM)
                    d.text((SAFE_LEFT + 28, ty + oy + 68), t_desc, font=f_item_s, fill=MUTED_LIGHT)
                ty += 146

            _draw_safe_karaoke(bg, t, word_timings, fonts, sc_idx)
            return bg.convert("RGB")

        # ── SCENE 4: NATURAL BRAND REVEAL (Full-Bleed Real Model Photo, Seamless Editorial Scrim) ──
        if sc_idx == 3:
            zoom = 1.0 + 0.06 * (lt / sc_dur)
            bg = _crop_cover(model_img, W, H, zoom=zoom, y_bias=0.18).convert("RGBA")
            bg.alpha_composite(scrim_model, (0, 0))
            _draw_safe_top_bar(bg, sc.get("tag", "MITHILA KE RASOI SE"), 4, 5, g_prog, fonts, show_logo=logo_sm)
            d = ImageDraw.Draw(bg)

            p1 = _prog(lt, 0.15, 0.45)
            by = 1040 + int(28 * (1 - p1))
            brand_hl = sc.get("brand_headline", "Yummy Mithila Roasted Makhana")
            f_bh = _fit_font(fonts["sans_bold"], brand_hl, SAFE_W, 50, 34)
            d.text((SAFE_LEFT, by), brand_hl, font=f_bh, fill=WARM_CREAM)

            # 3 crisp inline trust badges (balanced horizontal row)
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
                d.rounded_rectangle((bx, by_p, bx + bw, by_p + 44), radius=22, fill=(250, 247, 240, 235))
                d.text((bx + 17, by_p + 9), btxt, font=f_b, fill=CHARCOAL)
                bx += bw + 14

            _draw_safe_karaoke(bg, t, word_timings, fonts, sc_idx)
            return bg.convert("RGB")

        # ── SCENE 5: INTERACTIVE FLIPKART MOBILE MOCKUP + COMMENT/SHARE ENGAGEMENT CTA ──
        bg = Image.new("RGBA", (W, H), DEEP_FOREST + (255,))
        # Subtle dark gradient from bottom
        bg.alpha_composite(_make_vertical_scrim(W, H, (10, 14, 12), [(0.0, 30), (0.6, 120), (1.0, 235)]), (0, 0))
        _draw_safe_top_bar(bg, "ORDER ON FLIPKART", 5, 5, g_prog, fonts, show_logo=logo_sm)

        _draw_flipkart_phone_mockup(bg, lt, jar_img, fk_logo, fonts)

        d = ImageDraw.Draw(bg)
        q_txt = sc.get("comment_cta", "Comment your favourite flavour • Share with a friend")
        f_q = _fit_font(fonts["sans_bold"], q_txt, SAFE_W, 30, 22)
        qb = d.textbbox((0, 0), q_txt, font=f_q)
        d.text((SAFE_LEFT + (SAFE_W - (qb[2] - qb[0])) // 2, 1248), q_txt, font=f_q, fill=SOFT_YELLOW)

        f_sub_cta = "Follow @yummymithila for daily healthy snack tips"
        f_sc = _fit_font(fonts["sans_medium"], f_sub_cta, SAFE_W, 25, 20)
        sb = d.textbbox((0, 0), f_sub_cta, font=f_sc)
        d.text((SAFE_LEFT + (SAFE_W - (sb[2] - sb[0])) // 2, 1296), f_sub_cta, font=f_sc, fill=MUTED_LIGHT)

        _draw_safe_karaoke(bg, t, word_timings, fonts, sc_idx)
        return bg.convert("RGB")

    # Save crisp cover frame (Scene 1 fully revealed)
    cover_path = os.path.join(output_dir, "latest_post.jpg")
    render_frame(min(1.5, scene_windows[0]["end"] - 0.1)).save(cover_path, "JPEG", quality=93)

    mp4_path = os.path.join(output_dir, "latest_post.mp4")
    total_frames = int(math.ceil(total_duration * fps))

    with tempfile.TemporaryDirectory() as tmpdir:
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

    return {"jpg_path": cover_path, "mp4_path": mp4_path, "duration": total_duration}
