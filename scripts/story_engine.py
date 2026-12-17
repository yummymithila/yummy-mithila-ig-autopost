"""
Distinct 20-Second Morning Wellness Instagram Story Engine for Yummy Mithila.
Intentionally different from the dark cinematic Reels:
- Bright, sunlit warm-ivory & sage-botanical morning aesthetic (#F7F3EA)
- Native Instagram Story language: interactive-style Poll card, tilted Polaroid sticker drops,
  editorial serif habit note, and Instagram Link-Sticker style Flipkart CTA
- Strict Instagram Stories Safe-Zone compliance:
  * Top clear: 0..255px (profile avatar, handle, story progress dashes)
  * Bottom clear: 1580..1920px (Send message, heart, share bar)
  * Side margins: 72px left & right
- Topic-matched instrumental music only (no voiceover — crisp, breezy 11 AM Story vibe)
- Strictly ZERO AI watermarks
"""
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from ensure_fonts import ensure_fonts

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")
FLIPKART_PATH = os.path.join(ROOT, "assets", "brand", "flipkart_logo.png")

W, H = 1080, 1920

# Instagram Stories Safe Zone
SAFE_TOP = 260
SAFE_BOTTOM = 1560
SAFE_LEFT = 72
SAFE_RIGHT = W - 72
SAFE_W = SAFE_RIGHT - SAFE_LEFT  # 936px

# Bright Sunlit Morning Palette (completely distinct from dark cinematic Reels)
IVORY_BG = (247, 243, 234)
WARM_SAND = (237, 230, 216)
SAGE_DEEP = (34, 82, 58)
SAGE_SOFT = (224, 237, 229)
TERRACOTTA = (206, 98, 48)
MUSTARD = (232, 178, 42)
INK = (32, 30, 27)
MUTED_INK = (106, 100, 92)
WHITE = (255, 255, 255)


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


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_w: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        bb = draw.textbbox((0, 0), test, font=font)
        if (bb[2] - bb[0]) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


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


def _make_morning_canvas() -> Image.Image:
    """Warm sunlit ivory paper background with subtle organic sage & sand accents."""
    bg = Image.new("RGBA", (W, H), IVORY_BG + (255,))
    d = ImageDraw.Draw(bg)
    # Soft organic morning blobs (purely subtle background warmth, never intrusive)
    d.ellipse((-180, -140, 520, 520), fill=SAGE_SOFT + (150,))
    d.ellipse((640, 1280, 1280, 1980), fill=WARM_SAND + (190,))
    d.ellipse((720, 120, 1180, 580), fill=(246, 232, 206, 130))
    return bg


def _make_polaroid(img: Image.Image, pw: int, ph: int, caption: str, font: ImageFont.FreeTypeFont, angle: float = 0.0, zoom: float = 1.0, y_bias: float = 0.45) -> Image.Image:
    """Create a realistic Polaroid sticker drop with soft shadow."""
    pad = 22
    bot = 74
    fw, fh = pw + pad * 2, ph + pad + bot
    card = Image.new("RGBA", (fw + 40, fh + 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    # Soft drop shadow
    shadow = Image.new("RGBA", (fw + 40, fh + 40), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((24, 28, 24 + fw, 28 + fh), radius=16, fill=(45, 38, 30, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    card.alpha_composite(shadow)

    # White Polaroid frame
    cd.rounded_rectangle((20, 20, 20 + fw, 20 + fh), radius=16, fill=WHITE + (255,), outline=(228, 222, 210, 255), width=2)
    crop = _crop_cover(img, pw, ph, zoom=zoom, y_bias=y_bias).convert("RGBA")
    card.paste(crop, (20 + pad, 20 + pad), _rounded_mask(pw, ph, 10))

    if caption:
        bb = cd.textbbox((0, 0), caption, font=font)
        cd.text((20 + (fw - (bb[2] - bb[0])) // 2, 20 + pad + ph + 20), caption, font=font, fill=MUTED_INK)

    if abs(angle) > 0.1:
        card = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    return card


def _draw_story_header(canvas: Image.Image, pill_text: str, beat_idx: int, fonts: dict, logo_sm: Image.Image | None):
    """Minimal morning-wellness pill strictly inside Story safe zone (y=268)."""
    d = ImageDraw.Draw(canvas)
    f_pill = _load_font(fonts["sans_bold"], 24)
    y = SAFE_TOP + 8
    x = SAFE_LEFT

    if logo_sm:
        canvas.alpha_composite(logo_sm, (x, y - 4))
        x += logo_sm.width + 16

    txt = pill_text.upper()
    tb = d.textbbox((0, 0), txt, font=f_pill)
    pw = (tb[2] - tb[0]) + 34
    d.rounded_rectangle((x, y, x + pw, y + 46), radius=23, fill=SAGE_DEEP)
    d.text((x + 17, y + 10), txt, font=f_pill, fill=WHITE)

    # Subtle 4-dot morning progress indicator on the right (inside safe margin)
    dot_r = 6
    dot_gap = 22
    start_x = SAFE_RIGHT - (4 * dot_gap)
    for i in range(4):
        cx = start_x + i * dot_gap
        cy = y + 23
        col = SAGE_DEEP if i == beat_idx else (205, 198, 186)
        r = 8 if i == beat_idx else dot_r
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)


def render_morning_story(
    story_data: dict,
    jar_image_path: str,
    stock_image_path: str | None,
    output_dir: str,
    music_path: str | None = None,
    voiceover_path: str | None = None,
    beat_windows: list[dict] | None = None,
    duration_sec: float = 20.0,
    fps: int = 30,
) -> dict:
    """Render a distinct 20-second bright Morning Wellness Instagram Story MP4 + cover JPG."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    stock_img = (
        ImageOps.exif_transpose(Image.open(stock_image_path)).convert("RGB")
        if stock_image_path and os.path.exists(stock_image_path)
        else jar_img
    )
    logo_sm = _prepare_logo(54)
    logo_lg = _prepare_logo(156)
    fk_logo = _prepare_flipkart(185, 62)
    base_bg = _make_morning_canvas()

    f_serif_xl = _load_font(fonts["serif_bold"], 66)
    f_serif_lg = _load_font(fonts["serif_bold"], 56)
    f_sans_bold = _load_font(fonts["sans_bold"], 34)
    f_sans_semi = _load_font(fonts["sans_semibold"], 28)
    f_sans_med = _load_font(fonts["sans_medium"], 26)
    f_cap = _load_font(fonts["sans_semibold"], 24)

    beat_dur = duration_sec / 4.0  # fallback 5.0 seconds per beat

    def render_frame(t: float) -> Image.Image:
        if beat_windows and len(beat_windows) >= 4:
            beat = 3
            for i_w, w in enumerate(beat_windows[:4]):
                if t < w["end"]:
                    beat = i_w
                    break
            lt = max(0.0, t - beat_windows[beat]["start"])
            cur_beat_dur = max(0.1, beat_windows[beat]["duration"])
        else:
            beat = min(3, int(t // beat_dur))
            lt = t - beat * beat_dur
            cur_beat_dur = beat_dur
        canvas = base_bg.copy()
        d = ImageDraw.Draw(canvas)

        # ── BEAT 1 (0–5s): NATIVE IG STORY POLL CHECK-IN ──
        if beat == 0:
            _draw_story_header(canvas, story_data.get("eyebrow", "11 AM HEALTH CHECK"), 0, fonts, logo_sm)

            # Editorial morning question
            p1 = _prog(lt, 0.05, 0.45)
            q_head = story_data.get("poll_question", "What do you reach for at 11 AM?")
            q_lines = _wrap_text(q_head, f_serif_xl, SAFE_W - 20, d)
            y = 400 + int(28 * (1 - p1))
            for ln in q_lines[:3]:
                lb = d.textbbox((0, 0), ln, font=f_serif_xl)
                d.text(((W - (lb[2] - lb[0])) // 2, y), ln, font=f_serif_xl, fill=INK)
                y += 78

            # Native Instagram-style interactive Poll Card
            p2 = _prog(lt, 0.45, 0.45)
            if p2 > 0.04:
                cy = 720 + int(34 * (1 - p2))
                cw, ch = SAFE_W - 40, 420
                cx = (W - cw) // 2
                # Card shadow + white body
                d.rounded_rectangle((cx + 6, cy + 10, cx + cw + 6, cy + ch + 10), radius=34, fill=(40, 35, 28, 28))
                d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=34, fill=WHITE, outline=(228, 222, 210), width=2)

                # Poll header bar (dynamic per story)
                d.rounded_rectangle((cx, cy, cx + cw, cy + 88), radius=34, fill=SAGE_DEEP)
                d.rectangle((cx, cy + 54, cx + cw, cy + 88), fill=SAGE_DEEP)
                ph_txt = str(story_data.get("poll_header", "QUICK HEALTH POLL")).upper()
                pb = d.textbbox((0, 0), ph_txt, font=f_sans_semi)
                d.text(((W - (pb[2] - pb[0])) // 2, cy + 28), ph_txt, font=f_sans_semi, fill=WHITE)

                opt_a = story_data.get("poll_option_a", "Biscuits or Fried Namkeen")
                opt_b = story_data.get("poll_option_b", "Light Roasted Makhana")
                pct_str = str(story_data.get("poll_pct", "84%")).strip()
                try:
                    pct_val = max(0.70, min(0.92, int(pct_str.replace("%", "")) / 100.0))
                except Exception:
                    pct_val = 0.84
                    pct_str = "84%"

                # Option A (muted)
                oy = cy + 124
                d.rounded_rectangle((cx + 34, oy, cx + cw - 34, oy + 96), radius=22, fill=(244, 241, 235), outline=(222, 216, 206), width=2)
                f_opt_a = _fit_font(fonts["sans_bold"], f"A.   {opt_a}", cw - 130, 32, 22)
                d.text((cx + 64, oy + 28), f"A.   {opt_a}", font=f_opt_a, fill=MUTED_INK)

                # Option B (animates into sage highlight + vote bar!)
                oy2 = oy + 124
                vote_p = _prog(lt, 1.8, 0.75)
                d.rounded_rectangle((cx + 34, oy2, cx + cw - 34, oy2 + 96), radius=22, fill=SAGE_SOFT, outline=SAGE_DEEP, width=3)
                if vote_p > 0.05:
                    fill_w = int((cw - 68) * pct_val * vote_p)
                    d.rounded_rectangle((cx + 34, oy2, cx + 34 + max(44, fill_w), oy2 + 96), radius=22, fill=SAGE_DEEP)
                b_col = WHITE if vote_p > 0.45 else SAGE_DEEP
                f_opt_b = _fit_font(fonts["sans_bold"], f"B.   {opt_b}", cw - 205, 32, 22)
                d.text((cx + 64, oy2 + 28), f"B.   {opt_b}", font=f_opt_b, fill=b_col)
                if vote_p > 0.65:
                    d.text((cx + cw - 122, oy2 + 30), pct_str, font=f_sans_bold, fill=SAGE_DEEP)

            # Bottom safe-zone nudge (dynamic per story)
            p3 = _prog(lt, 1.4, 0.45)
            if p3 > 0.05:
                note = story_data.get("poll_subnote", "Small daily swaps make the biggest difference")
                f_nt = _fit_font(fonts["sans_medium"], note, SAFE_W - 20, 26, 20)
                nb = d.textbbox((0, 0), note, font=f_nt)
                d.text(((W - (nb[2] - nb[0])) // 2, 1265), note, font=f_nt, fill=MUTED_INK)

            return canvas.convert("RGB")

        # ── BEAT 2 (5–10s): HABIT OF THE DAY (Tilted Polaroid Stock Photo + Clean Magazine Note) ──
        if beat == 1:
            _draw_story_header(canvas, "HABIT OF THE DAY", 1, fonts, logo_sm)

            p1 = _prog(lt, 0.05, 0.50)
            pol = _make_polaroid(
                stock_img, 650, 480,
                story_data.get("photo_caption", "mindful morning choices"),
                f_cap, angle=-2.4, zoom=1.0 + 0.06 * (lt / cur_beat_dur), y_bias=0.55,
            )
            canvas.alpha_composite(pol, ((W - pol.width) // 2, 360 + int(36 * (1 - p1))))

            # Clean editorial habit tip card below Polaroid
            p2 = _prog(lt, 0.45, 0.45)
            if p2 > 0.04:
                ty = 1045 + int(28 * (1 - p2))
                hl = story_data.get("headline", "Read The Back Of The Pack")
                f_h = _fit_font(fonts["serif_bold"], hl, SAFE_W, 56, 38)
                hb = d.textbbox((0, 0), hl, font=f_h)
                d.text(((W - (hb[2] - hb[0])) // 2, ty), hl, font=f_h, fill=SAGE_DEEP)

                tip = story_data.get(
                    "habit_tip",
                    "Skip refined palm oil and deep-fried namkeen—choose olive-oil roasted fox nuts for steady, light energy.",
                )
                t_lines = _wrap_text(tip, f_sans_med, SAFE_W - 60, d)
                yy = ty + 84
                for ln in t_lines[:3]:
                    lb = d.textbbox((0, 0), ln, font=f_sans_med)
                    d.text(((W - (lb[2] - lb[0])) // 2, yy), ln, font=f_sans_med, fill=INK)
                    yy += 42

                # Warm terracotta accent line
                d.rounded_rectangle((W // 2 - 70, yy + 22, W // 2 + 70, yy + 28), radius=3, fill=TERRACOTTA)

            return canvas.convert("RGB")

        # ── BEAT 3 (10–15s): REAL YUMMY MITHILA JAR OR MODEL POLAROID SPOTLIGHT ──
        if beat == 2:
            _draw_story_header(canvas, "MITHILA KE RASOI SE", 2, fonts, logo_sm)

            p1 = _prog(lt, 0.05, 0.50)
            is_model_shot = os.path.basename(jar_image_path) in ("ym_pack_01.png", "ym_model_02.jpg", "ym_pack_24.jpg")
            pol = _make_polaroid(
                jar_img, 610, 610,
                "Yummy Mithila • Roasted Makhana",
                f_cap, angle=2.0, zoom=1.02 + 0.06 * (lt / cur_beat_dur), y_bias=0.22 if is_model_shot else 0.48,
            )
            canvas.alpha_composite(pol, ((W - pol.width) // 2, 345 + int(34 * (1 - p1))))

            # 3 crisp morning-style trust pills
            pills = ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"]
            py = 1135
            for idx_p, ptxt in enumerate(pills):
                pp = _prog(lt, 0.55 + idx_p * 0.30, 0.40)
                if pp > 0.05:
                    oy = int(20 * (1 - pp))
                    bg_c = SAGE_DEEP if idx_p == 0 else WHITE
                    fg_c = WHITE if idx_p == 0 else INK
                    pw = 580
                    px = (W - pw) // 2
                    d.rounded_rectangle((px, py + oy, px + pw, py + oy + 72), radius=36, fill=bg_c, outline=SAGE_DEEP, width=2)
                    pb = d.textbbox((0, 0), ptxt, font=f_sans_bold)
                    d.text(((W - (pb[2] - pb[0])) // 2, py + oy + 16), ptxt, font=f_sans_bold, fill=fg_c)
                py += 92

            return canvas.convert("RGB")

        # ── BEAT 4 (15–20s): BRIGHT FLIPKART LINK-STICKER FINALE + STORY REPLY CTA ──
        _draw_story_header(canvas, "SHOP ON FLIPKART", 3, fonts, logo_sm)

        # Centered Yummy Mithila Logo in clean circle
        p1 = _prog(lt, 0.0, 0.40)
        if logo_lg:
            cx, cy = W // 2, 465 + int(20 * (1 - p1))
            d.ellipse((cx - 98, cy - 98, cx + 98, cy + 98), fill=WHITE, outline=(228, 222, 210), width=3)
            canvas.alpha_composite(logo_lg, (cx - logo_lg.width // 2, cy - logo_lg.height // 2))

        # Warm Serif Brand Headline (dynamic per story)
        p2 = _prog(lt, 0.25, 0.45)
        y_h = 615 + int(24 * (1 - p2))
        cta_l1 = story_data.get("cta_headline_1", "Upgrade Your")
        cta_l2 = story_data.get("cta_headline_2", "Daily Snack Shelf")
        for ln, col in [(cta_l1, INK), (cta_l2, SAGE_DEEP)]:
            f_cl = _fit_font(fonts["serif_bold"], ln, SAFE_W, 66, 44)
            lb = d.textbbox((0, 0), ln, font=f_cl)
            d.text(((W - (lb[2] - lb[0])) // 2, y_h), ln, font=f_cl, fill=col)
            y_h += 80

        # Native Instagram Link-Sticker style Flipkart CTA Card (with subtle pulse)
        p3 = _prog(lt, 0.60, 0.45)
        if p3 > 0.05:
            pulse = 1.0 + 0.02 * math.sin(lt * 6.5)
            cw = int(780 * pulse)
            ch = 164
            cx = (W - cw) // 2
            cy = 855 + int(28 * (1 - p3))
            d.rounded_rectangle((cx + 5, cy + 8, cx + cw + 5, cy + ch + 8), radius=30, fill=(40, 35, 28, 35))
            d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=30, fill=WHITE, outline=SAGE_DEEP, width=3)
            if fk_logo:
                canvas.alpha_composite(fk_logo, (cx + cw - fk_logo.width - 36, cy + (ch - fk_logo.height) // 2))
            d.text((cx + 38, cy + 36), "Buy on Flipkart", font=_load_font(fonts["sans_bold"], 40), fill=SAGE_DEEP)
            d.text((cx + 38, cy + 92), "Search 'Yummy Mithila'", font=f_sans_semi, fill=TERRACOTTA)

        # Story-Native Reply Prompt (sits cleanly above IG bottom reply bar!)
        p4 = _prog(lt, 1.15, 0.45)
        if p4 > 0.05:
            ry = 1135
            d.rounded_rectangle((SAFE_LEFT + 36, ry, SAFE_RIGHT - 36, ry + 150), radius=28, fill=SAGE_SOFT)
            r1 = "Reply anything below"
            r2 = "and we'll DM all 4 Flipkart links instantly"
            b1 = d.textbbox((0, 0), r1, font=f_sans_bold)
            b2 = d.textbbox((0, 0), r2, font=f_sans_med)
            d.text(((W - (b1[2] - b1[0])) // 2, ry + 26), r1, font=f_sans_bold, fill=SAGE_DEEP)
            d.text(((W - (b2[2] - b2[0])) // 2, ry + 80), r2, font=f_sans_med, fill=INK)

            feat = story_data.get("featured_product") or {}
            feat_lbl = feat.get("label", "")
            feat_url = feat.get("url", "")
            if feat_lbl:
                # Keep displayed URL clean & compact (never overflow safe zone)
                disp_url = feat_url.split("?")[0] if len(feat_url) > 48 else feat_url
                disp_url = disp_url.replace("https://", "")
                if len(disp_url) > 44:
                    disp_url = "dl.flipkart.com • Search 'Yummy Mithila'"
                f_line1 = f"Today's Pick: {feat_lbl}"
                f_ft1 = _fit_font(fonts["sans_bold"], f_line1, SAFE_W - 20, 26, 20)
                fb1 = d.textbbox((0, 0), f_line1, font=f_ft1)
                d.text(((W - (fb1[2] - fb1[0])) // 2, 1316), f_line1, font=f_ft1, fill=TERRACOTTA)
                f_ft2 = _fit_font(fonts["sans_medium"], disp_url, SAFE_W - 20, 22, 18)
                fb2 = d.textbbox((0, 0), disp_url, font=f_ft2)
                d.text(((W - (fb2[2] - fb2[0])) // 2, 1354), disp_url, font=f_ft2, fill=MUTED_INK)
            else:
                handle = "@yummymithila  •  yummymithila.com"
                hb = d.textbbox((0, 0), handle, font=f_cap)
                d.text(((W - (hb[2] - hb[0])) // 2, 1340), handle, font=f_cap, fill=MUTED_INK)

        return canvas.convert("RGB")

    cover_path = os.path.join(output_dir, "latest_story.jpg")
    render_frame(1.8).save(cover_path, "JPEG", quality=93)

    mp4_path = os.path.join(output_dir, "latest_story.mp4")
    total_frames = int(math.ceil(duration_sec * fps))

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx in range(total_frames):
            t = idx / fps
            render_frame(t).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        fade_out = max(0.5, duration_sec - 1.4)
        has_vo = bool(voiceover_path and os.path.exists(voiceover_path))
        has_bg = bool(music_path and os.path.exists(music_path))
        if has_vo and has_bg:
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.16,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.4[bg];"
                f"[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{duration_sec:.2f}",
                "-filter_complex", filter_audio,
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        elif has_vo:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-t", f"{duration_sec:.2f}",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        elif has_bg:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{duration_sec:.2f}",
                "-filter:a", f"volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out:.2f}:d=1.4",
                "-map", "0:v", "-map", "1:a",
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
                "-t", f"{duration_sec:.2f}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-movflags", "+faststart",
                mp4_path,
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    return {"jpg_path": cover_path, "mp4_path": mp4_path, "duration": duration_sec, "theme": "Morning Botanical Story (20s)"}
